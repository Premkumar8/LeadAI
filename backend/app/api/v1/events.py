from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from datetime import date

from app.core.database import get_db
from app.models.crm import Contact, EventDate
from app.schemas.crm import EventDateCreate, EventDateResponse, EventDateWithContact
from app.api.v1.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=List[EventDateResponse])
def list_events_for_contact(contact_id: UUID, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return (
        db.query(EventDate)
        .filter(EventDate.contact_id == contact_id)
        .order_by(EventDate.event_date)
        .all()
    )


@router.get("/by-month", response_model=List[EventDateWithContact])
def list_events_by_month(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    start = date(year, month, 1)
    end = date(year + (month // 12), (month % 12) + 1, 1)
    rows = (
        db.query(EventDate, Contact)
        .join(Contact, Contact.id == EventDate.contact_id)
        .filter(EventDate.event_date >= start, EventDate.event_date < end)
        .order_by(EventDate.event_date)
        .all()
    )
    out = []
    for ev, c in rows:
        out.append({
            "id": ev.id,
            "contact_id": ev.contact_id,
            "event_name": ev.event_name,
            "event_date": ev.event_date,
            "notes": ev.notes,
            "customer_name": c.full_name,
            "customer_phone": c.phone,
            "is_active": c.is_active,
        })
    return out


@router.post("/", response_model=EventDateResponse)
def create_event(event_in: EventDateCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    if not db.query(Contact.id).filter(Contact.id == event_in.contact_id).first():
        raise HTTPException(status_code=404, detail="Customer not found")
    event = EventDate(**event_in.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.delete("/{id}")
def delete_event(id: UUID, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    event = db.query(EventDate).filter(EventDate.id == id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(event)
    db.commit()
    return {"message": "Event deleted"}
