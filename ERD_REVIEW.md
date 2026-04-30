# 영화 예매 시스템 ERD 검토

## 검토 기준

- 기존 테이블 구조는 유지한다.
- 다대다 관계는 중간 테이블로 유지한다.
- 실제 서비스에서 필요한 누락 관계와 컬럼만 보완한다.
- 결제는 영화 예매, 액티비티 예약, 매점 주문을 하나의 결제 테이블로 연결할 수 있다.

## 핵심 관계

```mermaid
erDiagram
    membership_grade ||--o{ user : "등급 부여"
    user ||--o{ reservation : "영화 예매"
    user ||--o{ activity_reservation : "액티비티 예약"
    user ||--o{ concession_order : "매점 주문"
    user ||--o{ point : "포인트 이력"
    user ||--o{ user_coupon : "쿠폰 보유"

    movie ||--o{ screening : "상영"
    movie ||--o{ movie_genre : "장르 매핑"
    genre ||--o{ movie_genre : "장르 매핑"
    movie ||--o{ movie_company : "제작/배급 매핑"
    company ||--o{ movie_company : "제작/배급 매핑"
    movie ||--o{ movie_person : "출연/감독 매핑"
    person ||--o{ movie_person : "출연/감독 매핑"

    cinema ||--o{ theater : "상영관 보유"
    theater ||--o{ seat : "좌석 보유"
    theater ||--o{ screening : "상영 배정"
    screening ||--o{ reservation : "예매 대상"
    reservation ||--o{ reservation_seat : "예매 좌석"
    seat ||--o{ reservation_seat : "좌석 선택"
    reservation ||--o{ ticket : "티켓 발급"

    activity ||--o{ activity_slot : "운영 회차"
    activity_slot ||--o{ activity_reservation : "예약 대상"

    brand ||--o{ product : "상품 브랜드"
    product ||--o{ inventory : "재고"
    concession_order ||--o{ concession_order_item : "주문 상세"
    product ||--o{ concession_order_item : "주문 상품"

    payment ||--o{ reservation : "결제 연결"
    payment ||--o{ activity_reservation : "결제 연결"
    payment ||--o{ concession_order : "결제 연결"
    payment ||--o{ payment_item : "결제 대상 상세"
    payment ||--o{ payment_discount : "할인 이력"
    payment ||--o{ payment_point : "포인트 사용"
    coupon ||--o{ user_coupon : "회원 발급"
    user_coupon ||--o{ payment_discount : "쿠폰 사용"
```

## 테이블 역할

| 테이블 | 역할 |
|---|---|
| membership_grade | 회원 등급, 최소 누적금액, 할인율, 적립률 관리 |
| user | 회원/관리자/비회원 계정과 포인트 잔액 관리 |
| point | 포인트 적립/사용/취소 이력 |
| movie | 영화 기본 정보 |
| genre | 장르 코드 |
| movie_genre | 영화와 장르의 다대다 연결 |
| person | 감독, 배우 등 인물 정보 |
| movie_person | 영화와 인물의 다대다 연결 및 역할 정보 |
| company | 제작사, 배급사 등 회사 정보 |
| movie_company | 영화와 회사의 다대다 연결 및 회사 역할 |
| cinema | 영화관 지점 |
| theater | 영화관 내 상영관 |
| seat | 상영관 좌석 마스터 |
| screening | 영화별 상영 일정 |
| price_policy | 상영별 가격 정책 |
| reservation | 영화 예매 주문 헤더 |
| reservation_seat | 예매 좌석 상세 |
| ticket | 결제 완료 후 발급되는 입장권 |
| activity | 영화관 부가 체험/액티비티 상품 |
| activity_slot | 액티비티 운영 날짜/시간/정원 |
| activity_reservation | 액티비티 예약 주문 |
| brand | 매점 상품 브랜드 |
| product | 매점 상품 |
| inventory | 상품 재고 및 유통기한 |
| concession_order | 매점 주문 헤더 |
| concession_order_item | 매점 주문 상세 |
| coupon | 쿠폰 정책 |
| user_coupon | 회원이 보유한 쿠폰 |
| payment | 결제 헤더 |
| payment_item | 한 결제에 포함된 영화/매점/액티비티 대상 상세 |
| payment_discount | 멤버십/쿠폰 할인 적용 이력 |
| payment_point | 결제 시 사용한 포인트 |
| review | 영화 리뷰 |
| wishlist | 회원 관심 영화 |

