import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, and_, case, insert
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional

from app.core.database import get_db
from app.models.crm import Contact, Company, Campaign, Lead, Sale
from datetime import datetime, timezone
from app.schemas.crm import (
    ContactCreate, ContactResponse, ContactUpdate,
    ContactBulkImport, ContactBulkImportResult, ContactResponse,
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

    # customer_tier is derived from gold_grams on the model (read-only), so it is never stored.
    contact = Contact(**contact_in.model_dump(exclude={"customer_tier"}))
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
    rows = list(enumerate(payload.contacts, start=1))

    # Only look up the phones and names in THIS chunk, not the whole table
    chunk_keys = {_phone_key(r.phone) for _, r in rows if _phone_key(r.phone)}
    key_expr = func.right(func.regexp_replace(Contact.phone, "[^0-9]", "", "g"), 10)
    existing_by_key: dict[str, UUID] = {}
    if chunk_keys:
        for cid, key in db.query(Contact.id, key_expr).filter(key_expr.in_(chunk_keys)).all():
            if key and key not in existing_by_key:
                existing_by_key[key] = cid

    chunk_names = {(r.full_name or "").strip() for _, r in rows if (r.full_name or "").strip()}
    existing_name_email = set()
    if chunk_names:
        for n, e in db.query(Contact.full_name, Contact.email).filter(
            Contact.full_name.in_(chunk_names), Contact.email.isnot(None)
        ).all():
            if n and e:
                existing_name_email.add((n.strip().lower(), e.strip().lower()))

    created_rows: list[dict] = []
    lead_rows: list[dict] = []
    merge_updates: dict[UUID, dict] = {}
    skipped = []
    merged = 0
    seen_in_file: dict[str, int] = {}
    seen_name_email: dict[tuple, int] = {}

    for idx, row in rows:
        name = (row.full_name or "").strip()
        if not name:
            skipped.append({"row": idx, "full_name": "", "reason": "Missing name"})
            continue

        key = _phone_key(row.phone)
        email = (row.email or "").strip() or None
        if email and not EMAIL_RE.match(email):
            email = None

        if key and len(key) >= 10:
            if key in existing_by_key:
                # Same phone already in the system: fill only the blank fields of that customer
                updates = merge_updates.setdefault(existing_by_key[key], {})
                for field, value in (
                    ("email", email),
                    ("area", (row.area or "").strip() or None),
                    ("address", (row.address or "").strip() or None),
                    ("remarks", (row.remarks or "").strip()[:255] or None),
                ):
                    if value:
                        updates.setdefault(field, value)
                merged += 1
                continue
            if key in seen_in_file:
                skipped.append({"row": idx, "full_name": name, "reason": f"Duplicate of row {seen_in_file[key]} in file"})
                continue
            seen_in_file[key] = idx
        elif row.email and row.email.strip():
            name_email = (name.lower(), row.email.strip().lower())
            if name_email in existing_name_email:
                skipped.append({"row": idx, "full_name": name, "reason": "Name and email already exist"})
                continue
            if name_email in seen_name_email:
                skipped.append({"row": idx, "full_name": name, "reason": f"Duplicate of row {seen_name_email[name_email]} in file"})
                continue
            seen_name_email[name_email] = idx

        contact_id = uuid.uuid4()
        source = (row.lead_source or "").strip() or "Excel Import"
        created_rows.append({
            "id": contact_id,
            "full_name": name,
            "phone": (row.phone or "").strip() or None,
            "email": email,
            "area": (row.area or "").strip() or None,
            "address": (row.address or "").strip() or None,
            "lead_source": source,
            "remarks": (row.remarks or "").strip()[:255] or None,
            "campaign_id": payload.campaign_id,
            "company_id": company.id,
            "status": "Waiting",
            "gold_grams": 0.0,
            "job_title": "Retail Buyer",
            "is_active": True,
        })
        # Mirror the manual entry flow: every new customer also gets a lead for the dashboard
        lead_rows.append({
            "id": uuid.uuid4(),
            "company_id": company.id,
            "status": "New",
            "source": source,
            "campaign_id": payload.campaign_id,
        })

    # Apply merges to the customers that were matched (one query for all of them)
    if merge_updates:
        for target in db.query(Contact).filter(Contact.id.in_(list(merge_updates.keys()))).all():
            for field, value in merge_updates[target.id].items():
                if not getattr(target, field):
                    setattr(target, field, value)

    if created_rows:
        db.execute(insert(Contact.__table__), created_rows)
        db.execute(insert(Lead.__table__), lead_rows)
    db.commit()

    created = []
    if created_rows:
        created = db.query(Contact).filter(Contact.id.in_([r["id"] for r in created_rows])).all()
    return {"created": created, "skipped": skipped, "merged": merged}


def _apply_search_filters(query, db: Session, params: dict):
    """Server-side version of the contacts page filters (same rules as the smart search box)."""
    terms = params.get("terms") or []
    if params.get("tier") == "HIGH":
        query = query.filter(Contact.gold_grams >= 12.0)
    elif params.get("tier") == "LOW":
        query = query.filter(Contact.gold_grams >= 2.0, Contact.gold_grams < 12.0)
    if params.get("source"):
        query = query.filter(func.trim(Contact.lead_source) == params["source"])
    campaign = params.get("campaign")
    if campaign == "__NONE__":
        query = query.filter(Contact.campaign_id.is_(None))
    elif campaign:
        query = query.filter(Contact.campaign_id == campaign)
    if params.get("area"):
        query = query.filter(func.trim(Contact.area) == params["area"])
    if params.get("status"):
        query = query.filter(func.trim(Contact.status) == params["status"])
    if params.get("active") == "ACTIVE":
        query = query.filter(Contact.is_active.is_(True))
    elif params.get("active") == "INACTIVE":
        query = query.filter(Contact.is_active.is_(False))
    contact_f = params.get("contact")
    if contact_f == "HAS_PHONE":
        query = query.filter(Contact.phone.isnot(None), Contact.phone != "")
    elif contact_f == "NO_PHONE":
        query = query.filter(or_(Contact.phone.is_(None), Contact.phone == ""))
    elif contact_f == "HAS_EMAIL":
        query = query.filter(Contact.email.isnot(None), Contact.email != "")
    if params.get("min_grams") is not None:
        query = query.filter(Contact.gold_grams >= params["min_grams"])
    if params.get("max_grams") is not None:
        query = query.filter(Contact.gold_grams <= params["max_grams"])

    if params.get("fields") == "namephone":
        # Telecalling search: name or phone only
        for term in terms:
            pattern = f"%{term}%"
            clauses = [Contact.full_name.ilike(pattern), Contact.phone.ilike(pattern)]
            query = query.filter(or_(*clauses))
        return query

    for term in terms:
        pattern = f"%{term}%"
        clauses = [
            Contact.full_name.ilike(pattern), Contact.email.ilike(pattern), Contact.area.ilike(pattern),
            Contact.address.ilike(pattern), Contact.jewellery_item.ilike(pattern), Contact.lead_source.ilike(pattern),
            Contact.status.ilike(pattern), Contact.job_title.ilike(pattern), Campaign.name.ilike(pattern),
        ]
        digits = re.sub(r"[^0-9]", "", term)
        if len(digits) >= 3:
            clauses.append(Contact.phone.ilike(f"%{digits}%"))
        query = query.filter(or_(*clauses))
    return query


@router.get("/search")
def search_contacts(
    q: Optional[str] = None,
    tier: str = "ALL",
    source: Optional[str] = None,
    campaign: Optional[str] = None,
    area: Optional[str] = None,
    status: Optional[str] = None,
    active: str = "ANY",
    contact: str = "ANY",
    min_grams: Optional[float] = None,
    max_grams: Optional[float] = None,
    sort: str = "NAME_ASC",
    status_group: str = "ALL",
    fields: str = "all",
    find_id: Optional[UUID] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Paged customer list. The browser asks for one page at a time instead of loading every customer."""
    # Gram operators in the search box (">12", "2-8g") are applied as bounds, the rest are text terms
    terms, q_min, q_max = [], None, None
    for tok in (q or "").lower().split():
        m_cmp = re.match(r"^(>=|<=|>|<)(\d+(?:\.\d+)?)g?$", tok)
        m_range = re.match(r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)g$", tok)
        if m_cmp:
            n = float(m_cmp.group(2))
            if m_cmp.group(1).startswith(">"):
                q_min = n + 0.0001 if m_cmp.group(1) == ">" else n
            else:
                q_max = n - 0.0001 if m_cmp.group(1) == "<" else n
        elif m_range:
            q_min, q_max = float(m_range.group(1)), float(m_range.group(2))
        else:
            terms.append(tok)

    mins = [v for v in (min_grams, q_min) if v is not None]
    maxs = [v for v in (max_grams, q_max) if v is not None]
    params = {
        "terms": terms, "tier": tier, "source": source, "campaign": campaign, "area": area,
        "status": status, "active": active, "contact": contact,
        "min_grams": max(mins) if mins else None, "max_grams": min(maxs) if maxs else None,
        "fields": fields,
    }

    query = db.query(Contact)
    if terms:
        # Campaign name is searchable too, as on the old list
        query = query.outerjoin(Campaign, Campaign.id == Contact.campaign_id)
    query = _apply_search_filters(query, db, params)
    if status_group == "CONTACTED":
        query = query.filter(Contact.status.in_(["Contacted", "Completed"]))
    elif status_group == "NOT_CONTACTED":
        query = query.filter(or_(Contact.status == "Waiting", Contact.status.is_(None), Contact.status == ""))

    total = query.with_entities(func.count(Contact.id)).order_by(None).scalar() or 0

    # Position of one customer in this list (used to jump to its page after a status change)
    position = None
    if find_id is not None and sort in ("NAME_ASC", "NAME_DESC"):
        target = db.query(Contact).filter(Contact.id == find_id).first()
        if target and query.filter(Contact.id == find_id).first():
            tl = func.lower(target.full_name or "")
            before = query.filter(or_(
                func.lower(Contact.full_name) < tl,
                and_(func.lower(Contact.full_name) == tl, Contact.id < target.id),
            )).with_entities(func.count(Contact.id)).order_by(None).scalar() or 0
            position = (total - before - 1) if sort == "NAME_DESC" else before

    if sort == "NAME_DESC":
        order = [func.lower(Contact.full_name).desc()]
    elif sort == "GRAMS_DESC":
        order = [Contact.gold_grams.desc().nullslast(), func.lower(Contact.full_name)]
    elif sort == "GRAMS_ASC":
        order = [Contact.gold_grams.asc().nullsfirst(), func.lower(Contact.full_name)]
    else:
        order = [func.lower(Contact.full_name)]

    items = query.order_by(*order).offset((page - 1) * page_size).limit(page_size).all()
    items = _attach_last_purchase(db, items)
    return {
        "items": [ContactResponse.model_validate(c).model_dump(mode="json") for c in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "position": position,
    }


@router.get("/summary")
def contacts_summary(campaign: Optional[UUID] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Headline numbers and filter dropdown options, computed in the database."""
    high = func.sum(case((Contact.gold_grams >= 12.0, 1), else_=0))
    low = func.sum(case((and_(Contact.gold_grams >= 2.0, Contact.gold_grams < 12.0), 1), else_=0))
    high_g = func.sum(case((Contact.gold_grams >= 12.0, Contact.gold_grams), else_=0.0))
    low_g = func.sum(case((and_(Contact.gold_grams >= 2.0, Contact.gold_grams < 12.0), Contact.gold_grams), else_=0.0))
    row = db.query(
        func.count(Contact.id), high, low, high_g, low_g, func.sum(func.coalesce(Contact.gold_grams, 0.0)),
    ).one()

    def distinct(col):
        return [v.strip() for (v,) in db.query(func.distinct(func.trim(col))).filter(col.isnot(None), func.trim(col) != "").order_by(func.trim(col)).all()]

    out = {
        "total": row[0] or 0,
        "high_count": int(row[1] or 0),
        "high_grams": round(float(row[3] or 0), 1),
        "low_count": int(row[2] or 0),
        "low_grams": round(float(row[4] or 0), 1),
        "total_grams": round(float(row[5] or 0), 1),
        "sources": distinct(Contact.lead_source),
        "areas": distinct(Contact.area),
        "statuses": distinct(Contact.status),
    }
    if campaign:
        c_total, c_waiting, c_contacted, c_completed = db.query(
            func.count(Contact.id),
            func.sum(case((or_(Contact.status == "Waiting", Contact.status.is_(None), Contact.status == ""), 1), else_=0)),
            func.sum(case((Contact.status == "Contacted", 1), else_=0)),
            func.sum(case((Contact.status == "Completed", 1), else_=0)),
        ).filter(Contact.campaign_id == campaign).one()
        out["campaign"] = {
            "total": c_total or 0,
            "waiting": int(c_waiting or 0),
            "contacted": int(c_contacted or 0),
            "completed": int(c_completed or 0),
        }
    return out


@router.post("/check")
def check_existing(payload: dict, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """For the import preview: which phones and names already exist (one query per list)."""
    phones = [str(x) for x in (payload.get("phones") or [])][:5000]
    names = [str(x).strip().lower() for x in (payload.get("names") or []) if str(x).strip()][:5000]
    by_phone: dict = {}
    if phones:
        keys = {_phone_key(p) for p in phones} - {""}
        key_expr = func.right(func.regexp_replace(Contact.phone, "[^0-9]", "", "g"), 10)
        for c, key in db.query(Contact, key_expr).filter(key_expr.in_(keys)).all():
            if key and key not in by_phone:
                by_phone[key] = {"full_name": c.full_name, "status": c.status, "campaign_id": str(c.campaign_id) if c.campaign_id else None, "gold_grams": c.gold_grams or 0}
    by_name: dict = {}
    if names:
        for c in db.query(Contact).filter(func.lower(Contact.full_name).in_(set(names))).all():
            k = (c.full_name or "").strip().lower()
            if k not in by_name:
                by_name[k] = {"phone": c.phone, "campaign_id": str(c.campaign_id) if c.campaign_id else None}
    return {"phones": by_phone, "names": by_name}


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
