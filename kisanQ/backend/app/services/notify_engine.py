import abc
import json
import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.models import Message
from backend.app.database import get_redis

logger = logging.getLogger("kisanq.notify")

class CommsProvider(abc.ABC):
    @abc.abstractmethod
    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> Message:
        pass

    @abc.abstractmethod
    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> Message:
        pass

class MockProvider(CommsProvider):
    async def send_sms(self, db: AsyncSession, phone: str, content: str) -> Message:
        cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
        msg = Message(
            phone=cleaned_phone,
            channel="SMS",
            direction="OUTBOUND",
            content=content,
            status="SENT",
            timestamp=datetime.now(timezone.utc)
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)
        
        # Broadcast to simulator via Redis / Event channel
        try:
            r = await get_redis()
            if r:
                payload = json.dumps({
                    "id": msg.id,
                    "phone": msg.phone,
                    "channel": msg.channel,
                    "direction": msg.direction,
                    "content": msg.content,
                    "status": msg.status,
                    "timestamp": msg.timestamp.isoformat()
                })
                await r.publish("simulator_messages", payload)
        except Exception as e:
            logger.warning("Failed to publish message to redis: %s", e)
            
        logger.info("[MOCK SMS to %s]: %s", cleaned_phone, content)
        return msg

    async def send_ivr(self, db: AsyncSession, phone: str, text_to_speak: str) -> Message:
        cleaned_phone = "".join(filter(str.isdigit, phone))[-10:]
        msg = Message(
            phone=cleaned_phone,
            channel="IVR",
            direction="OUTBOUND",
            content=f"[IVR Call] {text_to_speak}",
            status="DELIVERED",
            timestamp=datetime.now(timezone.utc)
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)
        
        try:
            r = await get_redis()
            if r:
                payload = json.dumps({
                    "id": msg.id,
                    "phone": msg.phone,
                    "channel": msg.channel,
                    "direction": msg.direction,
                    "content": msg.content,
                    "status": msg.status,
                    "timestamp": msg.timestamp.isoformat()
                })
                await r.publish("simulator_messages", payload)
        except Exception as e:
            logger.warning("Failed to publish ivr to redis: %s", e)
            
        logger.info("[MOCK IVR to %s]: %s", cleaned_phone, text_to_speak)
        return msg

# Factory / active provider
comms_provider: CommsProvider = MockProvider()

def get_comms_provider() -> CommsProvider:
    return comms_provider
