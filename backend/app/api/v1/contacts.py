import re
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

from app.core.database import get_db
from app.models.crm import Contact, Company, Campaign, Lead, Sale
from datetime import datetime, timezone
from app.schemas.crm import (
    ContactCreate, ContactResponse, ContactUpdate,
    ContactBulkImport, ContactBulkImportResult,
)
from app.api.v1.auth import get_current_user, require_admin

router = APIRouter()

def _attach_last_purchase(db: Session, contacts: List[Contact]) -> List[Contact]:
    """Attach the most recent purchase (item + date) to each contact in one query."""
    if not contacts:
        return contacts
    ids = [c.id for c in contacts]
    latest: dict = {}
    for item, contact_id, sale_date in (
        db.query(Sale.jewellery_item, Sale.contact_id, Sale.sale_date)
        .filter(Sale.contact_id.in_(ids))
        .order_by(Sale.sale_date.desc())
        .all()
    ):
        if contact_id not in latest:
            latest[contact_id] = (item, sale_date)
    for c in contacts:
        item, sale_date = latest.get(c.id, (None, None))
        c.last_purchase_item = item
        c.last_purchase_date = sale_date
    return contacts


@router.get("/", response_model=List[ContactResponse])
def get_contacts(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return _attach_last_purchase(db, db.query(Contact).all())


@router.get("/lookup", response_model=List[ContactResponse])
def lookup_contacts(q: str, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Quick search from the top bar: by phone digits or by name. Returns the best 8 matches."""
    term = (q or "").strip()
    if len(term) < 2:
        return []
    digits = re.sub(r"[^0-9]", "", term)
    query = db.query(Contact)
    if digits and len(digits) >= 4 and len(digits) >= len(term) - 3:
        query = query.filter(Contact.phone.ilike(f"%{digits}%"))
    else:
        query = query.filter(Contact.full_name.ilike(f"%{term}%"))
    contacts = query.order_by(Contact.full_name).limit(8).all()
    return _attach_last_purchase(db, contacts)

@router.post("/", response_model=ContactResponse)
def create_contact(contact_in: ContactCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    if not contact_in.company_id:
        default_company = db.query(Company).filter(Company.company_name == "Customer Base").first()
        if not default_company:
            default_company = Company(company_name="Customer Base")
            db.add(default_company)
            db.commit()
            db.refresh(default_company)
        contact_in.company_id = default_company.id

    contact = Contact(**contact_in.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _phone_key(phone: str | None) -> str:
    digits = re.sub(r"[^0-9]", "", phone or "")
    return digits[-10:] if len(digits) >= 10 else digits


def _get_default_company(db: Session) -> Company:
    company = db.query(Company).filter(Company.company_name == "Customer Base").first()
    if not company:
        company = Company(company_name="Customer Base")
        db.add(company)
        db.flush()
    return company


@router.post("/bulk", response_model=ContactBulkImportResult)
def bulk_import_contacts(payload: ContactBulkImport, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    if payload.campaign_id and not db.query(Campaign).filter(Campaign.id == payload.campaign_id).first():
        raise HTTPException(status_code=404, detail="Campaign not found")

    company = _get_default_company(db)
    # Phone is the match key: rows whose phone already exists are merged into that customer
    existing_by_phone: dict[str, Contact] = {}
    for c in db.query(Contact).filter(Contact.phone.isnot(None)).all():
        key = _phone_key(c.phone)
        if key and key not in existing_by_phone:
            existing_by_phone[key] = c
    existing_phones = set(existing_by_phone.keys())
    existing_name_email = {
        (n.strip().lower(), e.strip().lower())
        for (n, e) in db.query(Contact.full_name, Contact.email).filter(Contact.email.isnot(None)).all()
        if n and e
    }
    seen_name_email: dict[tuple, int] = {}

    created: List[Contact] = []
    skipped = []
    merged = 0
    seen_in_file: dict[str, int] = {}

    for idx, row in enumerate(payload.contacts, start=1):
        name = (row.full_name or "").strip()
        if not name:
            skipped.append({"row": idx, "full_name": "", "reason": "Missing name"})
            continue

        key = _phone_key(row.phone)
        name_email = None
        if row.email and row.email.strip():
            name_email = (name.lower(), row.email.strip().lower())
        if key and len(key) >= 10:
            if key in existing_phones:
                # Same phone already in the system: fill only the blank fields of that customer
                target = existing_by_phone[key]
                for field, value in (
                    ("email", (row.email or "").strip() or None),
                    ("area", (row.area or "").strip() or None),
                    ("address", (row.address or "").strip() or None),
                    ("remarks", (row.remarks or "").strip()[:255] or None),
                ):
                    if value and not getattr(target, field):
                        setattr(target, field, value)
                merged += 1
                continue
            if key in seen_in_file:
                skipped.append({"row": idx, "full_name": name, "reason": f"Duplicate of row {seen_in_file[key]} in file"})
                continue
            seen_in_file[key] = idx
        elif name_email:
            # No usable phone: fall back to name + email so repeated rows are still caught
            if name_email in existing_name_email:
                skipped.append({"row": idx, "full_name": name, "reason": "Name and email already exist"})
                continue
            if name_email in seen_name_email:
                skipped.append({"row": idx, "full_name": name, "reason": f"Duplicate of row {seen_name_email[name_email]} in file"})
                continue
            seen_name_email[name_email] = idx

        email = (row.email or "").strip() or None
        if email and not EMAIL_RE.match(email):
            email = None

        contact = Contact(
            full_name=name,
            phone=(row.phone or "").strip() or None,
            email=email,
            area=(row.area or "").strip() or None,
            address=(row.address or "").strip() or None,
            lead_source=(row.lead_source or "").strip() or "Excel Import",
            remarks=(row.remarks or "").strip()[:255] or None,
            campaign_id=payload.campaign_id,
            company_id=company.id,
            status="Waiting",
            gold_grams=0.0,
            job_title="Retail Buyer",
        )
        db.add(contact)
        # Mirror the manual entry flow: every new customer also gets a lead for the dashboard
        db.add(Lead(company_id=company.id, status="New", source=contact.lead_source, campaign_id=payload.campaign_id))
        created.append(contact)

    db.commit()
    for c in created:
        db.refresh(c)
    return {"created": created, "skipped": skipped, "merged": merged}


@router.get("/{id}", response_model=ContactResponse)
def get_contact(id: UUID, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    contact = db.query(Contact).filter(Contact.id == id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return _attach_last_purchase(db, [contact])[0]

@router.put("/{id}", response_model=ContactResponse)
def update_contact(id: UUID, contact_in: ContactUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    contact = db.query(Contact).filter(Contact.id == id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
        
    changes = contact_in.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(contact, k, v)

    # Any call outcome (status, remark or feedback) counts as the last time we contacted them
    if {"status", "remarks", "feedback"} & changes.keys():
        contact.last_contacted_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(contact)
    return contact

@router.delete("/{id}")
def delete_contact(id: UUID, db: Session = Depends(get_db), current_user = Depends(require_admin)):
    contact = db.query(Contact).filter(Contact.id == id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
        
    db.delete(contact)
    db.commit()
    return {"message": "Contact deleted successfully"}
