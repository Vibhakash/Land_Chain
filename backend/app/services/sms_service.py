"""
Twilio SMS notification service — sends text notifications via Twilio REST API.
Uses httpx for non-blocking HTTP requests.
"""
import httpx
from app.core.config import settings


async def send_sms(to: str, message: str) -> None:
    """
    Send an SMS to *to* via Twilio API.
    Silently logs on failure so a broken SMS config never crashes a request.
    """
    if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN or not settings.TWILIO_PHONE_NUMBER:
        print(f"[SMS] Config missing. Logged message to {to}: {message}")
        return

    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    auth = (settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    data = {
        "To": to,
        "From": settings.TWILIO_PHONE_NUMBER,
        "Body": message,
    }

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, auth=auth, data=data)
            if resp.status_code not in (200, 201):
                print(f"[SMS] Twilio returned status {resp.status_code}: {resp.text}")
            else:
                print(f"[SMS] Successfully sent message to {to}")
    except Exception as exc:  # noqa: BLE001
        # Don't let SMS failure break the main request
        print(f"[SMS] Failed to send to {to}: {exc}")


# ── SMS templates ────────────────────────────────────────────────────────────

async def send_registration_confirmation(to: str, name: str, survey_number: str) -> None:
    msg = f"Hi {name}, your land registration request for Survey {survey_number} is PENDING review."
    await send_sms(to, msg)


async def send_approval_notice(to: str, name: str, survey_number: str, token_id: int) -> None:
    msg = f"Congrats {name}! Your land Survey {survey_number} is APPROVED. Token ID is #{token_id}."
    await send_sms(to, msg)


async def send_rejection_notice(to: str, name: str, survey_number: str, reason: str) -> None:
    msg = f"Hi {name}, your land Survey {survey_number} was REJECTED. Reason: {reason}."
    await send_sms(to, msg)


async def send_transfer_update(to: str, name: str, token_id: int, status: str) -> None:
    msg = f"Hi {name}, your transfer for Land NFT #{token_id} is now: {status}."
    await send_sms(to, msg)


async def send_dispute_notice(to: str, name: str, token_id: int, status: str) -> None:
    msg = f"Hi {name}, the dispute on your Land NFT #{token_id} has been resolved: {status}."
    await send_sms(to, msg)
