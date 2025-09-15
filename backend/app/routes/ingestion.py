# routers/ingestion.py
from fastapi import APIRouter, BackgroundTasks
from ..services import rag
from ..utils.retries import retry_async
import logging

router = APIRouter(prefix="/ingest", tags=["ingest"])
logger = logging.getLogger("kisansahayak.ingest")

@router.post("/trigger")
async def trigger_ingestion(background_tasks: BackgroundTasks):
    # Trigger ingestion worker in background
    background_tasks.add_task(rag.run_full_ingestion_cycle)
    return {"status":"ingestion_started"}
