import resend
from config import settings

resend.api_key = settings.resend_api_key

async def send_verification_letter(recipient_email: str, otp_code: str):
    html_content = f"""
    <div style="font-family: Arial, sans-serif; color: #333; line-height: 1.5;">
        <p>Verify your email address.</p>
        <p>Your verification code is: <strong style="font-size: 20px; letter-spacing: 2px;">{otp_code}</strong></p>
        <p>This code expires in 5 minutes.</p>
        <p style="color: #666; font-size: 13px;">If you didn't create an account, you can safely ignore this email.</p>
        <br>
        <p>Smart Courier Assistant Team</p>
    </div>
    """
    await resend.Emails.send_async({
        "from": settings.email_from,
        "to": [recipient_email],
        "subject": "Verify Your Email Address",
        "html": html_content,
    })