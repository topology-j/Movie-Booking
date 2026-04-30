import sqlite3, datetime, hashlib
from contextlib import contextmanager

DB_PATH = "cinema.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS membership_grade (
                membership_grade_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name        VARCHAR(50)    NOT NULL,
                min_spent   INTEGER        DEFAULT 0,
                discount_rate REAL         DEFAULT 0,
                point_rate    REAL         DEFAULT 1,
                created_at  DATETIME       DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME       DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user (
                user_id             INTEGER PRIMARY KEY AUTOINCREMENT,
                is_guest            BOOLEAN  DEFAULT 0,
                name                VARCHAR(20),
                password            VARCHAR(100),
                phone               VARCHAR(20),
                address             VARCHAR(100),
                address_detail      VARCHAR(100),
                postal_code         VARCHAR(10),
                membership_grade_id INTEGER  REFERENCES membership_grade(membership_grade_id),
                role                VARCHAR(20) DEFAULT 'USER',
                email               VARCHAR(150) UNIQUE,
                point_balance       INTEGER  DEFAULT 0,
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS point (
                point_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER  REFERENCES user(user_id),
                amount      INTEGER,
                type        VARCHAR(20),
                description VARCHAR(255),
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS movie (
                movie_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                title          VARCHAR(100) NOT NULL,
                original_title VARCHAR(100),
                country        VARCHAR(50),
                runtime        INTEGER,
                release_date   DATE,
                end_date       DATE,
                synopsis       TEXT,
                poster_url     VARCHAR(255),
                rating_grade   VARCHAR(20),
                status         VARCHAR(20) DEFAULT 'NOW_SHOWING',
                created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS genre (
                genre_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name       VARCHAR(50) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS movie_genre (
                movie_genre_id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id       INTEGER REFERENCES movie(movie_id),
                genre_id       INTEGER REFERENCES genre(genre_id),
                created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS person (
                person_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                name          VARCHAR(100),
                birth_date    DATE,
                gender        VARCHAR(10),
                nationality   VARCHAR(50),
                profile_image VARCHAR(255),
                created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS movie_person (
                movie_person_id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id        INTEGER REFERENCES movie(movie_id),
                person_id       INTEGER REFERENCES person(person_id),
                role            VARCHAR(20),
                character_name  VARCHAR(100),
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS company (
                company_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name       VARCHAR(100),
                country    VARCHAR(50),
                logo_url   VARCHAR(255),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS movie_company (
                movie_company_id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id         INTEGER REFERENCES movie(movie_id),
                company_id       INTEGER REFERENCES company(company_id),
                role             VARCHAR(20),
                created_at       DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS cinema (
                cinema_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name           VARCHAR(100),
                region         VARCHAR(50),
                address        VARCHAR(100),
                address_detail VARCHAR(100),
                postal_code    VARCHAR(10),
                phone          VARCHAR(20),
                status         VARCHAR(20) DEFAULT 'OPEN',
                directions     VARCHAR(255)
            );

            CREATE TABLE IF NOT EXISTS theater (
                theater_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                cinema_id    INTEGER REFERENCES cinema(cinema_id),
                name         VARCHAR(50),
                floor        INTEGER,
                total_seats  INTEGER,
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS seat (
                seat_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                theater_id  INTEGER REFERENCES theater(theater_id),
                row_name    VARCHAR(10),
                seat_number INTEGER,
                seat_type   VARCHAR(20) DEFAULT '일반',
                is_active   BOOLEAN DEFAULT 1,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS screening (
                screening_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id       INTEGER REFERENCES movie(movie_id),
                theater_id     INTEGER REFERENCES theater(theater_id),
                screening_date DATE,
                start_time     TIME,
                end_time       TIME,
                price          INTEGER,
                created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS price_policy (
                price_policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
                screening_id    INTEGER REFERENCES screening(screening_id),
                policy_name     VARCHAR(50),
                age_type        VARCHAR(20),
                price           INTEGER,
                discount_method VARCHAR(20),
                discount_value  INTEGER,
                start_date      DATE,
                end_date        DATE,
                start_time      TIME,
                end_time        TIME
            );

            CREATE TABLE IF NOT EXISTS payment (
                payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER REFERENCES user(user_id),
                guest_id        VARCHAR(80),
                payment_type    VARCHAR(20),
                target_id       INTEGER,
                payment_method  VARCHAR(20),
                payment_status  VARCHAR(20) DEFAULT 'READY',
                payment_provider VARCHAR(100),
                paid_amount     INTEGER,
                original_amount INTEGER,
                final_amount    INTEGER,
                method          VARCHAR(20),
                status          VARCHAR(20) DEFAULT 'PAID',
                paid_at         DATETIME,
                refunded_at     DATETIME,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS payment_item (
                payment_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id      INTEGER REFERENCES payment(payment_id),
                payment_type    VARCHAR(20),
                target_id       INTEGER,
                original_amount INTEGER,
                final_amount    INTEGER,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reservation (
                reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id        INTEGER REFERENCES user(user_id),
                guest_id       VARCHAR(80),
                screening_id   INTEGER REFERENCES screening(screening_id),
                payment_id     INTEGER REFERENCES payment(payment_id),
                reserved_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
                original_amount INTEGER,
                final_amount    INTEGER,
                status         VARCHAR(20) DEFAULT 'RESERVED',
                cancelled_at   DATETIME,
                created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reservation_seat (
                reservation_seat_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id      INTEGER REFERENCES reservation(reservation_id),
                seat_id             INTEGER REFERENCES seat(seat_id),
                price               INTEGER,
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ticket (
                ticket_id           INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id      INTEGER REFERENCES reservation(reservation_id),
                reservation_seat_id INTEGER REFERENCES reservation_seat(reservation_seat_id),
                ticket_number       VARCHAR(50),
                qr_code_url         VARCHAR(255),
                issued_at           DATETIME,
                used_at             DATETIME,
                cancelled_at        DATETIME,
                status              VARCHAR(20) DEFAULT 'ISSUED',
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS review (
                review_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER REFERENCES user(user_id),
                movie_id   INTEGER REFERENCES movie(movie_id),
                rating     INTEGER,
                content    TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS wishlist (
                wishlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER REFERENCES user(user_id),
                movie_id    INTEGER REFERENCES movie(movie_id),
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS activity (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name        VARCHAR(100),
                type        VARCHAR(30),
                description VARCHAR(255),
                duration    INTEGER,
                base_price  INTEGER,
                image_url   VARCHAR(255),
                status      VARCHAR(20) DEFAULT 'ACTIVE',
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS activity_slot (
                slot_id        INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_id    INTEGER REFERENCES activity(activity_id),
                use_date       DATE,
                start_time     TIME,
                end_time       TIME,
                max_capacity   INTEGER,
                reserved_count INTEGER DEFAULT 0,
                created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS activity_reservation (
                activity_reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id                 INTEGER REFERENCES user(user_id),
                guest_id                VARCHAR(80),
                activity_id             INTEGER REFERENCES activity(activity_id),
                slot_id                 INTEGER REFERENCES activity_slot(slot_id),
                payment_id              INTEGER REFERENCES payment(payment_id),
                people_count            INTEGER,
                original_amount         INTEGER,
                final_amount            INTEGER,
                status                  VARCHAR(20) DEFAULT 'RESERVED',
                cancelled_at            DATETIME,
                created_at              DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS brand (
                brand_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name       VARCHAR(100),
                country    VARCHAR(50),
                logo_url   VARCHAR(255),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS product (
                product_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                brand_id    INTEGER REFERENCES brand(brand_id),
                name        VARCHAR(100),
                category    VARCHAR(20),
                price       INTEGER,
                image_url   VARCHAR(255),
                description VARCHAR(255),
                is_active   BOOLEAN DEFAULT 1,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS inventory (
                inventory_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id      INTEGER REFERENCES product(product_id),
                quantity        INTEGER,
                expiration_date DATE,
                received_at     DATETIME,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS concession_order (
                concession_order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id             INTEGER REFERENCES user(user_id),
                guest_id            VARCHAR(80),
                payment_id          INTEGER REFERENCES payment(payment_id),
                original_amount     INTEGER,
                final_amount        INTEGER,
                status              VARCHAR(20) DEFAULT 'ORDERED',
                cancelled_at        DATETIME,
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS concession_order_item (
                concession_order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                concession_order_id      INTEGER REFERENCES concession_order(concession_order_id),
                product_id               INTEGER REFERENCES product(product_id),
                quantity                 INTEGER,
                price                    INTEGER,
                created_at               DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS coupon (
                coupon_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name               VARCHAR(100),
                description        VARCHAR(255),
                discount_method    VARCHAR(20),
                discount_value     INTEGER,
                max_discount_amount INTEGER,
                min_order_amount   INTEGER DEFAULT 0,
                target_type        VARCHAR(20) DEFAULT 'ALL',
                is_stackable       BOOLEAN DEFAULT 0,
                is_multiple_usable BOOLEAN DEFAULT 0,
                start_date         DATE,
                end_date           DATE,
                is_active          BOOLEAN DEFAULT 1,
                issuer             VARCHAR(50),
                created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at         DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_coupon (
                user_coupon_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id        INTEGER REFERENCES user(user_id),
                coupon_id      INTEGER REFERENCES coupon(coupon_id),
                status         VARCHAR(20) DEFAULT 'AVAILABLE',
                issued_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                used_at        DATETIME,
                expired_at     DATETIME
            );

            CREATE TABLE IF NOT EXISTS payment_discount (
                payment_discount_id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id          INTEGER REFERENCES payment(payment_id),
                discount_type       VARCHAR(20),
                discount_method     VARCHAR(20),
                apply_order         INTEGER,
                coupon_id           INTEGER REFERENCES coupon(coupon_id),
                user_coupon_id      INTEGER REFERENCES user_coupon(user_coupon_id),
                discount_name       VARCHAR(100),
                discount_rate       REAL,
                discount_amount     INTEGER,
                created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS payment_point (
                payment_point_id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id       INTEGER REFERENCES payment(payment_id),
                user_id          INTEGER REFERENCES user(user_id),
                point_amount     INTEGER,
                created_at       DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)
        _ensure_schema(conn)
        _seed(conn)


def _ensure_schema(conn):
    for table in ("payment", "reservation", "activity_reservation", "concession_order"):
        cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if "guest_id" not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN guest_id VARCHAR(80)")

    payment_cols = {row["name"] for row in conn.execute("PRAGMA table_info(payment)").fetchall()}
    if "payment_type" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN payment_type VARCHAR(20)")
    if "target_id" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN target_id INTEGER")
    if "payment_method" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN payment_method VARCHAR(20)")
    if "payment_status" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN payment_status VARCHAR(20) DEFAULT 'READY'")
    if "payment_provider" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN payment_provider VARCHAR(100)")
    if "paid_amount" not in payment_cols:
        conn.execute("ALTER TABLE payment ADD COLUMN paid_amount INTEGER")
    activity_images = {
        1: "/activity-vr.svg",
        2: "/activity-bowling.svg",
        3: "/activity-arcade.svg",
        4: "/activity-cafe.svg",
    }
    for activity_id, image_url in activity_images.items():
        conn.execute(
            "UPDATE activity SET image_url=? WHERE activity_id=? AND (image_url IS NULL OR image_url='')",
            (image_url, activity_id),
        )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payment_item (
            payment_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            payment_id      INTEGER REFERENCES payment(payment_id),
            payment_type    VARCHAR(20),
            target_id       INTEGER,
            original_amount INTEGER,
            final_amount    INTEGER,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)


def _hash(pw): return hashlib.sha256(pw.encode()).hexdigest()


def _seed(conn):
    now = datetime.datetime.now().isoformat()
    today = datetime.date.today().isoformat()

    # ── 회원 등급 ──────────────────────────────────────────────
    conn.execute("INSERT OR IGNORE INTO membership_grade VALUES (1,'일반',0,0.0,1.0,?,?)", (now,now))
    conn.execute("INSERT OR IGNORE INTO membership_grade VALUES (2,'VIP',500000,5.0,2.0,?,?)", (now,now))

    # ── 사용자 ────────────────────────────────────────────────
    conn.execute(
        "INSERT OR IGNORE INTO user (user_id,name,password,email,role,membership_grade_id,point_balance,created_at,updated_at) "
        "VALUES (1,'홍길동',?,?,?,2,3500,?,?)",
        (_hash("user1234"), "hong@cinema.com", "USER", now, now)
    )
    conn.execute(
        "INSERT OR IGNORE INTO user (user_id,name,password,email,role,membership_grade_id,point_balance,created_at,updated_at) "
        "VALUES (2,'관리자',?,?,?,1,0,?,?)",
        (_hash("admin1234"), "admin@cinema.com", "ADMIN", now, now)
    )

    # ── 장르 ──────────────────────────────────────────────────
    for gid, gname in [(1,"SF"),(2,"액션"),(3,"드라마"),(4,"스릴러"),(5,"코미디"),(6,"어드벤처")]:
        conn.execute("INSERT OR IGNORE INTO genre VALUES (?,?,?,?)", (gid, gname, now, now))

    # ── 영화 ──────────────────────────────────────────────────
    movies = [
        (1,"인터스텔라","Interstellar","미국",169,"2014-11-06","2026-12-31",
         "시간과 공간을 초월한 우주 탐험 이야기","https://via.placeholder.com/300x450/1a1a2e/e0a820?text=인터스텔라",
         "12세","NOW_SHOWING"),
        (2,"듄: 파트2","Dune: Part Two","미국",166,"2024-02-28","2026-12-31",
         "아라키스의 전쟁, 폴 아트레이데스의 복수","https://via.placeholder.com/300x450/1a1a2e/e0a820?text=듄:파트2",
         "12세","NOW_SHOWING"),
        (3,"오펜하이머","Oppenheimer","미국",180,"2023-08-15","2026-12-31",
         "원자폭탄의 아버지, 오펜하이머의 이야기","https://via.placeholder.com/300x450/1a1a2e/e0a820?text=오펜하이머",
         "15세","NOW_SHOWING"),
        (4,"범죄도시4","The Roundup 4","한국",109,"2024-04-24","2026-12-31",
         "마석도 형사의 네 번째 활약","https://via.placeholder.com/300x450/1a1a2e/e0a820?text=범죄도시4",
         "15세","NOW_SHOWING"),
        (5,"쿵푸팬더4","Kung Fu Panda 4","미국",94,"2024-03-08","2026-12-31",
         "포의 새로운 모험이 시작된다","https://via.placeholder.com/300x450/1a1a2e/e0a820?text=쿵푸팬더4",
         "전체","COMING_SOON"),
    ]
    for m in movies:
        conn.execute(
            "INSERT OR IGNORE INTO movie (movie_id,title,original_title,country,runtime,release_date,end_date,synopsis,poster_url,rating_grade,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (*m, now, now)
        )

    # ── 영화-장르 ──────────────────────────────────────────────
    for mgid, mid, gid in [(1,1,1),(2,1,3),(3,2,1),(4,2,6),(5,3,3),(6,3,4),(7,4,2),(8,4,5),(9,5,5),(10,5,6)]:
        conn.execute("INSERT OR IGNORE INTO movie_genre VALUES (?,?,?,?)", (mgid,mid,gid,now))

    # ── 인물 ──────────────────────────────────────────────────
    persons = [
        (1,"매튜 맥커너히","1969-11-04","남","미국",""),
        (2,"크리스토퍼 놀란","1970-07-30","남","영국",""),
        (3,"티모시 샬라메","2995-12-27","남","미국",""),
        (4,"드니 빌뇌브","1967-10-03","남","캐나다",""),
        (5,"킬리언 머피","1976-05-25","남","아일랜드",""),
        (6,"마동석","1971-03-01","남","한국",""),
    ]
    for p in persons:
        conn.execute(
            "INSERT OR IGNORE INTO person (person_id,name,birth_date,gender,nationality,profile_image,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
            (*p, now, now)
        )

    for mpid, mid, pid, role, char in [
        (1,1,1,"ACTOR","쿠퍼"),(2,1,2,"DIRECTOR",None),
        (3,2,3,"ACTOR","폴 아트레이데스"),(4,2,4,"DIRECTOR",None),
        (5,3,5,"ACTOR","오펜하이머"),(6,3,2,"DIRECTOR",None),
        (7,4,6,"ACTOR","마석도"),
    ]:
        conn.execute("INSERT OR IGNORE INTO movie_person VALUES (?,?,?,?,?,?)", (mpid,mid,pid,role,char,now))

    # ── 리뷰 ──────────────────────────────────────────────────
    reviews = [
        (1,1,1,10,"우주를 배경으로 한 최고의 SF 영화. 음악과 영상미가 압도적입니다."),
        (2,1,2,9,"감동적인 결말. 몇 번을 봐도 새로운 감동이 있어요."),
        (3,2,1,9,"스케일이 엄청납니다. 촬영 기술에 감탄했어요."),
        (4,3,1,8,"역사적 사실을 이렇게 긴장감 있게 풀어내다니."),
        (5,4,1,9,"마동석은 역시 믿고 보는 배우. 통쾌한 액션!"),
    ]
    for r in reviews:
        conn.execute("INSERT OR IGNORE INTO review (review_id,movie_id,user_id,rating,content,created_at,updated_at) VALUES (?,?,?,?,?,?,?)", (*r,now,now))

    # ── 영화관 ────────────────────────────────────────────────
    conn.execute(
        "INSERT OR IGNORE INTO cinema VALUES (1,'CGV 강남','강남','서울 강남구 강남대로 438','지하 1층','06044','02-1544-1122','OPEN','강남역 10번 출구 도보 5분')"
    )

    # ── 상영관 + 좌석 ─────────────────────────────────────────
    conn.execute("INSERT OR IGNORE INTO theater VALUES (1,1,'1관',2,30,?,?)", (now,now))
    conn.execute("INSERT OR IGNORE INTO theater VALUES (2,1,'2관',3,30,?,?)", (now,now))

    seat_id = 1
    for tid in [1, 2]:
        for row in ["A","B","C"]:
            for num in range(1, 11):
                stype = "커플" if num >= 9 else "일반"
                conn.execute(
                    "INSERT OR IGNORE INTO seat VALUES (?,?,?,?,?,1,?,?)",
                    (seat_id, tid, row, num, stype, now, now)
                )
                seat_id += 1

    # ── 상영 일정 ─────────────────────────────────────────────
    dates = ["2026-04-28", "2026-04-29", "2026-04-30"]
    sid = 1
    times = [("10:00","12:00"),("14:00","16:30"),("19:00","21:30")]
    for mid in [1,2,3,4]:
        for d in dates[:2]:
            st, et = times[sid % 3]
            conn.execute(
                "INSERT OR IGNORE INTO screening VALUES (?,?,?,?,?,?,14000,?,?)",
                (sid, mid, (mid%2)+1, d, st, et, now, now)
            )
            sid += 1

    # ── 액티비티 ──────────────────────────────────────────────
    acts = [
        (1,"VR 체험","VR","최신 VR 기기로 즐기는 메타버스 게임",60,15000,"/activity-vr.svg"),
        (2,"볼링","볼링","1게임 기준, 신발 포함",30,8000,"/activity-bowling.svg"),
        (3,"오락실","오락실","무제한 오락실 이용권",120,12000,"/activity-arcade.svg"),
        (4,"카페","카페","프리미엄 카페 음료 1잔 포함",0,7000,"/activity-cafe.svg"),
    ]
    for a in acts:
        conn.execute("INSERT OR IGNORE INTO activity VALUES (?,?,?,?,?,?,?,?,?,?)", (*a,"ACTIVE",now,now))

    slot_id = 1
    for aid in [1,2,3,4]:
        for d in ["2026-04-28","2026-04-29","2026-04-30"]:
            for st, et in [("10:00","11:00"),("13:00","14:00"),("16:00","17:00"),("19:00","20:00")]:
                conn.execute("INSERT OR IGNORE INTO activity_slot VALUES (?,?,?,?,?,10,0,?,?)", (slot_id,aid,d,st,et,now,now))
                slot_id += 1

    # ── 브랜드 + 상품 ─────────────────────────────────────────
    conn.execute("INSERT OR IGNORE INTO brand VALUES (1,'CGV 매점','한국','',?,?)", (now,now))
    conn.execute("INSERT OR IGNORE INTO brand VALUES (2,'롯데리아','한국','',?,?)", (now,now))

    products = [
        (1,1,"버터팝콘(대)","FOOD",7000,"","바삭하고 고소한 버터팝콘",1),
        (2,1,"카라멜팝콘(대)","FOOD",7500,"","달콤한 카라멜팝콘",1),
        (3,1,"콜라(대)","DRINK",4500,"","시원한 코카콜라",1),
        (4,1,"팝콘+콜라 콤보","SET",10000,"","팝콘(중)+콜라(중) 세트",1),
        (5,1,"나초+살사소스","SNACK",8500,"","바삭한 나초와 살사소스",1),
        (6,2,"핫도그","FOOD",4000,"","따끈한 롯데리아 핫도그",1),
        (7,2,"아이스크림","SNACK",3500,"","바닐라 소프트 아이스크림",1),
    ]
    for p in products:
        conn.execute("INSERT OR IGNORE INTO product VALUES (?,?,?,?,?,?,?,?,?,?)", (*p,now,now))

    for pid in range(1, 8):
        conn.execute("INSERT OR IGNORE INTO inventory VALUES (?,?,100,'2026-12-31',?,?,?)", (pid,pid,now,now,now))

    # ── 쿠폰 ──────────────────────────────────────────────────
    conn.execute(
        "INSERT OR IGNORE INTO coupon VALUES (1,'신규 가입 쿠폰','첫 예매 10% 할인','RATE',10,5000,10000,'MOVIE',0,0,'2026-01-01','2026-12-31',1,'CGV',?,?)",
        (now,now)
    )
    conn.execute(
        "INSERT OR IGNORE INTO coupon VALUES (2,'매점 할인 쿠폰','매점 2000원 할인','AMOUNT',2000,2000,5000,'CONCESSION',0,0,'2026-01-01','2026-12-31',1,'CGV',?,?)",
        (now,now)
    )

    conn.execute(
        "INSERT OR IGNORE INTO user_coupon VALUES (1,1,1,'AVAILABLE',?,NULL,'2026-12-31')", (now,)
    )
    conn.execute(
        "INSERT OR IGNORE INTO user_coupon VALUES (2,1,2,'AVAILABLE',?,NULL,'2026-12-31')", (now,)
    )

    # ── 포인트 내역 샘플 ──────────────────────────────────────
    conn.execute("INSERT OR IGNORE INTO point VALUES (1,1,2000,'EARN','인터스텔라 예매 적립',?)", (now,))
    conn.execute("INSERT OR IGNORE INTO point VALUES (2,1,1500,'EARN','범죄도시4 예매 적립',?)", (now,))
