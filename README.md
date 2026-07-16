# 🏥 Zavi — Laboratoriya Telegram Bot

**Salomatlik Plus Laboratoriyasi** uchun AI-quvvatli Telegram bot. Mijozlarga tahlillar, rentgen, UZI xizmatlari haqida ma'lumot beradi.

## 🚀 Texnologiyalar

- **Python 3.12** + **aiogram 3.x** (Telegram Bot Framework)
- **Groq API** — LLaMA 3.1 AI model
- **SQLite3** — foydalanuvchilar va suhbat tarixi
- **Render** — deployment

## ⚙️ O'rnatish

```bash
# Virtual environment
python -m venv venv
source venv/bin/activate

# Paketlarni o'rnatish
pip install -r requirements.txt

# .env faylni sozlash
cp .env.example .env
# .env faylga BOT_TOKEN va GROQ_API_KEY yozing

# Ishga tushirish
python main.py
```

## 🌐 Render Deployment

1. GitHub ga push qiling
2. [render.com](https://render.com) da **New Web Service** yarating
3. GitHub reponi ulang
4. Environment variables qo'shing: `BOT_TOKEN`, `GROQ_API_KEY`
5. Deploy qiling

## ⏰ Cron Job (Keep Alive)

Render free tier 15 daqiqa harakatsizlikdan keyin uxlaydi. Buning oldini olish uchun:

1. [cron-job.org](https://cron-job.org) ga kiring
2. Yangi cron job yarating
3. URL: `https://your-app.onrender.com/`
4. Interval: Har 14 daqiqada
5. Saqlang va faollashtiring

## 📁 Loyiha Tuzilishi

```
├── main.py           # Bot asosiy fayli (handlers)
├── agent.py          # AI chat engine (Groq)
├── database.py       # SQLite database
├── config.py         # Environment konfiguratsiya
├── keep_alive.py     # HTTP health check server
├── requirements.txt  # Python paketlar
├── render.yaml       # Render deployment config
├── data/
│   └── services.json # Xizmatlar va narxlar
└── .env              # Maxfiy kalitlar (git'ga tushmaydi)
```

## 🤖 Bot Buyruqlari

- `/start` — Botni boshlash
- `/menu` — Asosiy menyu
- `/help` — Yordam
