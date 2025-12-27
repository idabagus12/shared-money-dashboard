import os
import requests
from dotenv import load_dotenv
from datetime import datetime
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CommandHandler,
    ContextTypes,
    filters
)

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL")

HELP_TEXT = """
FORMAT INPUT:
type,amount,category,account,description(optional)

CONTOH:
expense,15000,makan,ovo,nasi padang
income,5000000,gaji,bca

COMMAND:
 /saldo
 /hari_ini
 /bulan_ini
"""

# ---------- UTIL ----------
def format_rupiah(amount: float) -> str:
    return f"Rp{amount:,.0f}".replace(",", ".")

def get_transactions():
    r = requests.get(f"{BACKEND_URL}/transactions")
    return r.json()

# ---------- COMMAND ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT)

async def saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = get_transactions()

    total_income = 0
    total_expense = 0
    saldo_per_akun = {}

    for t in data:
        account = t["account"].lower()
        amount = t["amount"]

        if account not in saldo_per_akun:
            saldo_per_akun[account] = 0

        if t["type"] == "income":
            total_income += amount
            saldo_per_akun[account] += amount
        else:
            total_expense += amount
            saldo_per_akun[account] -= amount

    msg = (
        f"💰 *SALDO TOTAL*\n"
        f"Income : {format_rupiah(total_income)}\n"
        f"Expense: {format_rupiah(total_expense)}\n"
        f"Saldo  : {format_rupiah(total_income - total_expense)}\n\n"
        f"🏦 *SALDO PER AKUN*\n"
    )

    for acc, val in saldo_per_akun.items():
        msg += f"- {acc.upper()}: {format_rupiah(val)}\n"

    await update.message.reply_text(msg, parse_mode="Markdown")

async def hari_ini(update: Update, context: ContextTypes.DEFAULT_TYPE):
    today = datetime.utcnow().date()
    data = get_transactions()

    income = expense = 0
    for t in data:
        t_date = datetime.fromisoformat(t["timestamp_input"]).date()
        if t_date == today:
            if t["type"] == "income":
                income += t["amount"]
            else:
                expense += t["amount"]

    msg = (
        f"📅 *HARI INI*\n"
        f"Income : {format_rupiah(income)}\n"
        f"Expense: {format_rupiah(expense)}\n"
        f"Net     : {format_rupiah(income - expense)}"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def bulan_ini(update: Update, context: ContextTypes.DEFAULT_TYPE):
    now = datetime.utcnow()
    data = get_transactions()

    income = expense = 0
    for t in data:
        t_dt = datetime.fromisoformat(t["timestamp_input"])
        if t_dt.month == now.month and t_dt.year == now.year:
            if t["type"] == "income":
                income += t["amount"]
            else:
                expense += t["amount"]

    msg = (
        f"🗓 *BULAN INI*\n"
        f"Income : {format_rupiah(income)}\n"
        f"Expense: {format_rupiah(expense)}\n"
        f"Net     : {format_rupiah(income - expense)}"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

# ---------- INPUT TRANSACTION ----------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    parts = [p.strip() for p in text.split(",")]
    if len(parts) < 4:
        await update.message.reply_text("❌ Format salah\n" + HELP_TEXT)
        return

    try:
        payload = {
            "type": parts[0].lower(),
            "amount": float(parts[1]),
            "category": parts[2].lower(),
            "account": parts[3].lower(),
            "description": parts[4] if len(parts) > 4 else None
        }

        r = requests.post(f"{BACKEND_URL}/transactions", json=payload)

        if r.status_code == 200:
            await update.message.reply_text("✅ Transaksi tersimpan")
        else:
            await update.message.reply_text("❌ Backend error")

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

# ---------- MAIN ----------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("saldo", saldo))
    app.add_handler(CommandHandler("hari_ini", hari_ini))
    app.add_handler(CommandHandler("bulan_ini", bulan_ini))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.run_polling()

if __name__ == "__main__":
    main()
