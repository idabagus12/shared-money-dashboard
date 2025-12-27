from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine, SessionLocal
from models import Transaction
from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import List, Optional
from sqlalchemy import extract, func

# ======================================================
# APP INIT
# ======================================================
app = FastAPI()

# ======================================================
# CORS
# ======================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================================================
# DATABASE INIT
# ======================================================
Base.metadata.create_all(bind=engine)

# ======================================================
# UTILS
# ======================================================
def normalize_text(value: str) -> str:
    return value.strip().lower()

# ======================================================
# SCHEMAS
# ======================================================
class TransactionCreate(BaseModel):
    amount: float
    type: str              # income / expense
    category: str
    account: str
    description: str | None = None
    date: str | None = None

    @field_validator("type", "category", "account")
    @classmethod
    def normalize_fields(cls, v: str):
        return normalize_text(v)

class TransactionResponse(BaseModel):
    id: int
    amount: float
    type: str
    category: str
    account: str
    description: str | None
    timestamp_input: datetime

    class Config:
        orm_mode = True

# ======================================================
# ROUTES
# ======================================================
@app.get("/")
def root():
    return {"status": "backend hidup"}

# ---------------- CREATE ----------------
@app.post("/transactions", response_model=TransactionResponse)
def create_transaction(data: TransactionCreate):
    db = SessionLocal()

    timestamp = (
        datetime.fromisoformat(data.date)
        if data.date else datetime.utcnow()
    )

    trx = Transaction(
        amount=data.amount,
        type=data.type,
        category=data.category,
        account=data.account,
        description=data.description,
        timestamp_input=timestamp
    )

    db.add(trx)
    db.commit()
    db.refresh(trx)
    db.close()

    return trx

# ---------------- READ + FILTER ----------------
@app.get("/transactions", response_model=List[TransactionResponse])
def get_transactions(
    month: Optional[str] = Query(None, description="YYYY-MM"),
    account: Optional[str] = None,
    type: Optional[str] = None
):
    db = SessionLocal()
    query = db.query(Transaction)

    if month:
        year, month_num = month.split("-")
        query = query.filter(
            extract("year", Transaction.timestamp_input) == int(year),
            extract("month", Transaction.timestamp_input) == int(month_num)
        )

    if account:
        query = query.filter(Transaction.account == normalize_text(account))

    if type:
        query = query.filter(Transaction.type == normalize_text(type))

    data = query.order_by(Transaction.timestamp_input.desc()).all()
    db.close()
    return data

# ---------------- DELETE ----------------
@app.delete("/transactions/{transaction_id}")
def delete_transaction(transaction_id: int):
    db = SessionLocal()
    trx = db.query(Transaction).filter(Transaction.id == transaction_id).first()

    if not trx:
        db.close()
        raise HTTPException(status_code=404, detail="Transaction not found")

    db.delete(trx)
    db.commit()
    db.close()

    return {"message": "transaction deleted"}

# ======================================================
# REPORTS (UNTUK DASHBOARD & BOT)
# ======================================================

# ---------------- SALDO REAL-TIME ----------------
@app.get("/report/saldo")
def report_saldo():
    db = SessionLocal()

    rows = db.query(
        Transaction.account,
        Transaction.type,
        func.sum(Transaction.amount)
    ).group_by(Transaction.account, Transaction.type).all()

    saldo = {}

    for account, ttype, total in rows:
        if account not in saldo:
            saldo[account] = 0
        saldo[account] += total if ttype == "income" else -total

    db.close()
    return saldo

# ---------------- REPORT BULANAN ----------------
@app.get("/report/monthly")
def report_monthly(
    month: str = Query(..., description="YYYY-MM")
):
    year, month_num = month.split("-")
    db = SessionLocal()

    data = db.query(Transaction).filter(
        extract("year", Transaction.timestamp_input) == int(year),
        extract("month", Transaction.timestamp_input) == int(month_num)
    ).all()

    total_income = 0
    total_expense = 0
    category_expense = {}

    for trx in data:
        if trx.type == "income":
            total_income += trx.amount
        else:
            total_expense += trx.amount
            category_expense[trx.category] = (
                category_expense.get(trx.category, 0) + trx.amount
            )

    db.close()

    return {
        "month": month,
        "total_income": total_income,
        "total_expense": total_expense,
        "net_balance": total_income - total_expense,
        "expense_by_category": category_expense
    }
