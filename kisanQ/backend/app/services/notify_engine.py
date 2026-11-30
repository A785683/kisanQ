import abc
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.database import get_redis
from backend.app.models.models import Message
from backend.app.utils.security import mask_phone

logger = logging.getLogger("kisanq.notify")


@dataclass
class NotificationResult:
    ok: bool
    message_id: int | None = None
    error: str | None = None


class CommsProvider(abc.ABC):
    @abc.abstractmethod
    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> NotificationResult:
        pass

    @abc.abstractmethod
    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> NotificationResult:
        pass


class MockProvider(CommsProvider):
    async def _persist_and_publish(self, db: AsyncSession, *, phone: str, channel: str, direction: str, content: str, status: str) -> Message:
        cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
        masked = mask_phone(cleaned_phone)
        msg = Message(
            phone=cleaned_phone,
            phone_masked=masked,
            channel=channel,
            direction=direction,
            content=content,
            status=status,
            timestamp=datetime.now(timezone.utc),
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)

        redis = await get_redis()
        if redis:
            payload = json.dumps(
                {
                    "id": msg.id,
                    "phone": msg.phone_masked or masked,
                    "channel": channel,
                    "direction": direction,
                    "content": msg.content,
                    "status": msg.status,
                    "timestamp": msg.timestamp.isoformat(),
                }
            )
            await redis.publish(f"sms:{cleaned_phone}", payload)
            await redis.publish("sms:all", payload)
        return msg

    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> NotificationResult:
        try:
            msg = await self._persist_and_publish(db, phone=phone, channel="SMS", direction="OUTBOUND", content=content, status="SENT")
            logger.info("Mock SMS to %s: %s", msg.phone_masked, content[:80])
            return NotificationResult(ok=True, message_id=msg.id)
        except Exception as e:
            logger.exception("Failed to send SMS")
            try:
                await db.rollback()
            except Exception:
                pass
            return NotificationResult(ok=False, error=str(e))

    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> NotificationResult:
        try:
            msg = await self._persist_and_publish(
                db, phone=phone, channel="IVR", direction="OUTBOUND", content=text_to_speak, status="DELIVERED"
            )
            logger.info("Mock IVR to %s: %s", msg.phone_masked, text_to_speak[:80])
            return NotificationResult(ok=True, message_id=msg.id)
        except Exception as e:
            logger.exception("Failed to send IVR")
            try:
                await db.rollback()
            except Exception:
                pass
            return NotificationResult(ok=False, error=str(e))


class WebhookSMSProvider(CommsProvider):
    """Configurable real SMS gateway provider via HTTP webhook."""

    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> NotificationResult:
        if not settings.SMS_WEBHOOK_URL or not settings.SMS_API_KEY:
            logger.error("WebhookSMSProvider selected but SMS_WEBHOOK_URL or SMS_API_KEY is not configured.")
            return NotificationResult(ok=False, error="SMS provider credentials are not configured.")
        try:
            import httpx

            cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    settings.SMS_WEBHOOK_URL,
                    headers={"Authorization": f"Bearer {settings.SMS_API_KEY}"},
                    json={
                        "to": f"+91{cleaned_phone}",
                        "sender_id": settings.SMS_SENDER_ID,
                        "message": content,
                    },
                )
            if resp.status_code >= 400:
                return NotificationResult(ok=False, error=f"SMS gateway error ({resp.status_code})")
            return NotificationResult(ok=True)
        except Exception as e:
            logger.exception("Webhook SMS delivery failed")
            return NotificationResult(ok=False, error=str(e))

    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> NotificationResult:
        return NotificationResult(ok=False, error="Webhook IVR is not configured.")


class TwilioSMSProvider(CommsProvider):
    """Configurable Twilio REST API SMS provider."""

    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> NotificationResult:
        sid = (settings.TWILIO_ACCOUNT_SID or "").strip()
        token = (settings.TWILIO_AUTH_TOKEN or "").strip()
        from_num = (settings.TWILIO_FROM_NUMBER or "").strip()
        if not (sid and token and from_num) or "xxxx" in sid.lower() or "xxxx" in token.lower() or "xxxx" in from_num.lower():
            logger.error("TwilioSMSProvider: Twilio credentials in .env are missing or placeholders.")
            return NotificationResult(
                ok=False,
                error="Twilio credentials in .env are placeholders (ACxxxx...). Please configure real TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER, or set COMMS_PROVIDER=mock in .env for development simulator mode.",
            )
        try:
            import httpx

            cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
            url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    url,
                    auth=(sid, token),
                    data={
                        "To": f"+91{cleaned_phone}",
                        "From": from_num,
                        "Body": content,
                    },
                )
            if resp.status_code >= 400:
                err_detail = ""
                try:
                    err_json = resp.json()
                    err_detail = f": {err_json.get('message', '')}"
                except Exception:
                    pass
                return NotificationResult(ok=False, error=f"Twilio error ({resp.status_code}){err_detail}")
            return NotificationResult(ok=True)
        except Exception as e:
            logger.exception("Twilio SMS delivery failed")
            return NotificationResult(ok=False, error=str(e))

    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> NotificationResult:
        return NotificationResult(ok=False, error="Twilio IVR is not configured.")


_provider_instance: Optional[CommsProvider] = None


def get_comms_provider() -> CommsProvider:
    global _provider_instance
    mode = (settings.COMMS_PROVIDER or "mock").lower()
    if mode == "webhook":
        if not isinstance(_provider_instance, WebhookSMSProvider):
            _provider_instance = WebhookSMSProvider()
        return _provider_instance
    if mode == "twilio":
        if not isinstance(_provider_instance, TwilioSMSProvider):
            _provider_instance = TwilioSMSProvider()
        return _provider_instance
    if _provider_instance is None or not isinstance(_provider_instance, MockProvider):
        _provider_instance = MockProvider()
    return _provider_instance