import json
from pathlib import Path
from sqlalchemy.orm import Session
from models import Employee

SEED_FILE = Path(__file__).resolve().parent / "data" / "employees_seed.json"

def seed_employees(db: Session) -> None:
    if not SEED_FILE.exists():
        return

    records = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    for row in records:
        exists = db.query(Employee).filter(Employee.employee_code == row["employee_code"]).first()
        if not exists:
            db.add(Employee(**row))
    db.commit()

    