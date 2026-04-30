import sqlite3
conn = sqlite3.connect('cinema.db')
conn.row_factory = sqlite3.Row

print('=== reservations (최근 10개) ===')
for row in conn.execute('SELECT reservation_id, user_id, status FROM reservation ORDER BY created_at DESC LIMIT 10').fetchall():
    print(dict(row))

print('=== activity_reservations (최근 10개) ===')
for row in conn.execute('SELECT activity_reservation_id, user_id, status FROM activity_reservation ORDER BY created_at DESC LIMIT 10').fetchall():
    print(dict(row))

print('=== concession_orders (최근 10개) ===')
for row in conn.execute('SELECT concession_order_id, user_id, status FROM concession_order ORDER BY created_at DESC LIMIT 10').fetchall():
    print(dict(row))