## 보완하면 좋은 컬럼과 제약

| 대상 | 보완 내용 | 이유 |
|---|---|---|
| movie_genre | UNIQUE(movie_id, genre_id) | 같은 영화에 같은 장르 중복 방지 |
| movie_person | UNIQUE(movie_id, person_id, role, character_name) | 출연/감독 매핑 중복 방지 |
| movie_company | UNIQUE(movie_id, company_id, role) | 제작사/배급사 중복 방지 |
| seat | UNIQUE(theater_id, row_name, seat_number) | 한 상영관 내 좌석 번호 중복 방지 |
| screening | status 컬럼 | 상영 예정, 매진, 취소 상태 관리 |
| screening | UNIQUE(theater_id, screening_date, start_time) | 같은 상영관 같은 시간 중복 상영 방지 |
| reservation_seat | UNIQUE(reservation_id, seat_id) | 한 예매 안에서 같은 좌석 중복 방지 |
| ticket | UNIQUE(ticket_number) | 티켓 번호 중복 방지 |
| activity_slot | status 컬럼 | 운영, 마감, 취소 상태 관리 |
| concession_order | pickup_number, pickup_status | 실제 매점 주문 수령 흐름 관리 |
| inventory | cinema_id 또는 store_id | 지점별 재고 관리가 필요할 때 |
| payment | payment_type, target_id | 단건 결제의 대상 타입과 대상 ID 저장 |
| payment_item | payment_type, target_id | 통합 결제 시 여러 결제 대상 저장 |
| payment | pg_provider, transaction_id | 실제 PG 결제 승인번호 추적 |
| payment | approved_at, cancelled_amount | 부분 취소/환불 대응 |
| coupon | valid_days_after_issue | 발급일 기준 만료 쿠폰 대응 |
| user_coupon | used_payment_id | 어느 결제에서 사용됐는지 직접 추적 |
| point | payment_id nullable FK | 포인트 발생 원인 결제 추적 |

## 실제 서비스 기준 검증

현재 구조는 학습용/프로토타입 영화 예매 서비스로는 충분히 타당하다. 회원, 영화, 상영, 좌석, 예매, 결제, 쿠폰, 포인트, 매점, 액티비티가 분리되어 있고, 영화-장르, 영화-제작사, 영화-인물 같은 다대다 관계도 중간 테이블로 유지되어 있다.

실서비스 기준으로는 결제와 주문 상태 관리가 가장 중요하다. 현재처럼 `payment` 하나에 `reservation`, `activity_reservation`, `concession_order`가 각각 FK로 연결되는 구조는 통합 결제에 맞다. 단건 결제는 `payment.payment_type`에 `MOVIE`, `CONCESSION`, `ACTIVITY`를 저장하고 `target_id`에 대상 ID를 저장한다. 여러 건을 한 번에 결제하면 `payment.payment_type`은 `MIXED`로 저장하고, 실제 대상 목록은 `payment_item.payment_type`과 `payment_item.target_id`로 모두 남기는 방식이 적절하다.

가장 큰 보완점은 중복 방지 제약과 취소/환불 이력이다. 좌석 중복, 상영관 시간 중복, 티켓 번호 중복은 DB 제약으로 막는 것이 안전하다. 환불은 단순히 `payment.status='REFUNDED'`만 두기보다 환불 금액, 환불 사유, 환불 일시를 별도 이력으로 남기면 실제 서비스에 더 가깝다.

## 결론

큰 구조 변경은 필요 없다. 현재 ERD는 방향이 맞고, 중간 테이블도 적절하게 사용하고 있다. 보완은 `UNIQUE` 제약, 상태 컬럼, PG 거래번호, 수령 상태, 환불/포인트 추적 컬럼 중심으로 추가하면 된다.
