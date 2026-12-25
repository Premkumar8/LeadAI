from datetime import date, datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field

# --- AUTH SCHEMAS ---
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    company_name: Optional[str] = None
    role: Optional[str] = "member"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    company_name: Optional[str] = None
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    user_id: Optional[str] = None


# --- CONTACT SCHEMAS ---
class ContactBase(BaseModel):
    full_name: str
    job_title: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin_profile: Optional[str] = None
    area: Optional[str] = None
    address: Optional[str] = None
    lead_source: Optional[str] = None
    campaign_id: Optional[UUID] = None
    status: Optional[str] = "Waiting"
    remarks: Optional[str] = None
    feedback: Optional[str] = None
    gold_grams: Optional[float] = 0.0
    jewellery_item: Optional[str] = None
    customer_tier: Optional[str] = None

class ContactCreate(ContactBase):
    company_id: Optional[UUID] = None

class ContactUpdate(BaseModel):
    is_active: Optional[bool] = None
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin_profile: Optional[str] = None
    area: Optional[str] = None
    address: Optional[str] = None
    lead_source: Optional[str] = None
    campaign_id: Optional[UUID] = None
    status: Optional[str] = None
    remarks: Optional[str] = None
    feedback: Optional[str] = None
    gold_grams: Optional[float] = None
    jewellery_item: Optional[str] = None
    customer_tier: Optional[str] = None
    
class ContactResponse(ContactBase):
    id: UUID
    company_id: Optional[UUID] = None
    # Stored emails were already cleaned on input; don't re-reject older or unusual ones when reading
    email: Optional[str] = None
    is_active: bool = True
    last_contacted_at: Optional[datetime] = None
    last_purchase_item: Optional[str] = None
    last_purchase_date: Optional[datetime] = None

    class Config:
        from_attributes = True


# Bulk import (Excel / CSV) — email is a plain string here so one bad cell
# doesn't reject the whole upload; it's validated per row in the endpoint.
class ContactImportRow(BaseModel):
    full_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    area: Optional[str] = None
    address: Optional[str] = None
    lead_source: Optional[str] = None
    remarks: Optional[str] = None

class ContactBulkImport(BaseModel):
    campaign_id: Optional[UUID] = None
    contacts: List[ContactImportRow]

class ContactImportSkipped(BaseModel):
    row: int
    full_name: str
    reason: str

class ContactBulkImportResult(BaseModel):
    created: List[ContactResponse]
    skipped: List[ContactImportSkipped]
    merged: int = 0


# --- SALE SCHEMAS ---
class SaleCreate(BaseModel):
    contact_id: UUID
    jewellery_item: Optional[str] = None
    gold_grams: float = Field(gt=0)
    amount: Optional[float] = None
    sale_date: Optional[datetime] = None
    notes: Optional[str] = None

class SaleResponse(BaseModel):
    id: UUID
    contact_id: UUID
    campaign_id: Optional[UUID] = None
    jewellery_item: Optional[str] = None
    gold_grams: float
    amount: Optional[float] = None
    sale_date: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class SaleWithContact(BaseModel):
    sale: SaleResponse
    contact: ContactResponse


# --- EVENT DATE SCHEMAS (customer functions / ceremonies) ---
class EventDateCreate(BaseModel):
    contact_id: UUID
    event_name: Optional[str] = None
    event_date: date
    notes: Optional[str] = None

class EventDateResponse(BaseModel):
    id: UUID
    contact_id: UUID
    event_name: Optional[str] = None
    event_date: date
    notes: Optional[str] = None
    model_config = {"from_attributes": True}

class EventDateWithContact(EventDateResponse):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    is_active: bool = True


# --- COMPANY SCHEMAS ---
class CompanyBase(BaseModel):
    company_name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    country: Optional[str] = None
    employee_count: Optional[int] = 0
    linkedin_url: Optional[str] = None

class CompanyCreate(CompanyBase):
    pass

class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    country: Optional[str] = None
    employee_count: Optional[int] = None
    linkedin_url: Optional[str] = None
    lead_score: Optional[int] = None
    ai_summary: Optional[str] = None


