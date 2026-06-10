"""
Email notification service — sends HTML emails via Gmail SMTP.
Uses aiosmtplib for non-blocking delivery.
"""
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings


async def send_email(to: str, subject: str, body_html: str) -> None:
    """
    Send an HTML email to *to* via the configured Gmail SMTP.

    Silently logs on failure so a broken email config never crashes a request.
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = settings.EMAIL_USER
    msg["To"]      = to
    msg.attach(MIMEText(body_html, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.EMAIL_HOST,
            port=settings.EMAIL_PORT,
            username=settings.EMAIL_USER,
            password=settings.EMAIL_PASSWORD,
            start_tls=True,
        )
    except Exception as exc:  # noqa: BLE001
        # Don't let email failure break the main request
        print(f"[EMAIL] Failed to send to {to}: {exc}")


# ── Email templates ──────────────────────────────────────────────────────────

async def send_registration_confirmation(to: str, name: str, survey_number: str) -> None:
    await send_email(
        to, "LandChain — Registration Received",
        f"""
        <h2>Hi {name},</h2>
        <p>Your land registration request for survey number <strong>{survey_number}</strong>
        has been received and is now <strong>PENDING</strong> review by a government official.</p>
        <p>You will receive another email once the status changes.</p>
        <p>— LandChain Team</p>
        """
    )


async def send_approval_notice(to: str, name: str, survey_number: str, token_id: int) -> None:
    await send_email(
        to, "LandChain — Land Registration Approved ✅",
        f"""
        <h2>Congratulations {name}!</h2>
        <p>Your land registration for survey number <strong>{survey_number}</strong>
        has been <strong style="color:green">APPROVED</strong>.</p>
        <p>Your Land NFT token ID is: <strong>#{token_id}</strong></p>
        <p>You can now view your land certificate on LandChain.</p>
        <p>— LandChain Team</p>
        """
    )


async def send_rejection_notice(to: str, name: str, survey_number: str, reason: str) -> None:
    await send_email(
        to, "LandChain — Land Registration Rejected ❌",
        f"""
        <h2>Hi {name},</h2>
        <p>Unfortunately your land registration for survey number <strong>{survey_number}</strong>
        has been <strong style="color:red">REJECTED</strong>.</p>
        <p><strong>Reason:</strong> {reason}</p>
        <p>Please contact your local land registration office for more information.</p>
        <p>— LandChain Team</p>
        """
    )


async def send_transfer_update(to: str, name: str, token_id: int, status: str) -> None:
    await send_email(
        to, f"LandChain — Transfer Update: {status}",
        f"""
        <h2>Hi {name},</h2>
        <p>The land transfer for NFT token <strong>#{token_id}</strong>
        has been updated to status: <strong>{status}</strong>.</p>
        <p>Log in to LandChain to view full details.</p>
        <p>— LandChain Team</p>
        """
    )
