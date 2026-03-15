# 🏭 Farmatsevtika Ombori — Telegram Bot

> Farmatsevtika omborini boshqarish uchun **aiogram 3.x** asosida yozilgan Telegram bot.
> SQLite baza, FSM, Middleware, Admin tizimi — to'liq funksional.

---

## 📁 Loyiha tuzilishi

```
pharmacy_bot/
├── bot.py                       ← Kirish nuqtasi — python bot.py
├── config.py                    ← BOT_TOKEN, ADMIN_ID (.env dan)
├── database.py                  ← Barcha SQLite operatsiyalari (aiosqlite)
├── keyboards.py                 ← Reply + Inline klaviaturalar
├── states.py                    ← FSM holatlari (StatesGroup)
│
├── handlers/
│   ├── __init__.py              ← Bo'sh (circular import oldini olish)
│   ├── auth.py                  ← Adminlik so'rash / qabul / rad callbacklari
│   ├── common.py                ← /start, ❌ Bekor qilish, fallback
│   ├── material.py              ← Xomashyo qo'shish + ro'yxat
│   ├── recipe.py                ← Retsept qo'shish + ro'yxat
│   ├── production.py            ← Ishlab chiqarish
│   └── warehouse.py             ← Ombor qoldig'i + ogohlantirishlar
│
├── middlewares/
│   ├── __init__.py
│   └── admin_check.py           ← Har xabarda admin tekshiruvi
│
├── .env.example                 ← Namuna config
├── requirements.txt
└── README.md
```

---

## ⚡ Ishga tushirish (5 qadam)

### 1. Token olish
[@BotFather](https://t.me/BotFather) → `/newbot` → token oling.

### 2. O'z Telegram ID sini bilish
[@userinfobot](https://t.me/userinfobot) → `/start` → ID ni yozing.

### 3. Loyihani sozlash

```bash
cd pharmacy_bot

# Virtual muhit (tavsiya etiladi)
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows

# Kutubxonalar
pip install -r requirements.txt
```

### 4. `.env` fayl yaratish

```bash
cp .env.example .env
```

`.env` faylini oching va to'ldiring:

```env
BOT_TOKEN=1234567890:AAF...token_here
ADMIN_ID=123456789
```

> ⚠️ `ADMIN_ID` — **Siz** (birinchi super-admin). Bu ID `.env` da bo'lmasa bot ishlamaydi.

### 5. Ishga tushirish

```bash
python bot.py
```

Log da quyidagi ko'rinish bo'lsa — bot tayyor:
```
INFO  Ma'lumotlar bazasi ishga tushirilmoqda...
INFO  factory.db tayyor.
INFO  Super-admin tayyor: ID=123456789
INFO  Bot ishga tushdi. To'xtatish: Ctrl+C
```

---

## 🔐 Admin tizimi — qanday ishlaydi

```
Yangi user /start bosadi
        │
        ▼
   ┌─────────────────────────────────┐
   │  "🔑 Adminlik huquqini so'rash" │
   │         (inline tugma)          │
   └─────────────────────────────────┘
        │ User tugmani bosadi
        ▼
Barcha adminlarga xabar ketadi:
  👤 Ism  🆔 Chat ID  📛 Username
  ┌──────────────┬──────────────┐
  │ ✅ Qabul     │  ❌ Rad etish │
  └──────────────┴──────────────┘
        │                │
        ▼                ▼
  User adminga      Userga "rad
  qo'shiladi        etildingiz"
  +                 xabari ketadi
  "Siz admin
  bo'ldingiz,
  /start yuboring"
```

**Qoidalar:**
| Qoida | Tafsilot |
|-------|----------|
| Super-admin | `.env` dagi `ADMIN_ID` — bot ishga tushganda avtomatik qo'shiladi |
| Oddiy admin | Super-admin yoki boshqa adminlar tomonidan qo'shiladi |
| So'rovlar | Barcha adminlarga (super + oddiy) ketadi |
| Blok | Admin bo'lmagan user menyu tugmalarini ishlata olmaydi |

---

## 🤖 Bot funksiyalari

### Asosiy menyu tugmalari

| Tugma | Funksiya |
|-------|----------|
| ➕ Xomashyo qo'shish | FSM orqali yangi material qo'shish (4 qadam) |
| 📋 Xomashyolar ro'yxati | Barcha materiallar `<pre>` jadvalda |
| ➕ Retsept qo'shish | `DoriNomi; mat_id:gramm, ...` formatida |
| 📋 Retseptlar ro'yxati | Barcha dorilar va tarkibi |
| ⚙️ Ishlab chiqarish | Inline tanlash → dona soni → ombor yangilanadi |
| 📦 Ombor qoldig'i | Joriy qoldiqlar (⚠️ belgisi past bo'lsa) |
| ⚠️ Ogohlantirishlar | Minimal me'yordan past materiallar |

### Retsept kiritish formati

```
Analgin; 1:500, 2:200
```

| Qism | Ma'no |
|------|-------|
| `Analgin` | Dori nomi |
| `1:500` | Material ID=1 dan 500 **gramm** |
| `2:200` | Material ID=2 dan 200 **gramm** |

> 💡 Gramm sifatida kiritiladi, ombordan **kg** da ayiriladi (`÷ 1000`).

---

## 📊 Ma'lumotlar bazasi (factory.db)

```sql
┌──────────────────────────────────────────────┐
│  admins                                       │
│  chat_id PK │ full_name │ username │ is_super │
│  is_super=1 → super-admin (o'chira olmaydi)   │
└──────────────────────────────────────────────┘

┌───────────────────────────────────────────────┐
│  users                                         │
│  chat_id PK │ full_name │ username │ joined_at │
│  Har /start bosishda upsert qilinadi           │
└───────────────────────────────────────────────┘

┌───────────────────────────────────────────────┐
│  materials                                     │
│  id PK │ name │ unit │ current_stock │ min_stock│
└───────────────────────────────────────────────┘

┌───────────────────────────────────────────────┐
│  products                                      │
│  id PK │ name UNIQUE                           │
└───────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────┐
│  recipes                                                   │
│  id PK │ product_id FK │ material_id FK │ quantity_grams  │
└───────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  production_batches                                          │
│  id PK │ product_id FK │ quantity │ produced_at TIMESTAMP   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🏗️ Texnik arxitektura

### Middleware (AdminCheckMiddleware)

```
Har kelgan xabar/callback
        │
        ▼
   Message?
   ├── /start → O'TKAZISH (har kim)
   ├── admin?  → O'TKAZISH
   └── admin emas → TO'SISH (javob yo'q)
   
   CallbackQuery?
   ├── req_admin:* → O'TKAZISH (PUBLIC, har kim)
   ├── admin? → O'TKAZISH
   └── admin emas → "Ruxsat yo'q" alert
