from app import get_db_connection

conn = get_db_connection()
cur = conn.cursor()

cur.execute("SELECT id, email, is_active FROM admins WHERE email = 'quanquantumeducation2026@gmail.com'")
rows = cur.fetchall()

if rows:
    print("ADMIN ACCOUNTS FOUND:")
    for row in rows:
        print(row)
else:
    print("NO ADMIN ACCOUNTS FOUND")

cur.close()
conn.close()