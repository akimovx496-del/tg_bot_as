import json
import datetime
import requests
import threading
from flask import Flask, request
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram import ReplyKeyboardMarkup
from telegram.ext import MessageHandler, filters


TOKEN = "8354743143:AAHLyxS35wqgHvymL_QsbGTMFYT358dXkeg"
WEATHER_API_KEY = "41c0f8f69f39f758eb29b365500afdaf"


def load_notes():
    try:
        with open("notes.json", "r") as f:
            return json.load(f)
    except:
        return {}

def save_notes(data):
    with open("notes.json", "w") as f:
        json.dump(data, f, indent=4)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        ["Время",  "Курс"],
        ["Погода", "Заметки"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    await update.message.reply_text(
        "Hi, I'm your assistant",
        reply_markup=reply_markup
    )

async def time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    now = datetime.datetime.now()
    await update.message.reply_text(now.strftime("время: %H:%M:%S"))

async def usd(update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            r = requests.get("https://api.exchangerate-api.com/v4/latest/USD").json()
            rate = r["rates"]["RUB"]
            await update.message.reply_text(f"1$ = {rate} RUB")
        except:
            await update.message.reply_text("ошибка при получении курса")

async def weather(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("Укажи город: /weather Penza")
            return

        city = " ".join(context.args)

        try:
            url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
            data = requests.get(url).json()

            temp = data["main"]["temp"]
            desc = data["weather"][0]["description"]

            await update.message.reply_text(f"{city}: {temp}°C, {desc}")
        except:
            await update.message.reply_text("не смог найти погоду")

async def note(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("напиши что нибудь: /note что то")
            return

        text = " ".join(context.args)
        user_id = str(update.message.from_user.id)

        notes = load_notes()
        notes.setdefault(user_id, []).append(text)
        save_notes(notes)

        await update.message.reply_text("сохранил)")

async def notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.message.from_user.id)
        notes = load_notes()

        user_notes = notes.get(user_id, [])

        if not user_notes:
            await update.message.reply_text("записей нет")
            return

        text = "\n".join([f"{i+1}. {n}" for i, n in enumerate(user_notes)])
        await update.message.reply_text(text)

#text filter
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    user_text = update.message.text.strip().lower()
    print("DEBUG:", user_text)

    if "время" in user_text:
        await time(update, context)

    elif "курс" in user_text:
        await usd(update, context)

    elif "погода" in user_text:
        await update.message.reply_text("напиши: /weather город")

    elif "заметки" in user_text:
        await notes(update, context)


# запуск
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("time", time))
app.add_handler(CommandHandler("usd", usd))
app.add_handler(CommandHandler("weather", weather))
app.add_handler(CommandHandler("note", note))
app.add_handler(CommandHandler("notes", notes))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

print("Активен")
app.run_polling()

def run_bot():
    print("Запущен через long polling")
    app.run_polling()
    
# HTTP
flask_app = Flask(__name__)

@flask_app,route('/')
def health_check():
    return "Working", 200

def run_http():
    import os
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)
    
if __name__ == "__main__":
    # запуск в фоновом потоке
    bot_thread = threading.Thread(target=run_bot)
    bot_thread.daemon = True
    bot_thread.start()
    # HTTP -сервер (основной поток)
    run_http()
