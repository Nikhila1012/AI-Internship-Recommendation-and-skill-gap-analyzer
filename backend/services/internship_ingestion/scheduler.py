import os
import asyncio
from datetime import datetime
from services.internship_ingestion.sync_service import sync_all_sources

SYNC_INTERVAL_HOURS = float(os.getenv("INTERNSHIP_SYNC_INTERVAL_HOURS", "6"))

async def periodic_sync_worker():
    """
    Background non-blocking loop that periodically runs multi-source synchronization.
    """
    if os.getenv("DISABLE_PERIODIC_SYNC", "false").lower() in ("true", "1", "yes") or os.getenv("TESTING", "false").lower() in ("true", "1", "yes"):
        return
    # Small initial delay to let server boot up cleanly
    await asyncio.sleep(10)
    while True:
        try:
            print(f"[{datetime.utcnow().isoformat()}] Starting scheduled multi-source internship sync...")
            sync_all_sources()
            print(f"[{datetime.utcnow().isoformat()}] Scheduled multi-source internship sync completed.")
        except Exception as e:
            print(f"[{datetime.utcnow().isoformat()}] Scheduled sync error: {e}")
        
        # Sleep for configured interval
        await asyncio.sleep(SYNC_INTERVAL_HOURS * 3600)
