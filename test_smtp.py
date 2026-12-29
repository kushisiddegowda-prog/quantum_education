
import smtplib
import ssl

print("\n===== TESTING GMAIL PORT 465 =====")

try:
    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=20,
        context=ssl.create_default_context()
    ) as server:
        server.set_debuglevel(1)
        print("SSL CONNECTION SUCCESSFUL")
        print(server.ehlo())

except Exception as e:
    print("PORT 465 ERROR:", repr(e))


print("\n===== TESTING GMAIL PORT 587 =====")

try:
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
        server.set_debuglevel(1)
        server.ehlo()
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
        print("STARTTLS CONNECTION SUCCESSFUL")

except Exception as e:
    print("PORT 587 ERROR:", repr(e))
