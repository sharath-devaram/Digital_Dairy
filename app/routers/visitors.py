import datetime as dt

from fastapi import APIRouter, Depends, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import client_ip
from app.models import VisitorLog
from app.schemas import VisitorCountOut
from app.security import hash_ip

router = APIRouter(prefix="/visitors", tags=["visitors"])


@router.post("/ping", status_code=204)
def ping(request: Request, post_id: int | None = None, db: Session = Depends(get_db)):
    """
    Call this once per page view from the frontend. Deduped by
    (day, ip_hash, post_id) so refreshing the same page repeatedly in one
    day doesn't inflate the count.
    """
    today = dt.date.today().isoformat()
    ip = hash_ip(client_ip(request))

    log = VisitorLog(day=today, ip_hash=ip, post_id=post_id)
    db.add(log)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # already counted this ip/day/post - not an error


@router.get("/count", response_model=VisitorCountOut)
def count(post_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(VisitorLog)
    if post_id is None:
        q = q.filter(VisitorLog.post_id.is_(None))
    else:
        q = q.filter(VisitorLog.post_id == post_id)
    return VisitorCountOut(total=q.count())