# --- PROJECT MINI SCHEMA ---
class ProjectResponseMini(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    cost: float
    status: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CompanyResponse(CompanyBase):
    id: UUID
    lead_score: int
    ai_summary: Optional[str] = None
    created_at: datetime
    contacts: List[ContactResponse] = []
    projects: List[ProjectResponseMini] = []

    class Config:
        from_attributes = True


# --- ACTIVITY SCHEMAS ---
class ActivityBase(BaseModel):
    activity_type: str
    description: Optional[str] = None

class ActivityCreate(ActivityBase):
    lead_id: UUID

class ActivityResponse(ActivityBase):
    id: UUID
    lead_id: UUID
    activity_date: datetime

    class Config:
        from_attributes = True


# --- MEETING SCHEMAS ---
class MeetingBase(BaseModel):
    meeting_date: datetime
    notes: Optional[str] = None

class MeetingCreate(MeetingBase):
    lead_id: UUID
    transcript: Optional[str] = None

class MeetingUpdate(BaseModel):
    meeting_date: Optional[datetime] = None
    notes: Optional[str] = None
    transcript: Optional[str] = None
    summary: Optional[str] = None

class MeetingResponse(MeetingBase):
    id: UUID
    lead_id: UUID
    transcript: Optional[str] = None
    summary: Optional[str] = None

    class Config:
        from_attributes = True


# --- EMAIL SCHEMAS ---
class EmailBase(BaseModel):
    email_subject: str
    email_body: str

class EmailCreate(EmailBase):
    lead_id: UUID

class EmailResponse(EmailBase):
    id: UUID
    lead_id: UUID
    sent_at: datetime
    response_received: bool

    class Config:
        from_attributes = True


# --- TASK SCHEMAS ---
class TaskBase(BaseModel):
    title: str
    due_date: Optional[datetime] = None

class TaskCreate(TaskBase):
    lead_id: Optional[UUID] = None
    campaign_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[str] = None
    lead_id: Optional[UUID] = None
    campaign_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None

class TaskResponse(TaskBase):
    id: UUID
    lead_id: Optional[UUID] = None
    campaign_id: Optional[UUID] = None
    contact_id: Optional[UUID] = None
    status: str

    class Config:
        from_attributes = True


class LeadBase(BaseModel):
    status: str = "New"
    priority: str = "Medium"
    estimated_value: float = 0.0
    source: Optional[str] = None
    campaign_id: Optional[UUID] = None
    assigned_user_id: Optional[UUID] = None

class LeadCreate(LeadBase):
    company_id: UUID

class LeadUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    estimated_value: Optional[float] = None
    source: Optional[str] = None
    campaign_id: Optional[UUID] = None
    assigned_user_id: Optional[UUID] = None

class LeadResponse(LeadBase):
    id: UUID
    company_id: UUID
    created_at: datetime
    company: CompanyResponse
    assigned_user: Optional[UserResponse] = None

    class Config:
        from_attributes = True


# --- AI INSIGHT SCHEMAS ---
class AIInsightResponse(BaseModel):
    id: UUID
    company_id: UUID
    ai_recommendation: Optional[str] = None
    ai_score: int
    generated_at: datetime

    class Config:
        from_attributes = True


# --- ASSISTANT SCHEMAS ---
class AssistantMessage(BaseModel):
    role: str  # user, assistant
    content: str

class AssistantChatRequest(BaseModel):
    messages: List[AssistantMessage]

class AssistantChatResponse(BaseModel):
    response: str


# --- TRANSACTION SCHEMAS ---
class TransactionBase(BaseModel):
    amount: float
    type: str  # Credit, Debit
    status: str = "Paid"  # Paid, Unpaid
    due_date: Optional[datetime] = None
    description: Optional[str] = None

class TransactionCreate(TransactionBase):
    company_id: UUID

class TransactionUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[datetime] = None
    description: Optional[str] = None
    company_id: Optional[UUID] = None

class TransactionResponse(TransactionBase):
    id: UUID
    company_id: UUID
    created_at: datetime
    company: CompanyBase

    class Config:
        from_attributes = True


# --- FULL PROJECT SCHEMAS ---
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    cost: float = 0.0
    status: str = "Planning"
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cost: Optional[float] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class ProjectResponse(ProjectBase):
    id: UUID
    created_at: datetime
    companies: List[CompanyResponse] = []

    class Config:
        from_attributes = True


# --- CAMPAIGN SCHEMAS ---
class CampaignBase(BaseModel):
    name: str
    type: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    source: Optional[str] = None
    status: str = "Active"

class CampaignCreate(CampaignBase):
    pass

class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    source: Optional[str] = None
    status: Optional[str] = None
    leads_generated: Optional[int] = None

class CampaignResponse(CampaignBase):
    id: UUID
    leads_generated: int
    created_at: datetime
    contacts: List[ContactResponse] = []

    class Config:
        from_attributes = True

