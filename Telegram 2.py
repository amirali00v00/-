import requests
import telebot
from telebot import types
import time  # برای محاسبه زمان پاسخگویی
from apple import apple
apple()
# ====== تنظیمات مستقیم ======
TOKEN = "8451117838:AAGstkiYPZ-7o8Wg_nEfxZHMkinG7Tb68Qs"
OPENROUTER_API_KEY = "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"
MODEL = "qwen/qwen3-30b-a3b:free"
MAX_TOKENS = 1500
MAX_CHUNK = 3800
HISTORY_CHAR_LIMIT = 25000
REQUEST_TIMEOUT = 30
# =============================

bot = telebot.TeleBot(TOKEN)
chat_histories = {}

def trim_history(messages):
    total = sum(len(m["content"]) for m in messages)
    if total <= HISTORY_CHAR_LIMIT:
        return messages
    while messages and sum(len(m["content"]) for m in messages) > HISTORY_CHAR_LIMIT:
        if len(messages) >= 2:
            messages.pop(0)
            messages.pop(0)
        else:
            messages.pop(0)
    return messages

def call_openrouter(messages):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": MODEL, "messages": messages, "max_tokens": MAX_TOKENS}
    resp = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json()

# ======= دستورات =======
@bot.message_handler(commands=['start'])
def send_welcome(message):
    chat_id = message.chat.id
    markup = types.ReplyKeyboardMarkup(row_width=2)
    btn1 = types.KeyboardButton("سلام 👋")
    btn2 = types.KeyboardButton("پاک کردن تاریخچه /clear")
    btn3 = types.KeyboardButton("خروج 🚪")
    markup.add(btn1, btn2, btn3)
    bot.send_message(chat_id, "سلام! من ربات هوشمند OpenRouter هستم 🤖\nیک گزینه انتخاب کن یا پیام خودت را بنویس:", reply_markup=markup)
    if chat_id not in chat_histories:
        chat_histories[chat_id] = []

@bot.message_handler(commands=['clear'])
def clear_history(message):
    chat_id = message.chat.id
    chat_histories.pop(chat_id, None)
    bot.send_message(chat_id, "تاریخچه این چت پاک شد.")

# ======= پاسخ هوش مصنوعی =======
@bot.message_handler(func=lambda m: True)
def handle_message(message):
    chat_id = message.chat.id
    user_text = message.text or ""

    # دکمه خروج
    if user_text.lower() in ["خروج 🚪", "خروج"]:
        bot.send_message(chat_id, "خداحافظ 😢")
        return

    if chat_id not in chat_histories:
        chat_histories[chat_id] = []

    chat_histories[chat_id].append({"role":"user","content":user_text})
    chat_histories[chat_id] = trim_history(chat_histories[chat_id])

    # محاسبه زمان پاسخ
    start_time = time.time()
    try:
        api_resp = call_openrouter(chat_histories[chat_id])
        reply = api_resp["choices"][0]["message"]["content"]
    except Exception as e:
        bot.send_message(chat_id, f"خطا در تماس با سرور: {e}")
        return
    end_time = time.time()
    elapsed = end_time - start_time

    chat_histories[chat_id].append({"role":"assistant","content":reply})

    # اضافه کردن زمان پاسخ به پیام آخر
    reply += f"\n\n⏱ زمان پاسخ: {elapsed:.2f} ثانیه"

    # شکستن پیام طولانی
    for i in range(0, len(reply), MAX_CHUNK):
        chunk = reply[i:i+MAX_CHUNK]
        bot.send_message(chat_id, chunk)

# ======= اجرای ربات =======
bot.polling()