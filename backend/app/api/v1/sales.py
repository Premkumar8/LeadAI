from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.crm import Contact, Sale, Campaign
from sqlalchemy import func
from app.schemas.crm import SaleCreate, SaleResponse, SaleWithContact
from app.api.v1.auth import get_current_user

router = APIRouter()


def _apply_tier_title(contact: Contact):
    contact.job_title = "VIP Buyer" if (contact.gold_grams or 0) >= 12.0 else "Retail Buyer"


@router.get("/", response_model=List[SaleResponse])
def get_sales(contact_id: Optional[UUID] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    query = db.query(Sale)
    if contact_id:
        query = query.filter(Sale.contact_id == contact_id)
    return query.order_by(Sale.sale_date.desc()).all()


@router.post("/", response_model=SaleWithContact)
def create_sale(sale_in: SaleCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    contact = db.query(Contact).filter(Contact.id == sale_in.contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Customer not found")

    data = sale_in.model_dump()
    if not data.get("sale_date"):
        data["sale_date"] = datetime.now(timezone.utc)
    sale = Sale(**data, campaign_id=contact.campaign_id)
    db.add(sale)

    # Roll the purchase into the customer's running totals
    contact.gold_grams = round((contact.gold_grams or 0.0) + sale_in.gold_grams, 3)
    if sale_in.jewellery_item:
        contact.jewellery_item = sale_in.jewellery_item
    contact.status = "Completed"
    _apply_tier_title(contact)

    db.commit()
    db.refresh(sale)
    db.refresh(contact)
    return {"sale": sale, "contact": contact}


@router.delete("/{id}", response_model=SaleWithContact)
def delete_sale(id: UUID, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    sale = db.query(Sale).filter(Sale.id == id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")

    contact = sale.contact
    contact.gold_grams = max(0.0, round((contact.gold_grams or 0.0) - (sale.gold_grams or 0.0), 3))
    _apply_tier_title(contact)

    sale_snapshot = SaleResponse.model_validate(sale)
    db.delete(sale)
    db.commit()

    # Show the most recent remaining purchase as the customer's item
    latest = db.query(Sale).filter(Sale.contact_id == contact.id).order_by(Sale.sale_date.desc()).first()
    if latest and latest.jewellery_item:
        contact.jewellery_item = latest.jewellery_item
    if latest is None and contact.status == "Completed":
        # No purchases left, so the customer is no longer Completed
        contact.status = "Contacted"
    db.commit()
    db.refresh(contact)
    return {"sale": sale_snapshot, "contact": contact}


# ---------- Purchase history report ----------

def _history_query(db: Session, params: dict):
    """Every purchase joined to its customer and campaign, newest first within each customer."""
    q = (
        db.query(Sale, Contact, Campaign)
        .join(Contact, Contact.id == Sale.contact_id)
        .outerjoin(Campaign, Campaign.id == Sale.campaign_id)
    )
    if params.get("campaign_id"):
        q = q.filter(Sale.campaign_id == params["campaign_id"])
    if params.get("date_from"):
        q = q.filter(Sale.sale_date >= params["date_from"])
    if params.get("date_to"):
        q = q.filter(Sale.sale_date < params["date_to"])
    if params.get("item"):
        q = q.filter(Sale.jewellery_item.ilike(f"%{params['item']}%"))
    for term in (params.get("terms") or []):
        like = f"%{term}%"
        q = q.filter(
            Contact.full_name.ilike(like) | Contact.phone.ilike(like)
            | Sale.jewellery_item.ilike(like) | Contact.area.ilike(like)
        )
    return q.order_by(Contact.full_name.asc(), Sale.sale_date.desc())


def _history_params(q, campaign_id, date_from, date_to, item) -> dict:
    terms = [t for t in (q or "").split() if t]
    return {"terms": terms, "campaign_id": campaign_id, "date_from": date_from, "date_to": date_to, "item": (item or "").strip()}


@router.get("/history")
def sales_history(
    q: Optional[str] = None,
    campaign_id: Optional[UUID] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    item: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    page = max(1, page)
    page_size = min(max(1, page_size), 200)
    query = _history_query(db, _history_params(q, campaign_id, date_from, date_to, item))
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            "sale_id": str(sale.id),
            "contact_id": str(contact.id),
            "customer_name": contact.full_name,
            "phone": contact.phone,
            "email": contact.email,
            "area": contact.area,
            "campaign": campaign.name if campaign else None,
            "jewellery_item": sale.jewellery_item,
            "gold_grams": sale.gold_grams or 0.0,
            "amount": sale.amount,
            "sale_date": sale.sale_date.isoformat() if sale.sale_date else None,
        }
        for sale, contact, campaign in rows
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/history/export")
def sales_history_export(
    q: Optional[str] = None,
    campaign_id: Optional[UUID] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    item: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    import csv
    import io
    from fastapi.responses import StreamingResponse

    query = _history_query(db, _history_params(q, campaign_id, date_from, date_to, item))
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Customer", "Phone", "Email", "Area", "Campaign", "Jewellery item", "Gold (g)", "Amount", "Sale date"])
    for sale, contact, campaign in query.yield_per(1000):
        writer.writerow([
            contact.full_name,
            contact.phone or "",
            contact.email or "",
            contact.area or "",
            campaign.name if campaign else "",
            sale.jewellery_item or "",
            f"{(sale.gold_grams or 0.0):.2f}",
            "" if sale.amount is None else f"{sale.amount:.2f}",
            sale.sale_date.strftime("%Y-%m-%d %H:%M") if sale.sale_date else "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="purchase-history.csv"'},
    )
