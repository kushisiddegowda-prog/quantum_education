import os
from getpass import getpass
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from app import get_db_connection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def main():
    print("Create the first Quantum Education administrator")
    name = input("Administrator name: ").strip()
    email = input("Administrator email: ").strip().lower()
    password = getpass("Password (minimum 10 characters): ")
    confirm = getpass("Confirm password: ")
    if not name or not email or len(password) < 10 or password != confirm:
        raise SystemExit("Invalid details, password too short, or passwords do not match.")
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            email VARCHAR(255) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
        cur.execute("INSERT INTO admins (full_name, email, password_hash) VALUES (%s, %s, %s)",
                    (name, email, generate_password_hash(password)))
        conn.commit()
        print("Admin account created. Open http://127.0.0.1:5000/admin/login")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
