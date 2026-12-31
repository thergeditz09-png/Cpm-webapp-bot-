# DΞMØN々꧂ — Altare (Python server)

Contact: [@D3MONAG](https://t.me/D3MONAG)

## Tera log fix (important)

### 1) Startup field GALAT hai
Panel log:
```text
pip install ... python bot.py
ERROR: No matching distribution found for python
```

Iska matlab **Startup / PY_PACKAGES** mein `python bot.py` likha hai.

**Sahi tareeka (Altare Python egg):**
- **Main file / App file:** `bot.py`   (sirf file name)
- **Startup command / Additional python packages:** khali chhod do YA sirf packages
- Run ke liye egg khud `python bot.py` chalata hai

Agar custom command chahiye to **Start command** sirf:
```bash
python bot.py
```
aur packages field khali.

### 2) Env variables missing
Log:
```text
WEBAPP_URL =
ADMIN_IDS = set()
```

**Settings → Variables** (ya `.env` file) mein:

```text
BOT_TOKEN=123456:AAF...
ADMIN_IDS=TERA_NUMERIC_TELEGRAM_ID
SECRET_KEY=koi_random_lamba_string
WEBAPP_URL=http://sg-sgp12.altare.global:25571
DB_PATH=/home/container/data/miniapp.db
```

`ADMIN_IDS` = tera Telegram ID number (BotFather nahi). `@userinfobot` se milta hai.

### 3) Port already in use
Pehle **Stop** karo, 10 sec wait, phir **Start**.  
Agar dobara aaye to panel se server force stop / restart.

### 4) Telegram Mini App + HTTP
Tera address:
```text
sg-sgp12.altare.global:25571
```
Yeh **HTTP** hai. Telegram Mini App ideally **HTTPS** maangti hai.

- Bot `/start` HTTP pe bhi chal sakta hai
- WebApp Telegram ke andar kabhi fail ho sakti hai bina HTTPS ke

**Behtar:** Altare **App Hosting** use karo → `https://name.go.altare.global`  
Phir:
```text
WEBAPP_URL=https://name.go.altare.global
```

---

## Deploy steps (short)

1. Files upload + extract is zip
2. Main file = `bot.py`
3. Variables set (BOT_TOKEN, ADMIN_IDS, SECRET_KEY, WEBAPP_URL)
4. Start
5. Console mein dekh:
   ```text
   Bot OK @username
   Flask listening on 0.0.0.0:25571
   WEBAPP_URL = http://...
   ADMIN_IDS = {123456789}
   ```
6. Browser: `http://sg-sgp12.altare.global:25571/api/plans` → JSON

## Admin
```text
/givesub USER_ID lifetime
```
