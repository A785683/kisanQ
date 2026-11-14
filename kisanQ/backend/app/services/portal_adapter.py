import abc
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("kisanq.portal_adapter")

class ProcurementPortalAdapter(abc.ABC):
    """
    Interface to connect KisanQ with external state procurement systems
    (e.g., MP e-Uparjan, Haryana Meri Fasal Mera Byora, UP e-Kharid).
    """
    @abc.abstractmethod
    async def verify_farmer_registration(self, aadhaar_or_phone: str, state_code: str) -> Dict[str, Any]:
        """Verifies farmer landholding and registration with state portal."""
        pass

    @abc.abstractmethod
    async def sync_procurement_entry(self, booking_data: Dict[str, Any]) -> Dict[str, Any]:
        """Pushes finalised procurement record to state procurement DB."""
        pass

class MockStateProcurementAdapter(ProcurementPortalAdapter):
    """
    Default mock implementation returning certified farmer data and syncing entries.
    """
    async def verify_farmer_registration(self, aadhaar_or_phone: str, state_code: str) -> Dict[str, Any]:
        logger.info("Mock verifying farmer registration for %s in %s", aadhaar_or_phone, state_code)
        return {
            "verified": True,
            "farmer_id": f"GOV-{state_code}-88219",
            "eligible_crops": ["Wheat", "Soybean", "Gram", "Mustard", "Paddy"],
            "max_quota_quintals": 150.0,
            "portal_name": f"{state_code} e-Uparjan Gateway"
        }

    async def sync_procurement_entry(self, booking_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Syncing procurement receipt %s to state portal", booking_data.get("token_number"))
        return {
            "sync_status": "SUCCESS",
            "state_ack_ref": f"ACK-STATE-2026-{booking_data.get('id', 101)}",
            "dbt_ready": True
        }

# Active portal adapter
portal_adapter: ProcurementPortalAdapter = MockStateProcurementAdapter()

def get_portal_adapter() -> ProcurementPortalAdapter:
    return portal_adapter
