import sqlite3
conn = sqlite3.connect('cinema.db')
conn.row_factory = sqlite3.Row

print("=== 최근 예매 ===")
for r in conn.execute('SELECT reservation_id, user_id, status, payment_id FROM reservation ORDER BY reservation_id DESC LIMIT 5').fetchall():
    print(dict(r))

print("\n=== 최근 액티비티 ===")
for r in conn.execute('SELECT activity_reservation_id, user_id, status FROM activity_reservation ORDER BY activity_reservation_id DESC LIMIT 5').fetchall():
    print(dict(r))

print("\n=== 최근 매점 ===")
for r in conn.execute('SELECT concession_order_id, user_id, status FROM concession_order ORDER BY concession_order_id DESC LIMIT 5').fetchall():
    print(dict(r))
