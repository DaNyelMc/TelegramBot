import logging
import csv
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

# 🔹 Setări bot
BOT_TOKEN = "8465908450:AAHAEk3mLfsS0FfvxP4hJ7iOGLjSdJXzTz0"
ADMIN_ID = 1818612653  # ID-ul tău Telegram
GROUP_ID = None  # lasă None inițial, aflăm cu /getid

# Dicționar pentru prezență
prezenta = {}

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# 🔹 /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salut! Trimite /prezent pentru a marca prezența."
    )

# 🔹 /prezent (folosit de colegi în privat)
async def prezent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    prezenta[user.id] = user.full_name
    await update.message.reply_text("✅ Prezența ta a fost înregistrată!")

# 🔹 /lista (doar pentru șef)
async def lista(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Doar șeful de grupă poate accesa lista.")
        return

    if not prezenta:
        await update.message.reply_text("⚠️ Nicio persoană nu s-a marcat prezentă încă.")
        return

    lista_prezenta = "\n".join(prezenta.values())
    mesaj = f"📋 Lista celor prezenți:\n\n{lista_prezenta}"
    await update.message.reply_text(mesaj)

    # Salvare CSV
    with open("prezenta.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["ID Telegram", "Nume"])
        for uid, nume in prezenta.items():
            writer.writerow([uid, nume])
    logging.info("Lista salvată în prezenta.csv")

# 🔹 /reset (șef)
async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Doar șeful de grupă poate reseta lista.")
        return
    prezenta.clear()
    await update.message.reply_text("♻️ Lista prezenței a fost resetată.")

# 🔹 /getid (pentru a afla ID-ul grupului)
async def getid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id == ADMIN_ID:
        chat = update.effective_chat
        await update.message.reply_text(f"ID-ul grupului: {chat.id}")

# 🔹 Funcție reminder în grup
async def reminder(context: ContextTypes.DEFAULT_TYPE):
    global GROUP_ID
    if GROUP_ID:
        await context.bot.send_message(
            chat_id=GROUP_ID,
            text="⏰ Atenție! Vă rugăm să marcați prezența folosind comanda /prezent în privat la bot."
        )
    else:
        logging.warning("GROUP_ID nu este setat! Folosește /getid pentru a afla ID-ul grupului.")

# 🔹 Scheduler pentru reminder conform orarului
def schedule_reminders(app):
    scheduler = BackgroundScheduler()

    # Luni 08:05
    scheduler.add_job(lambda: app.create_task(reminder(app)), 
                      CronTrigger(day_of_week="mon", hour=8, minute=5))
    # Marți 11:35
    scheduler.add_job(lambda: app.create_task(reminder(app)), 
                      CronTrigger(day_of_week="tue", hour=11, minute=35))
    # Miercuri 11:35
    scheduler.add_job(lambda: app.create_task(reminder(app)), 
                      CronTrigger(day_of_week="wed", hour=11, minute=35))
    # Joi 15:30
    scheduler.add_job(lambda: app.create_task(reminder(app)), 
                      CronTrigger(day_of_week="thu", hour=15, minute=30))
    # Vineri cu săptămână pară/impară
    scheduler.add_job(lambda: app.create_task(reminder(app)),
                      CronTrigger(day_of_week="fri", hour=9, minute=45))  # pară
    scheduler.add_job(lambda: app.create_task(reminder(app)),
                      CronTrigger(day_of_week="fri", hour=8, minute=0))   # impară

    scheduler.start()

# 🔹 Funcția principală
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("prezent", prezent))
    app.add_handler(CommandHandler("lista", lista))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("getid", getid))

    schedule_reminders(app)

    print("🤖 Botul rulează...")
    app.run_polling()

if __name__ == "__main__":
    main()
