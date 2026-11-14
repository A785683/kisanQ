import random
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.database import get_db
from backend.app.schemas.schemas import GrievanceCreate, GrievanceResponse
from backend.app.services.audit_service import log_audit
from backend.app.services.notify_engine import get_comms_provider

router = APIRouter(prefix="/grievance", tags=["Grievances"])

@router.post("", response_model=GrievanceResponse)
async def submit_grievance(payload: GrievanceCreate, db: AsyncSession = Depends(get_db)):
    rand_id = random.randint(10000, 99999)
    ticket_id = f"KQ-GRV-2026-{rand_id}"

    # Log to audit
    await log_audit(
        db=db,
        action="GRIEVANCE_FILED",
        entity_type="GRIEVANCE",
        entity_id=ticket_id,
        details={
            "farmer_name": payload.farmer_name,
            "category": payload.category,
            "centre_id": payload.centre_id,
            "description": payload.description
        },
        user_id="farmer"
    )

    # Confirmation SMS
    cleaned_phone = "".join(filter(str.isdigit, payload.phone))[-10:]
    comms = get_comms_provider()
    msg = (
        f"किसानQ शिकायत निवारण: आपकी शिकायत संख्या {ticket_id} दर्ज कर ली गई है। "
        f"नोडल अधिकारी द्वारा 48 घंटे के भीतर समाधान किया जाएगा।"
    )
    await comms.send_sms(db, cleaned_phone, msg)

    return GrievanceResponse(
        ticket_id=ticket_id,
        status="REGISTERED",
        message="आपकी शिकायत सफलतापूर्वक दर्ज हो गई है। पावती आपके मोबाइल पर भेज दी गई है।",
        created_at=datetime.now(timezone.utc)
    )
