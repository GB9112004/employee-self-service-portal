from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, SessionLocal, engine
import models  # noqa: F401
from seed import seed_employees

Base.metadata.create_all(bind=engine)

with SessionLocal() as db:
    seed_employees(db)

app = FastAPI(title="Employee Self-Service Portal API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "employee-self-service-portal"}
