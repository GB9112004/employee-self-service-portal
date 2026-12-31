import os
import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

load_dotenv()

from database import Base, SessionLocal, engine, get_db
from llm import answer_hr_question, draft_jira_ticket
from models import Employee
from rag import ingest_hr_pdf
from seed import seed_employees

# Create database tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Employee Self-Service Portal API")

# Allow React frontend to call this API locally and on Render
default_origins = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "https://employee-self-service-portal-yucm.onrender.com"
)
raw_origins = os.getenv("ALLOWED_ORIGINS", default_origins)
allowed_origins = [
    origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


class TicketDraftRequest(BaseModel):
    employee_code: str
    request_text: str
    issue_type: str = "Task"


class TicketCreateRequest(BaseModel):
    summary: str
    description: str
    issue_type: str = "Task"


@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        seed_employees(db)
    except Exception as e:
        print(f"Warning: Employee seeding skipped on startup: {e}")
    finally:
        db.close()

    try:
        ingest_hr_pdf(force_rebuild=False)
    except Exception as e:
        print(f"Warning: RAG ingestion skipped on startup: {e}")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/employees")
def list_employees(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    return [
        {
            "id": emp.id,
            "employee_code": emp.employee_code,
            "full_name": emp.full_name,
            "email": emp.email,
            "department": emp.department,
            "reporting_manager_name": emp.reporting_manager_name,
            "reporting_manager_email": emp.reporting_manager_email,
        }
        for emp in employees
    ]


@app.post("/ask")
def ask_policy_question(payload: AskRequest):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        return answer_hr_question(payload.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tickets/draft")
def create_ticket_draft(payload: TicketDraftRequest, db: Session = Depends(get_db)):
    emp = (
        db.query(Employee)
        .filter(Employee.employee_code == payload.employee_code)
        .first()
    )
    if not emp:
        raise HTTPException(
            status_code=404,
            detail=f"Employee '{payload.employee_code}' not found.",
        )

    employee_dict = {
        "full_name": emp.full_name,
        "employee_code": emp.employee_code,
        "department": emp.department,
        "email": emp.email,
        "reporting_manager_name": emp.reporting_manager_name,
        "reporting_manager_email": emp.reporting_manager_email,
    }

    try:
        return draft_jira_ticket(
            employee=employee_dict,
            request_text=payload.request_text,
            issue_type=payload.issue_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _to_adf(text: str) -> dict:
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": text}],
            }
        ],
    }


@app.post("/tickets/create")
def create_jira_ticket(payload: TicketCreateRequest):
    base_url = os.getenv("JIRA_BASE_URL", "").rstrip("/")
    email = os.getenv("JIRA_EMAIL", "")
    api_token = os.getenv("JIRA_API_TOKEN", "")
    project_key = os.getenv("JIRA_PROJECT_KEY", "").strip()

    if not all([base_url, email, api_token, project_key]):
        raise HTTPException(
            status_code=500,
            detail="Missing Jira env vars (JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY).",
        )

    jira_payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": payload.summary.strip(),
            "description": _to_adf(payload.description),
            "issuetype": {"name": payload.issue_type},
        }
    }

    try:
        response = httpx.post(
            f"{base_url}/rest/api/3/issue",
            json=jira_payload,
            auth=(email, api_token),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=15.0,
        )
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Jira request failed: {e}")

    if response.status_code not in (200, 201):
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Jira API error: {response.text}",
        )

    data = response.json()
    key = data.get("key")
    return {
        "key": key,
        "id": data.get("id"),
        "url": f"{base_url}/browse/{key}" if key else None,
    }
