"""Internal job triggers, protected by X-Admin-Token. Work runs in the background."""

from fastapi import APIRouter, BackgroundTasks, Depends

from ..deps import require_admin
from ..jobs import scheduler

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.post("/ingest/news", status_code=202)
def ingest_news(background: BackgroundTasks):
    background.add_task(scheduler.job_news)
    return {"status": "started", "job": "news"}


@router.post("/ingest/prices", status_code=202)
def ingest_prices(background: BackgroundTasks):
    background.add_task(scheduler.job_prices)
    return {"status": "started", "job": "prices"}


@router.post("/rebuild/historical", status_code=202)
def rebuild_historical(background: BackgroundTasks):
    background.add_task(scheduler.job_historical)
    return {"status": "started", "job": "historical"}
