import pytest
from backend.app.services.queue_eta_service import get_centre_ewma, update_centre_ewma, ALPHA

@pytest.mark.asyncio
async def test_ewma_calculation():
    """
    Validates the Exponentially Weighted Moving Average (EWMA) calculation:
    EWMA_new = alpha * latest_time + (1 - alpha) * EWMA_old
    """
    centre_id = 999
    # Initial default is 18.0 minutes
    initial_ewma = await get_centre_ewma(centre_id)
    assert initial_ewma == 18.0

    # New service duration sample = 10.0 minutes
    # new_ewma = (0.3 * 10.0) + (0.7 * 18.0) = 3.0 + 12.6 = 15.6
    updated_1 = await update_centre_ewma(centre_id, 10.0)
    assert round(updated_1, 2) == 15.60

    # Second sample = 30.0 minutes
    # new_ewma = (0.3 * 30.0) + (0.7 * 15.60) = 9.0 + 10.92 = 19.92
    updated_2 = await update_centre_ewma(centre_id, 30.0)
    assert round(updated_2, 2) == 19.92
