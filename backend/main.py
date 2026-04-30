"""
Cinema API — FastAPI + SQLite
실행: uvicorn main:app --reload --port 8002
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import datetime, hashlib
from database import get_db, init_db

app = FastAPI(title="Cinema API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

init_db()


# ════════════════════════════════════════════════════════════
#  유틸
# ════════════════════════════════════════════════════════════

def row_to_dict(row): return dict(row) if row else None
def rows_to_list(rows): return [dict(r) for r in rows]
def now(): return datetime.datetime.now().isoformat()
def today(): return datetime.date.today().isoformat()
def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def normalize_payment_type(value: str) -> str:
    type_map = {
        "RESERVATION": "MOVIE",
        "MOVIE": "MOVIE",
        "ACTIVITY": "ACTIVITY",
        "CONCESSION": "CONCESSION",
    }
    normalized = type_map.get((value or "").upper())
    if not normalized:
        raise HTTPException(400, f"잘못된 type: {value}")
    return normalized

def payment_provider(method: str, info: Optional[Dict[str, Any]] = None) -> Optional[str]:
    info = info or {}
    if method == "CARD":
        return info.get("cardCompany")
    if method == "BANK_TRANSFER":
        return info.get("bankName")
    if method == "EASY_PAY":
        return info.get("easyPayProvider")
    return None

def validate_payment_info(method: str, info: Optional[Dict[str, Any]] = None):
    info = info or {}
    method = method or "CARD"
    if method == "CARD":
        card_number = "".join(ch for ch in str(info.get("cardNumber", "")) if ch.isdigit())
        if not info.get("cardCompany"):
            raise HTTPException(400, "카드 정보를 입력해 주세요. 카드사를 선택해 주세요.")
        if len(card_number) < 16:
            raise HTTPException(400, "카드 정보를 입력해 주세요. 카드번호 16자리를 입력해 주세요.")
        if len(str(info.get("expiry", ""))) < 5:
            raise HTTPException(400, "유효기간을 입력해 주세요. (MM/YY)")
        cvc = str(info.get("cvc", ""))
        card_password = str(info.get("cardPassword", ""))
        if len(cvc) < 3 or not cvc.isdigit():
            raise HTTPException(400, "CVC는 숫자 3자리를 입력해 주세요.")
        if len(card_password) < 2 or not card_password.isdigit():
            raise HTTPException(400, "카드 비밀번호 앞 2자리는 숫자로 입력해 주세요.")
    elif method == "BANK_TRANSFER":
        account_number = str(info.get("accountNumber", ""))
        if not info.get("bankName"):
            raise HTTPException(400, "계좌 정보를 입력해 주세요. 은행을 선택해 주세요.")
        if not account_number:
            raise HTTPException(400, "계좌 정보를 입력해 주세요. 계좌번호를 입력해 주세요.")
        if not account_number.isdigit():
            raise HTTPException(400, "계좌번호는 숫자만 입력해 주세요.")
        if not info.get("accountHolder"):
            raise HTTPException(400, "예금주명을 입력해 주세요.")
        account_password = str(info.get("accountPassword", ""))
        if not account_password or not account_password.isdigit():
            raise HTTPException(400, "계좌 비밀번호는 숫자로 입력해 주세요.")
    elif method in ("KAKAO_PAY", "NAVER_PAY", "TOSS_PAY", "PAYCO"):
        phone = "".join(ch for ch in str(info.get("easyPayId", "")) if ch.isdigit())
        if len(phone) != 11 or not phone.startswith("010"):
            raise HTTPException(400, "페이 전화번호를 입력해 주세요. 앞자리는 010으로 고정됩니다.")
    elif method == "SAMSUNG_PAY":
        pin = str(info.get("easyPayId", ""))
        if len(pin) < 6 or not pin.isdigit():
            raise HTTPException(400, "삼성페이 PIN은 숫자 6자리를 입력해 주세요.")

def owner_values(user_id: Optional[int], guest_id: Optional[str]):
    user_id = int(user_id) if str(user_id or "").isdigit() else None
    guest_id = (guest_id or "").strip() or None
    if not user_id and not guest_id:
        raise HTTPException(400, "user_id 또는 guest_id 필요")
    return user_id, None if user_id else guest_id

def owner_filter(alias: str, user_id: Optional[int], guest_id: Optional[str]):
    user_id, guest_id = owner_values(user_id, guest_id)
    prefix = f"{alias}." if alias else ""
    if user_id:
        return f"{prefix}user_id=?", (user_id,)
    return f"{prefix}guest_id=?", (guest_id,)

def guest_user():
    return {"discount_rate": 0, "point_rate": 0, "point_balance": 0}

def require_admin(conn, admin_user_id: Optional[int]):
    if not admin_user_id:
        raise HTTPException(403, "관리자 권한이 필요합니다")
    row = conn.execute("SELECT role FROM user WHERE user_id=?", (admin_user_id,)).fetchone()
    if not row or row["role"] != "ADMIN":
        raise HTTPException(403, "관리자 권한이 필요합니다")

def clean_str(value, default=""):
    return (value if value is not None else default)

def create_screening_rows(conn, movie_id: int, screenings: list, ts: str):
    for item in screenings or []:
        theater_id = int(item.get("theater_id") or 0)
        screening_date = clean_str(item.get("screening_date")).strip()
        start_time = clean_str(item.get("start_time")).strip()
        end_time = clean_str(item.get("end_time")).strip()
        price = int(item.get("price") or 0)
        if not theater_id or not screening_date or not start_time or not end_time:
            raise HTTPException(400, "상영관, 날짜, 시작시간, 종료시간을 입력해 주세요")
        if price < 1:
            raise HTTPException(400, "영화 가격은 1원 이상이어야 합니다")
        theater = conn.execute("SELECT theater_id FROM theater WHERE theater_id=?", (theater_id,)).fetchone()
        if not theater:
            raise HTTPException(404, "상영관 없음")
        conn.execute(
            "INSERT INTO screening (movie_id,theater_id,screening_date,start_time,end_time,price,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (movie_id, theater_id, screening_date, start_time, end_time, price, ts, ts)
        )

def create_activity_slot_rows(conn, activity_id: int, slots: list, ts: str):
    for item in slots or []:
        use_date = clean_str(item.get("use_date")).strip()
        start_time = clean_str(item.get("start_time")).strip()
        end_time = clean_str(item.get("end_time")).strip()
        max_capacity = int(item.get("max_capacity") or 0)
        if not use_date or not start_time or not end_time:
            raise HTTPException(400, "날짜, 시작시간, 종료시간을 입력해 주세요")
        if max_capacity < 1:
            raise HTTPException(400, "정원은 1명 이상이어야 합니다")
        conn.execute(
            "INSERT INTO activity_slot (activity_id,use_date,start_time,end_time,max_capacity,reserved_count,created_at,updated_at) VALUES (?,?,?,?,?,0,?,?)",
            (activity_id, use_date, start_time, end_time, max_capacity, ts, ts)
        )

def split_names(value) -> list:
    if isinstance(value, list):
        raw = value
    else:
        raw = str(value or "").replace("\n", ",").split(",")
    return [str(name).strip() for name in raw if str(name).strip()]

def upsert_person(conn, name: str, ts: str) -> int:
    person = conn.execute("SELECT person_id FROM person WHERE name=?", (name,)).fetchone()
    if person:
        return person["person_id"]
    cur = conn.execute(
        "INSERT INTO person (name,created_at,updated_at) VALUES (?,?,?)",
        (name, ts, ts)
    )
    return cur.lastrowid

def replace_movie_people(conn, movie_id: int, directors, actors, ts: str):
    conn.execute("DELETE FROM movie_person WHERE movie_id=?", (movie_id,))
    for name in split_names(directors):
        person_id = upsert_person(conn, name, ts)
        conn.execute(
            "INSERT INTO movie_person (movie_id,person_id,role,character_name,created_at) VALUES (?,?,'DIRECTOR',NULL,?)",
            (movie_id, person_id, ts)
        )
    for name in split_names(actors):
        person_id = upsert_person(conn, name, ts)
        conn.execute(
            "INSERT INTO movie_person (movie_id,person_id,role,character_name,created_at) VALUES (?,?,'ACTOR',NULL,?)",
            (movie_id, person_id, ts)
        )


# ════════════════════════════════════════════════════════════
#  AUTH
# ════════════════════════════════════════════════════════════

class LoginReq(BaseModel):
    login_id: str   # 이름 또는 이메일
    password: str

class RegisterReq(BaseModel):
    name: str
    email: str
    password: str
    phone: Optional[str] = None

@app.post("/auth/login")
def login(req: LoginReq):
    login_id = req.login_id.strip()
    password = req.password.strip()
    with get_db() as conn:
        user = conn.execute(
            "SELECT u.*, mg.name AS grade_name, mg.discount_rate, mg.point_rate "
            "FROM user u LEFT JOIN membership_grade mg ON u.membership_grade_id=mg.membership_grade_id "
            "WHERE (u.email=? OR u.name=?) AND u.password=?",
            (login_id, login_id, hash_pw(password))
        ).fetchone()
        if not user:
            raise HTTPException(401, "이메일 또는 비밀번호가 올바르지 않습니다")
        d = dict(user)
        d.pop("password", None)
        return d

@app.post("/auth/register", status_code=201)
def register(req: RegisterReq):
    with get_db() as conn:
        existing = conn.execute("SELECT user_id FROM user WHERE email=?", (req.email,)).fetchone()
        if existing:
            raise HTTPException(400, "이미 사용 중인 이메일입니다")
        conn.execute(
            "INSERT INTO user (name,email,password,membership_grade_id,created_at,updated_at) VALUES (?,?,?,1,?,?)",
            (req.name, req.email, hash_pw(req.password), now(), now())
        )
        return {"message": "회원가입 완료"}


class GuestLoginReq(BaseModel):
    name: str
    phone: str
    email: str

@app.post("/auth/guest", status_code=201)
def guest_login(req: GuestLoginReq):
    """비회원 임시 계정 생성 (동일 이메일이면 기존 비회원 계정 반환)"""
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM user WHERE email=? AND is_guest=1", (req.email,)
        ).fetchone()
        if existing:
            d = dict(existing)
            d.pop("password", None)
            return d
        cur = conn.execute(
            "INSERT INTO user (name,email,phone,is_guest,membership_grade_id,created_at,updated_at) "
            "VALUES (?,?,?,1,1,?,?)",
            (req.name, req.email, req.phone, now(), now()),
        )
        return {
            "user_id": cur.lastrowid, "name": req.name, "email": req.email,
            "phone": req.phone, "is_guest": 1, "point_balance": 0,
        }


# ════════════════════════════════════════════════════════════
#  MOVIES
# ════════════════════════════════════════════════════════════

@app.get("/movies")
def list_movies(status: Optional[str] = None, genre_id: Optional[int] = None, q: Optional[str] = None):
    with get_db() as conn:
        sql = """
            SELECT m.*,
                GROUP_CONCAT(DISTINCT g.name) AS genres,
                ROUND(AVG(r.rating),1)         AS avg_rating,
                COUNT(DISTINCT r.review_id)    AS review_count
            FROM movie m
            LEFT JOIN movie_genre mg ON m.movie_id = mg.movie_id
            LEFT JOIN genre g        ON mg.genre_id = g.genre_id
            LEFT JOIN review r       ON m.movie_id  = r.movie_id
            WHERE m.status != 'INACTIVE'
        """
        params = []
        if status:
            sql += " AND m.status=?"; params.append(status)
        if genre_id:
            sql += " AND mg.genre_id=?"; params.append(genre_id)
        if q:
            sql += " AND (m.title LIKE ? OR m.original_title LIKE ?)"; params += [f"%{q}%", f"%{q}%"]
        sql += " GROUP BY m.movie_id ORDER BY m.movie_id DESC"
        return rows_to_list(conn.execute(sql, params).fetchall())

@app.get("/movies/{movie_id}")
def get_movie(movie_id: int):
    with get_db() as conn:
        movie = conn.execute(
            "SELECT m.*, ROUND(AVG(r.rating),1) AS avg_rating, COUNT(r.review_id) AS review_count "
            "FROM movie m LEFT JOIN review r ON m.movie_id=r.movie_id WHERE m.movie_id=? GROUP BY m.movie_id",
            (movie_id,)
        ).fetchone()
        if not movie:
            raise HTTPException(404, "영화를 찾을 수 없습니다")

        genres = rows_to_list(conn.execute(
            "SELECT g.* FROM genre g JOIN movie_genre mg ON g.genre_id=mg.genre_id WHERE mg.movie_id=?", (movie_id,)
        ).fetchall())
        cast = rows_to_list(conn.execute(
            "SELECT p.name, p.profile_image, mp.role, mp.character_name "
            "FROM person p JOIN movie_person mp ON p.person_id=mp.person_id WHERE mp.movie_id=?", (movie_id,)
        ).fetchall())
        reviews = rows_to_list(conn.execute(
            "SELECT rv.*, u.name AS user_name FROM review rv JOIN user u ON rv.user_id=u.user_id "
            "WHERE rv.movie_id=? ORDER BY rv.created_at DESC LIMIT 10", (movie_id,)
        ).fetchall())

        result = dict(movie)
        result["genres"] = genres
        result["cast"]   = cast
        result["reviews"] = reviews
        return result

@app.get("/genres")
def list_genres():
    with get_db() as conn:
        return rows_to_list(conn.execute("SELECT * FROM genre").fetchall())

@app.post("/movies/{movie_id}/reviews", status_code=201)
def create_review(movie_id: int, body: dict):
    user_id = body.get("user_id")
    rating  = body.get("rating")
    content = body.get("content", "")
    if not user_id or not rating:
        raise HTTPException(400, "user_id, rating 필수")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO review (user_id,movie_id,rating,content,created_at,updated_at) VALUES (?,?,?,?,?,?)",
            (user_id, movie_id, rating, content, now(), now())
        )
    return {"message": "리뷰 등록 완료"}

@app.post("/wishlist")
def toggle_wishlist(body: dict):
    user_id = body.get("user_id"); movie_id = body.get("movie_id")
    with get_db() as conn:
        existing = conn.execute(
            "SELECT wishlist_id FROM wishlist WHERE user_id=? AND movie_id=?", (user_id, movie_id)
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlist WHERE wishlist_id=?", (existing["wishlist_id"],))
            return {"action": "removed"}
        conn.execute("INSERT INTO wishlist (user_id,movie_id,created_at) VALUES (?,?,?)", (user_id, movie_id, now()))
        return {"action": "added"}

@app.get("/wishlist/{user_id}")
def get_wishlist(user_id: int):
    with get_db() as conn:
        return rows_to_list(conn.execute(
            "SELECT m.* FROM movie m JOIN wishlist w ON m.movie_id=w.movie_id WHERE w.user_id=?", (user_id,)
        ).fetchall())


# ════════════════════════════════════════════════════════════
#  SCREENINGS & SEATS
# ════════════════════════════════════════════════════════════

@app.get("/movies/{movie_id}/screenings")
def get_screenings(movie_id: int, date: Optional[str] = None):
    with get_db() as conn:
        sql = """
            SELECT s.*, t.name AS theater_name, c.name AS cinema_name,
                   (SELECT COUNT(*) FROM reservation_seat rs
                    JOIN reservation r ON rs.reservation_id=r.reservation_id
                    WHERE r.screening_id=s.screening_id AND r.status IN ('RESERVED','PAID')) AS reserved_count,
                   t.total_seats
            FROM screening s
            JOIN theater t ON s.theater_id=t.theater_id
            JOIN cinema  c ON t.cinema_id =c.cinema_id
            WHERE s.movie_id=?
        """
        params = [movie_id]
        if date:
            sql += " AND s.screening_date=?"; params.append(date)
        sql += " ORDER BY s.screening_date, s.start_time"
        return rows_to_list(conn.execute(sql, params).fetchall())

@app.get("/screenings/{screening_id}/seats")
def get_seats(screening_id: int):
    with get_db() as conn:
        screening = conn.execute("SELECT * FROM screening WHERE screening_id=?", (screening_id,)).fetchone()
        if not screening:
            raise HTTPException(404, "상영 정보 없음")

        reserved_seat_ids = {r["seat_id"] for r in conn.execute(
            "SELECT rs.seat_id FROM reservation_seat rs "
            "JOIN reservation r ON rs.reservation_id=r.reservation_id "
            "WHERE r.screening_id=? AND r.status IN ('RESERVED','PAID')", (screening_id,)
        ).fetchall()}

        seats = rows_to_list(conn.execute(
            "SELECT * FROM seat WHERE theater_id=? AND is_active=1 ORDER BY row_name, seat_number",
            (screening["theater_id"],)
        ).fetchall())

        for s in seats:
            s["is_reserved"] = s["seat_id"] in reserved_seat_ids
        return {"screening": dict(screening), "seats": seats}


# ════════════════════════════════════════════════════════════
#  RESERVATIONS (영화 예매) — PENDING 생성, 결제는 /payments
# ════════════════════════════════════════════════════════════

class ReservationReq(BaseModel):
    user_id:      Optional[int] = None
    guest_id:     Optional[str] = None
    screening_id: int
    seat_ids:     List[int]

@app.post("/reservations", status_code=201)
def create_reservation(req: ReservationReq):
    user_id, guest_id = owner_values(req.user_id, req.guest_id)
    with get_db() as conn:
        screening = conn.execute("SELECT * FROM screening WHERE screening_id=?", (req.screening_id,)).fetchone()
        if not screening:
            raise HTTPException(404, "상영 정보 없음")

        # 이미 RESERVED된 좌석만 중복 체크
        for sid in req.seat_ids:
            dup = conn.execute(
                "SELECT 1 FROM reservation_seat rs JOIN reservation r ON rs.reservation_id=r.reservation_id "
                "WHERE r.screening_id=? AND rs.seat_id=? AND r.status IN ('RESERVED','PAID')",
                (req.screening_id, sid)
            ).fetchone()
            if dup:
                raise HTTPException(400, f"좌석 {sid}은 이미 예매된 좌석입니다")

        original_amount = screening["price"] * len(req.seat_ids)
        ts = now()

        res_cur = conn.execute(
            "INSERT INTO reservation (user_id,guest_id,screening_id,payment_id,reserved_at,original_amount,final_amount,status,created_at,updated_at) "
            "VALUES (?,?,?,NULL,?,?,?,'PENDING',?,?)",
            (user_id, guest_id, req.screening_id, ts, original_amount, original_amount, ts, ts)
        )
        reservation_id = res_cur.lastrowid

        for seat_id in req.seat_ids:
            conn.execute(
                "INSERT INTO reservation_seat (reservation_id,seat_id,price,created_at) VALUES (?,?,?,?)",
                (reservation_id, seat_id, screening["price"], ts)
            )

        return {"reservation_id": reservation_id, "original_amount": original_amount}

@app.get("/users/{user_id}/reservations")
def get_user_reservations(user_id: int):
    with get_db() as conn:
        return rows_to_list(conn.execute("""
            SELECT r.*, m.title, m.poster_url, s.screening_date, s.start_time, s.end_time,
                   c.name AS cinema_name, t.name AS theater_name,
                   GROUP_CONCAT(se.row_name || se.seat_number) AS seats,
                   p.method
            FROM reservation r
            JOIN screening s ON r.screening_id=s.screening_id
            JOIN movie     m ON s.movie_id    =m.movie_id
            JOIN theater   t ON s.theater_id  =t.theater_id
            JOIN cinema    c ON t.cinema_id   =c.cinema_id
            LEFT JOIN reservation_seat rs ON rs.reservation_id=r.reservation_id
            LEFT JOIN seat se ON rs.seat_id=se.seat_id
            LEFT JOIN payment p ON r.payment_id=p.payment_id
            WHERE r.user_id=? AND r.status != 'PENDING'
            GROUP BY r.reservation_id
            ORDER BY r.created_at DESC
        """, (user_id,)).fetchall())

@app.patch("/reservations/{reservation_id}/cancel")
def cancel_reservation(reservation_id: int, body: dict):
    owner_sql, owner_params = owner_filter("", body.get("user_id"), body.get("guest_id"))
    with get_db() as conn:
        res = conn.execute(
            f"SELECT * FROM reservation WHERE reservation_id=? AND {owner_sql}", (reservation_id, *owner_params)
        ).fetchone()
        if not res:
            raise HTTPException(404, "예매 정보 없음")
        if res["status"] not in ("RESERVED", "PENDING", "PAID"):
            raise HTTPException(400, "취소 가능한 예매가 아닙니다")
        cancelled_at = now()
        conn.execute(
            "UPDATE reservation SET status='CANCELLED', cancelled_at=?, updated_at=? WHERE reservation_id=?",
            (cancelled_at, cancelled_at, reservation_id)
        )
        if res["status"] in ("RESERVED", "PAID"):
            conn.execute(
                "UPDATE ticket SET status='CANCELLED', cancelled_at=?, updated_at=? WHERE reservation_id=?",
                (cancelled_at, cancelled_at, reservation_id)
            )
            if res["payment_id"]:
                conn.execute(
                    "UPDATE payment SET status='REFUNDED', refunded_at=? WHERE payment_id=?",
                    (cancelled_at, res["payment_id"])
                )
        return {"message": "예매 취소 완료"}


# ════════════════════════════════════════════════════════════
#  ACTIVITIES — PENDING 생성, 결제는 /payments
# ════════════════════════════════════════════════════════════

@app.get("/activities")
def list_activities():
    with get_db() as conn:
        return rows_to_list(conn.execute("SELECT * FROM activity WHERE status='ACTIVE'").fetchall())

@app.get("/activities/{activity_id}/slots")
def get_activity_slots(activity_id: int, date: Optional[str] = None):
    with get_db() as conn:
        sql = "SELECT * FROM activity_slot WHERE activity_id=?"
        params = [activity_id]
        if date:
            sql += " AND use_date=?"; params.append(date)
        sql += " ORDER BY use_date, start_time"
        return rows_to_list(conn.execute(sql, params).fetchall())

class ActivityReservationReq(BaseModel):
    user_id:       Optional[int] = None
    guest_id:      Optional[str] = None
    activity_id:   int
    slot_id:       int
    people_count:  int = 1

@app.post("/activity-reservations", status_code=201)
def create_activity_reservation(req: ActivityReservationReq):
    user_id, guest_id = owner_values(req.user_id, req.guest_id)
    with get_db() as conn:
        activity = conn.execute("SELECT * FROM activity WHERE activity_id=?", (req.activity_id,)).fetchone()
        slot = conn.execute("SELECT * FROM activity_slot WHERE slot_id=?", (req.slot_id,)).fetchone()
        if not activity or not slot:
            raise HTTPException(404, "액티비티 또는 슬롯 없음")
        if slot["reserved_count"] + req.people_count > slot["max_capacity"]:
            raise HTTPException(400, "정원 초과")

        original_amount = activity["base_price"] * req.people_count
        ts = now()

        ar_cur = conn.execute(
            "INSERT INTO activity_reservation (user_id,guest_id,activity_id,slot_id,payment_id,people_count,original_amount,final_amount,status,created_at,updated_at) "
            "VALUES (?,?,?,?,NULL,?,?,?,'PENDING',?,?)",
            (user_id, guest_id, req.activity_id, req.slot_id, req.people_count, original_amount, original_amount, ts, ts)
        )
        conn.execute(
            "UPDATE activity_slot SET reserved_count=reserved_count+? WHERE slot_id=?",
            (req.people_count, req.slot_id)
        )

        return {"activity_reservation_id": ar_cur.lastrowid, "original_amount": original_amount}

@app.get("/users/{user_id}/activity-reservations")
def get_user_activity_reservations(user_id: int):
    with get_db() as conn:
        return rows_to_list(conn.execute("""
            SELECT ar.*, a.name AS activity_name, a.type AS activity_type,
                   sl.use_date, sl.start_time, sl.end_time, p.method
            FROM activity_reservation ar
            JOIN activity       a  ON ar.activity_id=a.activity_id
            JOIN activity_slot  sl ON ar.slot_id    =sl.slot_id
            LEFT JOIN payment   p  ON ar.payment_id =p.payment_id
            WHERE ar.user_id=? AND ar.status != 'PENDING'
            ORDER BY ar.created_at DESC
        """, (user_id,)).fetchall())

@app.patch("/activity-reservations/{activity_reservation_id}/cancel")
def cancel_activity_reservation(activity_reservation_id: int, body: dict):
    owner_sql, owner_params = owner_filter("", body.get("user_id"), body.get("guest_id"))
    with get_db() as conn:
        ar = conn.execute(
            f"SELECT * FROM activity_reservation WHERE activity_reservation_id=? AND {owner_sql}",
            (activity_reservation_id, *owner_params)
        ).fetchone()
        if not ar:
            raise HTTPException(404, "예약 정보 없음")
        if ar["status"] not in ("RESERVED", "PENDING", "PAID"):
            raise HTTPException(400, "취소 가능한 예약이 아닙니다")
        cancelled_at = now()
        conn.execute(
            "UPDATE activity_reservation SET status='CANCELLED', cancelled_at=?, updated_at=? WHERE activity_reservation_id=?",
            (cancelled_at, cancelled_at, activity_reservation_id)
        )
        conn.execute(
            "UPDATE activity_slot SET reserved_count=MAX(0, reserved_count-?) WHERE slot_id=?",
            (ar["people_count"], ar["slot_id"])
        )
        if ar["payment_id"]:
            conn.execute(
                "UPDATE payment SET status='REFUNDED', refunded_at=? WHERE payment_id=?",
                (cancelled_at, ar["payment_id"])
            )
        return {"message": "액티비티 예약 취소 완료"}


# ════════════════════════════════════════════════════════════
#  CONCESSIONS (매점) — PENDING 생성, 결제는 /payments
# ════════════════════════════════════════════════════════════

@app.get("/products")
def list_products(category: Optional[str] = None):
    with get_db() as conn:
        sql = "SELECT p.*, b.name AS brand_name FROM product p JOIN brand b ON p.brand_id=b.brand_id WHERE p.is_active=1"
        params = []
        if category:
            sql += " AND p.category=?"; params.append(category)
        sql += " ORDER BY p.category, p.product_id"
        return rows_to_list(conn.execute(sql, params).fetchall())

class ConcessionOrderReq(BaseModel):
    user_id: Optional[int] = None
    guest_id: Optional[str] = None
    items:   List[dict]   # [{product_id, quantity}]

@app.post("/concession-orders", status_code=201)
def create_concession_order(req: ConcessionOrderReq):
    user_id, guest_id = owner_values(req.user_id, req.guest_id)
    with get_db() as conn:
        total = 0
        item_details = []
        for item in req.items:
            prod = conn.execute("SELECT * FROM product WHERE product_id=? AND is_active=1", (item["product_id"],)).fetchone()
            if not prod:
                raise HTTPException(404, f"상품 {item['product_id']} 없음")
            subtotal = prod["price"] * item["quantity"]
            total += subtotal
            item_details.append({"product": dict(prod), "quantity": item["quantity"], "price": prod["price"]})

        ts = now()
        co_cur = conn.execute(
            "INSERT INTO concession_order (user_id,guest_id,payment_id,original_amount,final_amount,status,created_at,updated_at) "
            "VALUES (?,?,NULL,?,?,'PENDING',?,?)",
            (user_id, guest_id, total, total, ts, ts)
        )
        order_id = co_cur.lastrowid

        for d in item_details:
            conn.execute(
                "INSERT INTO concession_order_item (concession_order_id,product_id,quantity,price,created_at) VALUES (?,?,?,?,?)",
                (order_id, d["product"]["product_id"], d["quantity"], d["price"], ts)
            )
            conn.execute(
                "UPDATE inventory SET quantity=quantity-? WHERE product_id=?",
                (d["quantity"], d["product"]["product_id"])
            )

        return {"concession_order_id": order_id, "original_amount": total}

@app.patch("/concession-orders/{concession_order_id}/cancel")
def cancel_concession_order(concession_order_id: int, body: dict):
    owner_sql, owner_params = owner_filter("", body.get("user_id"), body.get("guest_id"))
    with get_db() as conn:
        co = conn.execute(
            f"SELECT * FROM concession_order WHERE concession_order_id=? AND {owner_sql}",
            (concession_order_id, *owner_params)
        ).fetchone()
        if not co:
            raise HTTPException(404, "주문 정보 없음")
        if co["status"] not in ("ORDERED", "PENDING"):
            raise HTTPException(400, "취소 가능한 주문이 아닙니다")
        cancelled_at = now()
        conn.execute(
            "UPDATE concession_order SET status='CANCELLED', cancelled_at=?, updated_at=? WHERE concession_order_id=?",
            (cancelled_at, cancelled_at, concession_order_id)
        )
        # 재고 복구
        items = conn.execute(
            "SELECT * FROM concession_order_item WHERE concession_order_id=?",
            (concession_order_id,)
        ).fetchall()
        for item in items:
            conn.execute(
                "UPDATE inventory SET quantity=quantity+? WHERE product_id=?",
                (item["quantity"], item["product_id"])
            )
        if co["payment_id"]:
            conn.execute(
                "UPDATE payment SET status='REFUNDED', refunded_at=? WHERE payment_id=?",
                (cancelled_at, co["payment_id"])
            )
        return {"message": "매점 주문 취소 완료"}


@app.get("/users/{user_id}/concession-orders")
def get_user_concession_orders(user_id: int):
    with get_db() as conn:
        orders = rows_to_list(conn.execute(
            "SELECT co.*, p.method FROM concession_order co LEFT JOIN payment p ON co.payment_id=p.payment_id "
            "WHERE co.user_id=? AND co.status != 'PENDING' ORDER BY co.created_at DESC", (user_id,)
        ).fetchall())
        for o in orders:
            o["items"] = rows_to_list(conn.execute(
                "SELECT coi.*, p.name AS product_name FROM concession_order_item coi "
                "JOIN product p ON coi.product_id=p.product_id WHERE coi.concession_order_id=?",
                (o["concession_order_id"],)
            ).fetchall())
        return orders


# ════════════════════════════════════════════════════════════
#  PAYMENT — 결제 정보 조회 + 통합 결제 처리
# ════════════════════════════════════════════════════════════

@app.get("/payment-info")
def get_payment_info(
    type: str = Query(...),
    id: int = Query(...),
    user_id: int = Query(...)
):
    with get_db() as conn:
        user = conn.execute(
            "SELECT u.*, mg.discount_rate, mg.point_rate, mg.name AS grade_name FROM user u "
            "LEFT JOIN membership_grade mg ON u.membership_grade_id=mg.membership_grade_id WHERE u.user_id=?",
            (user_id,)
        ).fetchone()
        if not user:
            raise HTTPException(404, "사용자 없음")

        all_coupons = rows_to_list(conn.execute("""
            SELECT uc.*, c.name, c.description, c.discount_method, c.discount_value,
                   c.max_discount_amount, c.min_order_amount, c.target_type, c.end_date
            FROM user_coupon uc JOIN coupon c ON uc.coupon_id=c.coupon_id
            WHERE uc.user_id=? AND uc.status='AVAILABLE'
            ORDER BY uc.issued_at DESC
        """, (user_id,)).fetchall())

        order_details = {}
        original_amount = 0
        status = None
        target_types = []

        if type == "RESERVATION":
            res = conn.execute("""
                SELECT r.*, m.title, m.poster_url, s.screening_date, s.start_time, s.end_time,
                       ci.name AS cinema_name, t.name AS theater_name,
                       GROUP_CONCAT(se.row_name || se.seat_number) AS seats,
                       COUNT(rs.reservation_seat_id) AS seat_count
                FROM reservation r
                JOIN screening s  ON r.screening_id=s.screening_id
                JOIN movie     m  ON s.movie_id=m.movie_id
                JOIN theater   t  ON s.theater_id=t.theater_id
                JOIN cinema    ci ON t.cinema_id=ci.cinema_id
                LEFT JOIN reservation_seat rs ON rs.reservation_id=r.reservation_id
                LEFT JOIN seat se ON rs.seat_id=se.seat_id
                WHERE r.reservation_id=? AND r.user_id=?
                GROUP BY r.reservation_id
            """, (id, user_id)).fetchone()
            if not res:
                raise HTTPException(404, "예매 정보 없음")
            order_details = dict(res)
            original_amount = res["original_amount"]
            status = res["status"]
            target_types = ["MOVIE", "ALL"]

        elif type == "ACTIVITY":
            ar = conn.execute("""
                SELECT ar.*, a.name AS activity_name, a.base_price,
                       sl.use_date, sl.start_time, sl.end_time
                FROM activity_reservation ar
                JOIN activity a      ON ar.activity_id=a.activity_id
                JOIN activity_slot sl ON ar.slot_id=sl.slot_id
                WHERE ar.activity_reservation_id=? AND ar.user_id=?
            """, (id, user_id)).fetchone()
            if not ar:
                raise HTTPException(404, "액티비티 예약 정보 없음")
            order_details = dict(ar)
            original_amount = ar["original_amount"]
            status = ar["status"]
            target_types = ["ACTIVITY", "ALL"]

        elif type == "CONCESSION":
            co = conn.execute(
                "SELECT * FROM concession_order WHERE concession_order_id=? AND user_id=?",
                (id, user_id)
            ).fetchone()
            if not co:
                raise HTTPException(404, "주문 정보 없음")
            items = rows_to_list(conn.execute(
                "SELECT coi.*, p.name AS product_name FROM concession_order_item coi "
                "JOIN product p ON coi.product_id=p.product_id WHERE coi.concession_order_id=?",
                (id,)
            ).fetchall())
            order_details = dict(co)
            order_details["items"] = items
            original_amount = co["original_amount"]
            status = co["status"]
            target_types = ["CONCESSION", "ALL"]
        else:
            raise HTTPException(400, "잘못된 type 값")

        coupons = [c for c in all_coupons if c["target_type"] in target_types]

        user_dict = dict(user)
        user_dict.pop("password", None)

        return {
            "type": type,
            "order_id": id,
            "original_amount": original_amount,
            "status": status,
            "order_details": order_details,
            "coupons": coupons,
            "user": user_dict,
        }


class PaymentReq(BaseModel):
    type:          str
    order_id:      int
    user_id:       Optional[int] = None
    guest_id:      Optional[str] = None
    method:        str = "CARD"
    use_point:     int = 0
    user_coupon_id: Optional[int] = None
    mock_payment_info: Optional[Dict[str, Any]] = None

@app.post("/payments", status_code=201)
def create_payment(req: PaymentReq):
    user_id, guest_id = owner_values(req.user_id, req.guest_id)
    owner_sql, owner_params = owner_filter("", user_id, guest_id)
    with get_db() as conn:
        payment_type = normalize_payment_type(req.type)
        validate_payment_info(req.method, req.mock_payment_info)
        user = conn.execute(
            "SELECT u.*, mg.discount_rate, mg.point_rate FROM user u "
            "LEFT JOIN membership_grade mg ON u.membership_grade_id=mg.membership_grade_id WHERE u.user_id=?",
            (user_id,)
        ).fetchone()
        if not user and not guest_id:
            raise HTTPException(404, "사용자 없음")

        # 주문 조회 및 상태 확인
        if not user:
            user = guest_user()

        if payment_type == "MOVIE":
            order = conn.execute(
                f"SELECT * FROM reservation WHERE reservation_id=? AND {owner_sql}",
                (req.order_id, *owner_params)
            ).fetchone()
            if not order:
                raise HTTPException(404, "예매 정보 없음")
            if order["status"] != "PENDING":
                raise HTTPException(400, "이미 결제되었거나 취소된 예매입니다")
            original_amount = order["original_amount"]
            target_types = ("MOVIE", "ALL")

        elif payment_type == "ACTIVITY":
            order = conn.execute(
                f"SELECT * FROM activity_reservation WHERE activity_reservation_id=? AND {owner_sql}",
                (req.order_id, *owner_params)
            ).fetchone()
            if not order:
                raise HTTPException(404, "액티비티 예약 정보 없음")
            if order["status"] != "PENDING":
                raise HTTPException(400, "이미 결제되었거나 취소된 예약입니다")
            original_amount = order["original_amount"]
            target_types = ("ACTIVITY", "ALL")

        elif payment_type == "CONCESSION":
            order = conn.execute(
                f"SELECT * FROM concession_order WHERE concession_order_id=? AND {owner_sql}",
                (req.order_id, *owner_params)
            ).fetchone()
            if not order:
                raise HTTPException(404, "주문 정보 없음")
            if order["status"] != "PENDING":
                raise HTTPException(400, "이미 결제되었거나 취소된 주문입니다")
            original_amount = order["original_amount"]
            target_types = ("CONCESSION", "ALL")
        else:
            raise HTTPException(400, "잘못된 type 값")

        final = original_amount

        # 멤버십 할인
        membership_discount = 0
        if user["discount_rate"] and user["discount_rate"] > 0:
            membership_discount = int(original_amount * user["discount_rate"] / 100)
            final -= membership_discount

        # 쿠폰 할인
        coupon_discount = 0
        coupon_row = None
        if user_id and req.user_coupon_id:
            coupon_row = conn.execute(
                "SELECT uc.*, c.discount_method, c.discount_value, c.max_discount_amount, c.target_type, c.coupon_id "
                "FROM user_coupon uc JOIN coupon c ON uc.coupon_id=c.coupon_id "
                "WHERE uc.user_coupon_id=? AND uc.user_id=? AND uc.status='AVAILABLE'",
                (req.user_coupon_id, user_id)
            ).fetchone()
            if coupon_row and coupon_row["target_type"] in target_types:
                if coupon_row["discount_method"] == "RATE":
                    coupon_discount = min(
                        int(final * coupon_row["discount_value"] / 100),
                        coupon_row["max_discount_amount"] or 999999
                    )
                else:
                    coupon_discount = coupon_row["discount_value"]
                final -= coupon_discount

        # 포인트 사용
        use_point = min(req.use_point, user["point_balance"], final)
        final -= use_point
        final = max(0, final)

        paid_at = now()
        provider = payment_provider(req.method, req.mock_payment_info)

        # 결제 레코드 생성
        pay_cur = conn.execute(
            "INSERT INTO payment (user_id,guest_id,payment_type,target_id,payment_method,payment_status,payment_provider,paid_amount,original_amount,final_amount,method,status,paid_at,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,'PAID',?,?)",
            (user_id, guest_id, payment_type, req.order_id, req.method, "PAID", provider, final, original_amount, final, req.method, paid_at, paid_at)
        )
        payment_id = pay_cur.lastrowid
        conn.execute(
            "INSERT INTO payment_item (payment_id,payment_type,target_id,original_amount,final_amount,created_at) "
            "VALUES (?,?,?,?,?,?)",
            (payment_id, payment_type, req.order_id, original_amount, final, paid_at)
        )

        # 멤버십 할인 기록
        apply_order = 1
        if membership_discount > 0:
            conn.execute(
                "INSERT INTO payment_discount (payment_id,discount_type,discount_method,apply_order,discount_name,discount_rate,discount_amount,created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (payment_id, "MEMBERSHIP", "RATE", apply_order, "멤버십 할인", user["discount_rate"], membership_discount, paid_at)
            )
            apply_order += 1

        # 쿠폰 할인 기록
        if coupon_discount > 0 and coupon_row:
            conn.execute(
                "INSERT INTO payment_discount (payment_id,discount_type,discount_method,apply_order,coupon_id,user_coupon_id,discount_name,discount_amount,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (payment_id, "COUPON", coupon_row["discount_method"], apply_order,
                 coupon_row["coupon_id"], req.user_coupon_id, "쿠폰 할인", coupon_discount, paid_at)
            )
            conn.execute(
                "UPDATE user_coupon SET status='USED', used_at=? WHERE user_coupon_id=?",
                (paid_at, req.user_coupon_id)
            )

        # 포인트 사용 기록
        if user_id and use_point > 0:
            conn.execute(
                "INSERT INTO payment_point (payment_id,user_id,point_amount,created_at) VALUES (?,?,?,?)",
                (payment_id, user_id, use_point, paid_at)
            )
            conn.execute(
                "INSERT INTO point (user_id,amount,type,description,created_at) VALUES (?,?,'USE','포인트 사용',?)",
                (user_id, -use_point, paid_at)
            )
            conn.execute(
                "UPDATE user SET point_balance=point_balance-? WHERE user_id=?",
                (use_point, user_id)
            )

        # 주문 상태 업데이트 + 결제 연결
        if payment_type == "MOVIE":
            conn.execute(
                "UPDATE reservation SET status='PAID', payment_id=?, final_amount=?, updated_at=? WHERE reservation_id=?",
                (payment_id, final, paid_at, req.order_id)
            )
            # 티켓 발급
            seats = rows_to_list(conn.execute(
                "SELECT rs.* FROM reservation_seat rs WHERE rs.reservation_id=?",
                (req.order_id,)
            ).fetchall())
            for rs in seats:
                ticket_num = f"TK{req.order_id:04d}{rs['seat_id']:04d}"
                conn.execute(
                    "INSERT INTO ticket (reservation_id,reservation_seat_id,ticket_number,status,issued_at,created_at,updated_at) "
                    "VALUES (?,?,?,'ISSUED',?,?,?)",
                    (req.order_id, rs["reservation_seat_id"], ticket_num, paid_at, paid_at, paid_at)
                )

        elif payment_type == "ACTIVITY":
            conn.execute(
                "UPDATE activity_reservation SET status='PAID', payment_id=?, final_amount=?, updated_at=? "
                "WHERE activity_reservation_id=?",
                (payment_id, final, paid_at, req.order_id)
            )

        elif payment_type == "CONCESSION":
            conn.execute(
                "UPDATE concession_order SET status='PAID', payment_id=?, final_amount=?, updated_at=? "
                "WHERE concession_order_id=?",
                (payment_id, final, paid_at, req.order_id)
            )

        # 포인트 적립
        earn_rate = (user["point_rate"] or 1.0) if user_id else 0
        earn_point = int(final * earn_rate / 100)
        if user_id and earn_point > 0:
            label_map = {"MOVIE": "영화 예매 적립", "ACTIVITY": "액티비티 적립", "CONCESSION": "매점 주문 적립"}
            conn.execute(
                "INSERT INTO point (user_id,amount,type,description,created_at) VALUES (?,?,'EARN',?,?)",
                (user_id, earn_point, label_map.get(payment_type, "포인트 적립"), paid_at)
            )
            conn.execute(
                "UPDATE user SET point_balance=point_balance+? WHERE user_id=?",
                (earn_point, user_id)
            )

        return {
            "payment_id":           payment_id,
            "payment_type":         payment_type,
            "target_id":            req.order_id,
            "original_amount":      original_amount,
            "membership_discount":  membership_discount,
            "coupon_discount":      coupon_discount,
            "point_used":           use_point,
            "final_amount":         final,
            "earn_point":           earn_point,
        }


# ════════════════════════════════════════════════════════════
#  USERS (마이페이지)
# ════════════════════════════════════════════════════════════

@app.get("/users/{user_id}")
def get_user(user_id: int):
    with get_db() as conn:
        row = conn.execute(
            "SELECT u.*, mg.name AS grade_name, mg.discount_rate, mg.point_rate "
            "FROM user u LEFT JOIN membership_grade mg ON u.membership_grade_id=mg.membership_grade_id WHERE u.user_id=?",
            (user_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "사용자 없음")
        d = dict(row); d.pop("password", None)
        return d

@app.get("/users/{user_id}/points")
def get_user_points(user_id: int):
    with get_db() as conn:
        balance = conn.execute("SELECT point_balance FROM user WHERE user_id=?", (user_id,)).fetchone()
        history = rows_to_list(conn.execute(
            "SELECT * FROM point WHERE user_id=? ORDER BY created_at DESC LIMIT 20", (user_id,)
        ).fetchall())
        return {"balance": balance["point_balance"] if balance else 0, "history": history}

@app.get("/users/{user_id}/coupons")
def get_user_coupons(user_id: int):
    with get_db() as conn:
        return rows_to_list(conn.execute("""
            SELECT uc.*, c.name, c.description, c.discount_method, c.discount_value,
                   c.max_discount_amount, c.min_order_amount, c.target_type, c.end_date
            FROM user_coupon uc JOIN coupon c ON uc.coupon_id=c.coupon_id
            WHERE uc.user_id=? ORDER BY uc.issued_at DESC
        """, (user_id,)).fetchall())

@app.get("/cinemas")
def list_cinemas():
    with get_db() as conn:
        return rows_to_list(conn.execute("SELECT * FROM cinema WHERE status='OPEN'").fetchall())

@app.get("/admin/theaters")
def admin_list_theaters(admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        return rows_to_list(conn.execute(
            "SELECT t.*, c.name AS cinema_name FROM theater t JOIN cinema c ON t.cinema_id=c.cinema_id ORDER BY c.name, t.name"
        ).fetchall())


@app.get("/admin/movies")
def admin_list_movies(admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        movies = rows_to_list(conn.execute("SELECT * FROM movie WHERE status != 'INACTIVE' ORDER BY movie_id DESC").fetchall())
        for movie in movies:
            people = rows_to_list(conn.execute(
                "SELECT p.name, mp.role FROM person p JOIN movie_person mp ON p.person_id=mp.person_id WHERE mp.movie_id=? ORDER BY mp.movie_person_id",
                (movie["movie_id"],)
            ).fetchall())
            movie["directors"] = ", ".join([p["name"] for p in people if p["role"] == "DIRECTOR"])
            movie["actors"] = ", ".join([p["name"] for p in people if p["role"] == "ACTOR"])
        return movies

@app.post("/admin/movies", status_code=201)
def admin_create_movie(body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    screenings = body.pop("screenings", [])
    directors = body.pop("directors", "")
    actors = body.pop("actors", "")
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        ts = now()
        cur = conn.execute(
            "INSERT INTO movie (title,original_title,country,runtime,release_date,end_date,synopsis,poster_url,rating_grade,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (body.get("title"), clean_str(body.get("original_title")), clean_str(body.get("country")), int(body.get("runtime") or 0), clean_str(body.get("release_date")), clean_str(body.get("end_date")), clean_str(body.get("synopsis")), clean_str(body.get("poster_url")), clean_str(body.get("rating_grade"), "전체"), body.get("status") or "NOW_SHOWING", ts, ts)
        )
        movie_id = cur.lastrowid
        replace_movie_people(conn, movie_id, directors, actors, ts)
        create_screening_rows(conn, movie_id, screenings, ts)
        return {"movie_id": movie_id}

@app.patch("/admin/movies/{movie_id}")
def admin_update_movie(movie_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    directors = body.pop("directors", "")
    actors = body.pop("actors", "")
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        ts = now()
        conn.execute(
            "UPDATE movie SET title=?, original_title=?, country=?, runtime=?, release_date=?, end_date=?, synopsis=?, poster_url=?, rating_grade=?, status=?, updated_at=? WHERE movie_id=?",
            (body.get("title"), clean_str(body.get("original_title")), clean_str(body.get("country")), int(body.get("runtime") or 0), clean_str(body.get("release_date")), clean_str(body.get("end_date")), clean_str(body.get("synopsis")), clean_str(body.get("poster_url")), clean_str(body.get("rating_grade"), "전체"), body.get("status") or "NOW_SHOWING", ts, movie_id)
        )
        replace_movie_people(conn, movie_id, directors, actors, ts)
        return {"message": "영화 수정 완료"}

@app.delete("/admin/movies/{movie_id}")
def admin_delete_movie(movie_id: int, body: dict):
    with get_db() as conn:
        require_admin(conn, body.get("admin_user_id"))
        conn.execute("UPDATE movie SET status='INACTIVE', updated_at=? WHERE movie_id=?", (now(), movie_id))
        return {"message": "영화 삭제 완료"}

@app.get("/admin/movies/{movie_id}/screenings")
def admin_list_movie_screenings(movie_id: int, admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        return rows_to_list(conn.execute(
            "SELECT s.*, t.name AS theater_name, c.name AS cinema_name "
            "FROM screening s JOIN theater t ON s.theater_id=t.theater_id "
            "JOIN cinema c ON t.cinema_id=c.cinema_id "
            "WHERE s.movie_id=? ORDER BY s.screening_date, s.start_time",
            (movie_id,)
        ).fetchall())

@app.post("/admin/movies/{movie_id}/screenings", status_code=201)
def admin_create_movie_screening(movie_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        movie = conn.execute("SELECT movie_id FROM movie WHERE movie_id=? AND status!='INACTIVE'", (movie_id,)).fetchone()
        if not movie:
            raise HTTPException(404, "영화 없음")
        ts = now()
        create_screening_rows(conn, movie_id, [body], ts)
        row = conn.execute("SELECT last_insert_rowid() AS id").fetchone()
        return {"screening_id": row["id"]}

@app.patch("/admin/screenings/{screening_id}")
def admin_update_movie_screening(screening_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    theater_id = int(body.get("theater_id") or 0)
    screening_date = clean_str(body.get("screening_date")).strip()
    start_time = clean_str(body.get("start_time")).strip()
    end_time = clean_str(body.get("end_time")).strip()
    price = int(body.get("price") or 0)
    if not theater_id or not screening_date or not start_time or not end_time:
        raise HTTPException(400, "상영관, 날짜, 시작시간, 종료시간을 입력해 주세요")
    if price < 1:
        raise HTTPException(400, "영화 가격은 1원 이상이어야 합니다")
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        theater = conn.execute("SELECT theater_id FROM theater WHERE theater_id=?", (theater_id,)).fetchone()
        if not theater:
            raise HTTPException(404, "상영관 없음")
        screening = conn.execute("SELECT screening_id FROM screening WHERE screening_id=?", (screening_id,)).fetchone()
        if not screening:
            raise HTTPException(404, "상영시간 없음")
        conn.execute(
            "UPDATE screening SET theater_id=?, screening_date=?, start_time=?, end_time=?, price=?, updated_at=? WHERE screening_id=?",
            (theater_id, screening_date, start_time, end_time, price, now(), screening_id)
        )
        return {"message": "상영시간 수정 완료"}

@app.delete("/admin/screenings/{screening_id}")
def admin_delete_movie_screening(screening_id: int, body: dict):
    with get_db() as conn:
        require_admin(conn, body.get("admin_user_id"))
        used = conn.execute(
            "SELECT 1 FROM reservation WHERE screening_id=? AND status IN ('PENDING','RESERVED','PAID') LIMIT 1",
            (screening_id,)
        ).fetchone()
        if used:
            raise HTTPException(400, "예매가 있는 상영시간은 삭제할 수 없습니다")
        conn.execute("DELETE FROM screening WHERE screening_id=?", (screening_id,))
        return {"message": "상영시간 삭제 완료"}

@app.get("/admin/activities")
def admin_list_activities(admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        return rows_to_list(conn.execute("SELECT * FROM activity WHERE status != 'INACTIVE' ORDER BY activity_id DESC").fetchall())

@app.post("/admin/activities", status_code=201)
def admin_create_activity(body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    slots = body.pop("slots", [])
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        ts = now()
        cur = conn.execute(
            "INSERT INTO activity (name,type,description,duration,base_price,image_url,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (body.get("name"), clean_str(body.get("type")), clean_str(body.get("description")), int(body.get("duration") or 0), int(body.get("base_price") or 0), clean_str(body.get("image_url")), body.get("status") or "ACTIVE", ts, ts)
        )
        activity_id = cur.lastrowid
        create_activity_slot_rows(conn, activity_id, slots, ts)
        return {"activity_id": activity_id}

@app.patch("/admin/activities/{activity_id}")
def admin_update_activity(activity_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        conn.execute(
            "UPDATE activity SET name=?, type=?, description=?, duration=?, base_price=?, image_url=?, status=?, updated_at=? WHERE activity_id=?",
            (body.get("name"), clean_str(body.get("type")), clean_str(body.get("description")), int(body.get("duration") or 0), int(body.get("base_price") or 0), clean_str(body.get("image_url")), body.get("status") or "ACTIVE", now(), activity_id)
        )
        return {"message": "액티비티 수정 완료"}

@app.delete("/admin/activities/{activity_id}")
def admin_delete_activity(activity_id: int, body: dict):
    with get_db() as conn:
        require_admin(conn, body.get("admin_user_id"))
        conn.execute("UPDATE activity SET status='INACTIVE', updated_at=? WHERE activity_id=?", (now(), activity_id))
        return {"message": "액티비티 삭제 완료"}

@app.get("/admin/activities/{activity_id}/slots")
def admin_list_activity_slots(activity_id: int, admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        return rows_to_list(conn.execute(
            "SELECT * FROM activity_slot WHERE activity_id=? ORDER BY use_date, start_time",
            (activity_id,)
        ).fetchall())

@app.post("/admin/activities/{activity_id}/slots", status_code=201)
def admin_create_activity_slot(activity_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    use_date = clean_str(body.get("use_date")).strip()
    start_time = clean_str(body.get("start_time")).strip()
    end_time = clean_str(body.get("end_time")).strip()
    max_capacity = int(body.get("max_capacity") or 0)
    if not use_date or not start_time or not end_time:
        raise HTTPException(400, "날짜, 시작시간, 종료시간을 입력해 주세요")
    if max_capacity < 1:
        raise HTTPException(400, "정원은 1명 이상이어야 합니다")
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        activity = conn.execute("SELECT activity_id FROM activity WHERE activity_id=? AND status!='INACTIVE'", (activity_id,)).fetchone()
        if not activity:
            raise HTTPException(404, "액티비티 없음")
        ts = now()
        cur = conn.execute(
            "INSERT INTO activity_slot (activity_id,use_date,start_time,end_time,max_capacity,reserved_count,created_at,updated_at) VALUES (?,?,?,?,?,0,?,?)",
            (activity_id, use_date, start_time, end_time, max_capacity, ts, ts)
        )
        return {"slot_id": cur.lastrowid}

@app.patch("/admin/activity-slots/{slot_id}")
def admin_update_activity_slot(slot_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    use_date = clean_str(body.get("use_date")).strip()
    start_time = clean_str(body.get("start_time")).strip()
    end_time = clean_str(body.get("end_time")).strip()
    max_capacity = int(body.get("max_capacity") or 0)
    if not use_date or not start_time or not end_time:
        raise HTTPException(400, "날짜, 시작시간, 종료시간을 입력해 주세요")
    if max_capacity < 1:
        raise HTTPException(400, "정원은 1명 이상이어야 합니다")
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        slot = conn.execute("SELECT reserved_count FROM activity_slot WHERE slot_id=?", (slot_id,)).fetchone()
        if not slot:
            raise HTTPException(404, "시간대 없음")
        if max_capacity < slot["reserved_count"]:
            raise HTTPException(400, "이미 예약된 인원보다 정원을 낮출 수 없습니다")
        conn.execute(
            "UPDATE activity_slot SET use_date=?, start_time=?, end_time=?, max_capacity=?, updated_at=? WHERE slot_id=?",
            (use_date, start_time, end_time, max_capacity, now(), slot_id)
        )
        return {"message": "시간대 수정 완료"}

@app.delete("/admin/activity-slots/{slot_id}")
def admin_delete_activity_slot(slot_id: int, body: dict):
    with get_db() as conn:
        require_admin(conn, body.get("admin_user_id"))
        slot = conn.execute("SELECT reserved_count FROM activity_slot WHERE slot_id=?", (slot_id,)).fetchone()
        if not slot:
            raise HTTPException(404, "시간대 없음")
        if slot["reserved_count"] > 0:
            raise HTTPException(400, "예약된 인원이 있는 시간대는 삭제할 수 없습니다")
        conn.execute("DELETE FROM activity_slot WHERE slot_id=?", (slot_id,))
        return {"message": "시간대 삭제 완료"}

@app.get("/admin/products")
def admin_list_products(admin_user_id: int):
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        return rows_to_list(conn.execute("SELECT p.*, b.name AS brand_name FROM product p LEFT JOIN brand b ON p.brand_id=b.brand_id WHERE p.is_active=1 ORDER BY p.product_id DESC").fetchall())

@app.post("/admin/products", status_code=201)
def admin_create_product(body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        ts = now()
        cur = conn.execute(
            "INSERT INTO product (brand_id,name,category,price,image_url,description,is_active,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (int(body.get("brand_id") or 1), body.get("name"), body.get("category") or "FOOD", int(body.get("price") or 0), clean_str(body.get("image_url")), clean_str(body.get("description")), 1 if body.get("is_active", 1) else 0, ts, ts)
        )
        return {"product_id": cur.lastrowid}

@app.patch("/admin/products/{product_id}")
def admin_update_product(product_id: int, body: dict):
    admin_user_id = body.pop("admin_user_id", None)
    with get_db() as conn:
        require_admin(conn, admin_user_id)
        conn.execute(
            "UPDATE product SET brand_id=?, name=?, category=?, price=?, image_url=?, description=?, is_active=?, updated_at=? WHERE product_id=?",
            (int(body.get("brand_id") or 1), body.get("name"), body.get("category") or "FOOD", int(body.get("price") or 0), clean_str(body.get("image_url")), clean_str(body.get("description")), 1 if body.get("is_active", 1) else 0, now(), product_id)
        )
        return {"message": "먹거리 수정 완료"}

@app.delete("/admin/products/{product_id}")
def admin_delete_product(product_id: int, body: dict):
    with get_db() as conn:
        require_admin(conn, body.get("admin_user_id"))
        conn.execute("UPDATE product SET is_active=0, updated_at=? WHERE product_id=?", (now(), product_id))
        return {"message": "먹거리 삭제 완료"}


# ════════════════════════════════════════════════════════════
#  PENDING ORDERS (결제 대기 항목 조회)
# ════════════════════════════════════════════════════════════

@app.get("/pending-orders")
@app.get("/users/{user_id}/pending-orders")
def get_pending_orders(user_id: Optional[int] = None, guest_id: Optional[str] = None):
    reservation_owner_sql, reservation_owner_params = owner_filter("r", user_id, guest_id)
    activity_owner_sql, activity_owner_params = owner_filter("ar", user_id, guest_id)
    concession_owner_sql, concession_owner_params = owner_filter("", user_id, guest_id)
    with get_db() as conn:
        reservations = rows_to_list(conn.execute("""
            SELECT r.*, m.title, m.poster_url, s.screening_date, s.start_time, s.end_time,
                   ci.name AS cinema_name, t.name AS theater_name,
                   GROUP_CONCAT(se.row_name || se.seat_number) AS seats,
                   COUNT(rs.reservation_seat_id) AS seat_count
            FROM reservation r
            JOIN screening s  ON r.screening_id=s.screening_id
            JOIN movie     m  ON s.movie_id=m.movie_id
            JOIN theater   t  ON s.theater_id=t.theater_id
            JOIN cinema    ci ON t.cinema_id=ci.cinema_id
            LEFT JOIN reservation_seat rs ON rs.reservation_id=r.reservation_id
            LEFT JOIN seat se ON rs.seat_id=se.seat_id
            WHERE """ + reservation_owner_sql + """ AND r.status='PENDING'
            GROUP BY r.reservation_id
            ORDER BY r.created_at DESC
        """, reservation_owner_params).fetchall())

        activities = rows_to_list(conn.execute("""
            SELECT ar.*, a.name AS activity_name, a.type AS activity_type,
                   sl.use_date, sl.start_time, sl.end_time
            FROM activity_reservation ar
            JOIN activity      a  ON ar.activity_id=a.activity_id
            JOIN activity_slot sl ON ar.slot_id    =sl.slot_id
            WHERE """ + activity_owner_sql + """ AND ar.status='PENDING'
            ORDER BY ar.created_at DESC
        """, activity_owner_params).fetchall())

        concessions = rows_to_list(conn.execute(
            "SELECT * FROM concession_order WHERE " + concession_owner_sql + " AND status='PENDING' ORDER BY created_at DESC",
            concession_owner_params
        ).fetchall())
        for co in concessions:
            co["items"] = rows_to_list(conn.execute(
                "SELECT coi.*, p.name AS product_name FROM concession_order_item coi "
                "JOIN product p ON coi.product_id=p.product_id WHERE coi.concession_order_id=?",
                (co["concession_order_id"],)
            ).fetchall())

        return {
            "reservations": reservations,
            "activity_reservations": activities,
            "concession_orders": concessions,
        }


# ════════════════════════════════════════════════════════════
#  COMBINED CHECKOUT (통합 결제)
# ════════════════════════════════════════════════════════════

class CheckoutItem(BaseModel):
    type: str
    order_id: int

class CheckoutReq(BaseModel):
    user_id: Optional[int] = None
    guest_id: Optional[str] = None
    items: List[CheckoutItem]
    method: str = "CARD"
    use_point: int = 0
    user_coupon_id: Optional[int] = None
    mock_payment_info: Optional[Dict[str, Any]] = None

@app.post("/payments/checkout", status_code=201)
def checkout(req: CheckoutReq):
    user_id, guest_id = owner_values(req.user_id, req.guest_id)
    owner_sql, owner_params = owner_filter("", user_id, guest_id)
    with get_db() as conn:
        validate_payment_info(req.method, req.mock_payment_info)
        user = conn.execute(
            "SELECT u.*, mg.discount_rate, mg.point_rate FROM user u "
            "LEFT JOIN membership_grade mg ON u.membership_grade_id=mg.membership_grade_id WHERE u.user_id=?",
            (user_id,)
        ).fetchone()
        if not user and not guest_id:
            raise HTTPException(404, "사용자 없음")

        if not user:
            user = guest_user()

        orders = []
        total_original = 0

        for item in req.items:
            item_type = normalize_payment_type(item.type)
            if item_type == "MOVIE":
                row = conn.execute(
                    f"SELECT * FROM reservation WHERE reservation_id=? AND {owner_sql} AND status='PENDING'",
                    (item.order_id, *owner_params)
                ).fetchone()
                if not row:
                    raise HTTPException(400, f"예매 {item.order_id}: 없거나 결제 불가 상태")
                orders.append({"type": "MOVIE", "order_id": item.order_id, "amount": row["original_amount"]})
                total_original += row["original_amount"]

            elif item_type == "ACTIVITY":
                row = conn.execute(
                    f"SELECT * FROM activity_reservation WHERE activity_reservation_id=? AND {owner_sql} AND status='PENDING'",
                    (item.order_id, *owner_params)
                ).fetchone()
                if not row:
                    raise HTTPException(400, f"액티비티 예약 {item.order_id}: 없거나 결제 불가 상태")
                orders.append({"type": "ACTIVITY", "order_id": item.order_id, "amount": row["original_amount"]})
                total_original += row["original_amount"]

            elif item_type == "CONCESSION":
                row = conn.execute(
                    f"SELECT * FROM concession_order WHERE concession_order_id=? AND {owner_sql} AND status='PENDING'",
                    (item.order_id, *owner_params)
                ).fetchone()
                if not row:
                    raise HTTPException(400, f"매점 주문 {item.order_id}: 없거나 결제 불가 상태")
                orders.append({"type": "CONCESSION", "order_id": item.order_id, "amount": row["original_amount"]})
                total_original += row["original_amount"]

            else:
                raise HTTPException(400, f"잘못된 type: {item.type}")

        if not orders:
            raise HTTPException(400, "결제할 항목이 없습니다")

        final = total_original

        membership_discount = 0
        if user["discount_rate"] and user["discount_rate"] > 0:
            membership_discount = int(total_original * user["discount_rate"] / 100)
            final -= membership_discount

        payment_types = {o["type"] for o in orders}
        allowed_coupon_targets = ["ALL"] if len(payment_types) > 1 else [next(iter(payment_types)), "ALL"]

        coupon_discount = 0
        coupon_row = None
        if user_id and req.user_coupon_id:
            coupon_row = conn.execute(
                "SELECT uc.*, c.discount_method, c.discount_value, c.max_discount_amount, c.target_type, c.coupon_id "
                "FROM user_coupon uc JOIN coupon c ON uc.coupon_id=c.coupon_id "
                "WHERE uc.user_coupon_id=? AND uc.user_id=? AND uc.status='AVAILABLE'",
                (req.user_coupon_id, user_id)
            ).fetchone()
            if coupon_row and coupon_row["target_type"] in allowed_coupon_targets:
                if coupon_row["discount_method"] == "RATE":
                    coupon_discount = min(
                        int(final * coupon_row["discount_value"] / 100),
                        coupon_row["max_discount_amount"] or 999999
                    )
                else:
                    coupon_discount = coupon_row["discount_value"]
                final -= coupon_discount

        use_point = min(req.use_point, user["point_balance"], final)
        final -= use_point
        final = max(0, final)

        paid_at = now()
        provider = payment_provider(req.method, req.mock_payment_info)
        header_payment_type = next(iter(payment_types)) if len(payment_types) == 1 and len(orders) == 1 else "MIXED"
        header_target_id = orders[0]["order_id"] if len(orders) == 1 else None

        pay_cur = conn.execute(
            "INSERT INTO payment (user_id,guest_id,payment_type,target_id,payment_method,payment_status,payment_provider,paid_amount,original_amount,final_amount,method,status,paid_at,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,'PAID',?,?)",
            (user_id, guest_id, header_payment_type, header_target_id, req.method, "PAID", provider, final, total_original, final, req.method, paid_at, paid_at)
        )
        payment_id = pay_cur.lastrowid

        apply_order = 1
        if membership_discount > 0:
            conn.execute(
                "INSERT INTO payment_discount (payment_id,discount_type,discount_method,apply_order,discount_name,discount_rate,discount_amount,created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (payment_id, "MEMBERSHIP", "RATE", apply_order, "멤버십 할인", user["discount_rate"], membership_discount, paid_at)
            )
            apply_order += 1

        if coupon_discount > 0 and coupon_row:
            conn.execute(
                "INSERT INTO payment_discount (payment_id,discount_type,discount_method,apply_order,coupon_id,user_coupon_id,discount_name,discount_amount,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (payment_id, "COUPON", coupon_row["discount_method"], apply_order,
                 coupon_row["coupon_id"], req.user_coupon_id, "쿠폰 할인", coupon_discount, paid_at)
            )
            conn.execute(
                "UPDATE user_coupon SET status='USED', used_at=? WHERE user_coupon_id=?",
                (paid_at, req.user_coupon_id)
            )

        if user_id and use_point > 0:
            conn.execute(
                "INSERT INTO payment_point (payment_id,user_id,point_amount,created_at) VALUES (?,?,?,?)",
                (payment_id, user_id, use_point, paid_at)
            )
            conn.execute(
                "INSERT INTO point (user_id,amount,type,description,created_at) VALUES (?,?,'USE','포인트 사용',?)",
                (user_id, -use_point, paid_at)
            )
            conn.execute(
                "UPDATE user SET point_balance=point_balance-? WHERE user_id=?",
                (use_point, user_id)
            )

        for o in orders:
            item_final = int(final * o["amount"] / total_original) if total_original > 0 else 0
            conn.execute(
                "INSERT INTO payment_item (payment_id,payment_type,target_id,original_amount,final_amount,created_at) "
                "VALUES (?,?,?,?,?,?)",
                (payment_id, o["type"], o["order_id"], o["amount"], item_final, paid_at)
            )
            if o["type"] == "MOVIE":
                conn.execute(
                    "UPDATE reservation SET status='PAID', payment_id=?, final_amount=?, updated_at=? WHERE reservation_id=?",
                    (payment_id, item_final, paid_at, o["order_id"])
                )
                seats = rows_to_list(conn.execute(
                    "SELECT rs.* FROM reservation_seat rs WHERE rs.reservation_id=?", (o["order_id"],)
                ).fetchall())
                for rs in seats:
                    ticket_num = f"TK{o['order_id']:04d}{rs['seat_id']:04d}"
                    conn.execute(
                        "INSERT INTO ticket (reservation_id,reservation_seat_id,ticket_number,status,issued_at,created_at,updated_at) "
                        "VALUES (?,?,?,'ISSUED',?,?,?)",
                        (o["order_id"], rs["reservation_seat_id"], ticket_num, paid_at, paid_at, paid_at)
                    )
            elif o["type"] == "ACTIVITY":
                conn.execute(
                    "UPDATE activity_reservation SET status='PAID', payment_id=?, final_amount=?, updated_at=? "
                    "WHERE activity_reservation_id=?",
                    (payment_id, item_final, paid_at, o["order_id"])
                )
            elif o["type"] == "CONCESSION":
                conn.execute(
                    "UPDATE concession_order SET status='PAID', payment_id=?, final_amount=?, updated_at=? "
                    "WHERE concession_order_id=?",
                    (payment_id, item_final, paid_at, o["order_id"])
                )

        earn_rate = (user["point_rate"] or 1.0) if user_id else 0
        earn_point = int(final * earn_rate / 100)
        if user_id and earn_point > 0:
            conn.execute(
                "INSERT INTO point (user_id,amount,type,description,created_at) VALUES (?,?,'EARN','통합 결제 적립',?)",
                (user_id, earn_point, paid_at)
            )
            conn.execute(
                "UPDATE user SET point_balance=point_balance+? WHERE user_id=?",
                (earn_point, user_id)
            )

        return {
            "payment_id":          payment_id,
            "payment_type":        header_payment_type,
            "target_id":           header_target_id,
            "item_count":          len(orders),
            "items":               [{"payment_type": o["type"], "target_id": o["order_id"]} for o in orders],
            "original_amount":     total_original,
            "membership_discount": membership_discount,
            "coupon_discount":     coupon_discount,
            "point_used":          use_point,
            "final_amount":        final,
            "earn_point":          earn_point,
        }
