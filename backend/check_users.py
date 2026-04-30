import sqlite3
conn = sqlite3.connect('cinema.db')
conn.row_factory = sqlite3.Row
cols = [c[1] for c in conn.execute('PRAGMA table_info("user")').fetchall()]
print('user columns:', cols)
rows = conn.execute('SELECT user_id, name, email, password, is_guest FROM "user" WHERE is_guest=0 LIMIT 5').fetchall()
for r in rows:
    print(dict(r))
conn.close()
