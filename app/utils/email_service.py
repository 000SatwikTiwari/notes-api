import smtplib
from email.mime.text import MIMEText
from app.config.settings import EMAIL_USER, EMAIL_PASS

def send_otp_email(receiver_email, otp):
    msg = MIMEText(f"Your OTP is {otp}")
    msg["Subject"] = "OTP Verification"
    msg["From"] = EMAIL_USER
    msg["To"] = receiver_email

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(EMAIL_USER, EMAIL_PASS)
    server.sendmail(EMAIL_USER, receiver_email, msg.as_string())
    server.quit()