```

### Router tartibi (bot.py)

```python
dp.include_router(auth_router)       # 1: req/approve/reject callbacks
dp.include_router(material_router)   # 2: xomashyo
dp.include_router(recipe_router)     # 3: retsept
dp.include_router(production_router) # 4: ishlab chiqarish
dp.include_router(warehouse_router)  # 5: ombor
dp.include_router(common_router)     # 6: /start, cancel, fallback (OXIRIDA)
```

### FSM holatlari

```
AddMaterial:
  waiting_name → waiting_unit → waiting_current_stock → waiting_min_stock

AddRecipe:
  waiting_input  (bitta xabarda: "DoriNomi; id:gramm, ...")

ProduceDrug:
  waiting_product_selection → waiting_quantity
```

---

## 🐛 Tuzatilgan xatolar (v2.0)

| # | Xato | Tuzatish |
|---|------|----------|
| 1 | `handlers/__init__.py` circular import | Bo'sh fayl qoldirildi |
| 2 | Middleware `req_admin:` callbackni blokladi | `PUBLIC_CALLBACKS` tuple qo'shildi |
| 3 | `auth.py` da `CommandStart` handler + `common.py` da ham bor | Bitta handler `common.py` da qoldirildi |
| 4 | `bot.py` `from handlers import ...` (circular) | `from handlers.auth import router` ko'rinishiga o'tkazildi |
| 5 | `auth.py` da keraksiz `InlineKeyboardButton` import | Olib tashlandi |
| 6 | Admin bo'lsa `auth.py` `return` → `common.py` ga o'tmasligi | Arxitektura qayta yozildi |

---

## 🔧 Texnik talablar

- Python **3.9+** (3.10+ tavsiya — `str | None` uchun)
- aiogram **3.13+**
- aiosqlite **0.20+**
- python-dotenv **1.0+**

---

## 🛑 Botni to'xtatish

```
Ctrl + C
```
