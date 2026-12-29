
import os
import smtplib
import ssl
from pathlib import Path
from dotenv import load_dotenv
from email.mime.text import MIMEText

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

EMAIL = os.getenv("GMAIL_SENDER_EMAIL", "").strip()
APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")

server = None

try:
    print("Connecting to Gmail...")

    server = smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30,
        context=ssl.create_default_context()
    )

    print("Connected. Testing login...")

    server.login(EMAIL, APP_PASSWORD)

    print("GMAIL LOGIN SUCCESSFUL!")

    msg = MIMEText("Quantum Education Gmail test successful!")
    msg["Subject"] = "Quantum Education Test"
    msg["From"] = EMAIL
    msg["To"] = EMAIL

    server.send_message(msg)

    print("TEST EMAIL SENT SUCCESSFULLY!")

except Exception as e:
    print("EMAIL TEST FAILED")
    print(type(e).__name__, str(e))

finally:
    if server:
        try:
            server.quit()
        except Exception:
            pass
