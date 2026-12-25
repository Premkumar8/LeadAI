import uuid
from datetime import date, datetime, timezone
from sqlalchemy import Column, String, Date, DateTime, ForeignKey, Integer, Float, Boolean, Text, Table
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=True)
    role = Column(String(50), default="member")  # admin, manager, member
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    assigned_leads = relationship("Lead", back_populates="assigned_user")


# Association table for Many-to-Many mapping between Company and Project
company_projects = Table(
    "company_projects",
    Base.metadata,
    Column("company_id", UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True),
    Column("project_id", UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
)

class Company(Base):
    __tablename__ = "companies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name = Column(String(255), nullable=False, index=True)
    website = Column(String(255), nullable=True)
    industry = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    employee_count = Column(Integer, default=0)
    linkedin_url = Column(String(255), nullable=True)
    lead_score = Column(Integer, default=0)
    ai_summary = Column(Text, nullable=True)
    text_embedding = Column(Text, nullable=True)  # Stored embedding vector
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    contacts = relationship("Contact", back_populates="company", cascade="all, delete-orphan")
    leads = relationship("Lead", back_populates="company", cascade="all, delete-orphan")
    ai_insights = relationship("AI_Insight", back_populates="company", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="company", cascade="all, delete-orphan")
    projects = relationship("Project", secondary=company_projects, back_populates="companies")


class Contact(Base):
    __tablename__ = "contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True) # Kept optional as requested previously
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    full_name = Column(String(255), nullable=False)
    job_title = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    linkedin_profile = Column(String(255), nullable=True)
    area = Column(String(255), nullable=True)
    address = Column(Text, nullable=True)
    lead_source = Column(String(255), nullable=True)
    status = Column(String(50), default="Waiting")
    remarks = Column(String(255), nullable=True)
    feedback = Column(Text, nullable=True)
    gold_grams = Column(Float, default=0.0, nullable=True)
    jewellery_item = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    last_contacted_at = Column(DateTime(timezone=True), nullable=True)

    @property
    def customer_tier(self):
        grams = self.gold_grams or 0.0
        if grams >= 12.0:
            return "High Customer"
        elif grams >= 2.0:
            return "Low Customer"
        else:
            return "Below 2g"

    # Relationships
    company = relationship("Company", back_populates="contacts")
    campaign = relationship("Campaign", back_populates="contacts")
    sales = relationship("Sale", back_populates="contact", cascade="all, delete-orphan", order_by="Sale.sale_date.desc()")
    event_dates = relationship("EventDate", back_populates="contact", cascade="all, delete-orphan", order_by="EventDate.event_date")


class EventDate(Base):
    __tablename__ = "event_dates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False, index=True)
    event_name = Column(String(255), nullable=True)
    event_date = Column(Date, nullable=False, index=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    contact = relationship("Contact", back_populates="event_dates")


class Sale(Base):
    __tablename__ = "sales"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    jewellery_item = Column(String(255), nullable=True)
    gold_grams = Column(Float, default=0.0, nullable=False)
    amount = Column(Float, nullable=True)
    sale_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    contact = relationship("Contact", back_populates="sales")


class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="New")  # New, Contacted, Discovery Call, Meeting Scheduled, Proposal Sent, Negotiation, Won, Lost
    priority = Column(String(20), default="Medium")  # Low, Medium, High
    estimated_value = Column(Float, default=0.0)
    source = Column(String(100), nullable=True)
    assigned_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    company = relationship("Company", back_populates="leads")
    campaign = relationship("Campaign", back_populates="leads")
    assigned_user = relationship("User", back_populates="assigned_leads")
    activities = relationship("Activity", back_populates="lead", cascade="all, delete-orphan")
    meetings = relationship("Meeting", back_populates="lead", cascade="all, delete-orphan")
    emails = relationship("Email", back_populates="lead", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="lead", cascade="all, delete-orphan")


class Activity(Base):
    __tablename__ = "activities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    activity_type = Column(String(100), nullable=False)  # Note, Call, StageChange, Outreach, TaskDone
    description = Column(Text, nullable=True)
    activity_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    lead = relationship("Lead", back_populates="activities")


class Meeting(Base):
    __tablename__ = "meetings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    meeting_date = Column(DateTime, nullable=False)
    notes = Column(Text, nullable=True)
    transcript = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)

    # Relationships
    lead = relationship("Lead", back_populates="meetings")


class Email(Base):
    __tablename__ = "emails"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    email_subject = Column(String(255), nullable=False)
    email_body = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    response_received = Column(Boolean, default=False)

    # Relationships
    lead = relationship("Lead", back_populates="emails")


class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id = Column(UUID(as_uuid=True), ForeignKey("leads.id", ondelete="CASCADE"), nullable=True)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=True)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("contacts.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(255), nullable=False)
    due_date = Column(DateTime, nullable=True)
    status = Column(String(50), default="Pending")  # Pending, Completed

    # Relationships
    lead = relationship("Lead", back_populates="tasks")
    campaign = relationship("Campaign", backref="tasks")
    contact = relationship("Contact", backref="tasks")


class AI_Insight(Base):
    __tablename__ = "ai_insights"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    ai_recommendation = Column(Text, nullable=True)
    ai_score = Column(Integer, default=0)
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    company = relationship("Company", back_populates="ai_insights")


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    type = Column(String(50), nullable=False)  # Credit (inflow), Debit (outflow)
    status = Column(String(50), default="Paid")  # Paid, Unpaid
    due_date = Column(DateTime, nullable=True)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    company = relationship("Company", back_populates="transactions")


class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    cost = Column(Float, default=0.0)
    status = Column(String(50), default="Planning")  # Planning, In Progress, Completed, On Hold
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    companies = relationship("Company", secondary=company_projects, back_populates="projects")


class Campaign(Base):
    __tablename__ = "campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    type = Column(String(100), nullable=True)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    source = Column(String(100), nullable=True)
    status = Column(String(50), default="Active")  # Active, Draft, Completed
    leads_generated = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    # Deleting a campaign unlinks its customers (campaign_id -> NULL); it does NOT delete them.
    contacts = relationship("Contact", back_populates="campaign")
    leads = relationship("Lead", back_populates="campaign")
