from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String, Text
from database import Base

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String(20), unique=True, index=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    department = Column(String(80), nullable=False)
    reporting_manager_name = Column(String(120), nullable=False)
    reporting_manager_email = Column(String(255), nullable=False)

class TicketDraft(Base):
    __tablename__ = "ticket_drafts"

    id = Column(Integer, primary_key=True, index=True)
    employee_email = Column(String(255), nullable=False)
    summary = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    issue_type = Column(String(50), default="Task", nullable=False)
    status = Column(String(30), default="pending_confirmation", nullable=False)
    jira_key = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)