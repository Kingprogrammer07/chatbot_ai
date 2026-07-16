"""Operator guide — sent to the userbot's own Saved Messages on startup.

Acts as a living manual: what the bot can do, how to manage it, where to look
when something breaks. Idempotent via Redis: bumping `GUIDE_VERSION` triggers
a fresh send on the next start.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Final

from app.core.logging import logger
from app.core.redis_client import get_redis

if TYPE_CHECKING:
    from pyrogram import Client


GUIDE_VERSION: Final[str] = "v1"
GUIDE_SENT_KEY: Final[str] = f"bot:guide:sent:{GUIDE_VERSION}"
TG_MAX_LEN: Final[int] = 3800  # safety cushion under Telegram's 4096 cap


_GUIDE_SECTIONS: list[str] = [
    # ───────────── 1. WHAT THIS BOT DOES ─────────────
    """\
🤖 **Mandarin Cargo AI — Operator Qo'llanmasi**  (`{version}`)

Salom! Bu — sizning userbot orqali ishlaydigan o'z-o'zidan o'rganadigan mijozlar yordamchingiz.

**Asosiy ishlash mantig'i:**
1. Foydalanuvchi sizga DM yozadi.
2. Bot tilni aniqlaydi (uz / uz_cyr / ru / en) va niyatni klassifikatsiya qiladi (greeting / thanks / tracking / question).
3. Savolni embedding'ga aylantirib, bilim bazasidan (`knowledge_base`) o'xshashlik bo'yicha qidiradi (pgvector, cosine similarity).
4. Agar `SIMILARITY_THRESHOLD` dan yuqori mos kelish topilsa → avtomatik javob beradi.
5. Topilmasa → admin guruhga ({admin_group_id}) eskalatsiya qiladi va foydalanuvchiga **JIM** turadi.
6. Admin guruhda siz eskalatsiya xabariga **reply** qilib javob bersangiz → bot uni o'rganadi va keyingi shu xil savollarga avtomatik javob beradi.
""",
    # ───────────── 2. CAPABILITIES ─────────────
    """\
**🎯 Bot nima qila oladi:**

• **4 tilda javob** — uz (Lotin), uz_cyr (Kirill), ru, en. Har bir KB yozuv 4 tilda saqlanadi.
• **Kontekst rewrite** — `Gemini 2.5 Pro` orqali oldingi 6 ta xabarni hisobga olib, qisqa savollarni to'liqlashtiradi. Misol: avval *"yuk narxi qancha?"* deb so'ragan, keyin *"10 kg"* desa → bot avtomatik *"10 kg yuk yetkazib berish narxi qancha?"* deb tushunadi.
• **Niyat aniqlash** — salomlashish, rahmat, xayrlashish, kuzatish (tracking) niyatlarini ajratadi.
• **Tracking API** — `external_api_configs` jadvalidan trigger so'zlar bo'yicha tashqi API'lar (kuzatish, narx) chaqiradi.
• **Media qabul qilish** — rasm (OCR: tesseract uzb+rus+eng), PDF, DOCX, audio matnga aylantirib qidiradi.
• **Soft-delete** — KB hech qachon o'chirilmaydi, faqat `is_active=False` qilinadi.
• **Rate limit** — har user uchun daqiqada {max_per_min} ta xabar. Oshib ketsa jim turadi.
""",
    # ───────────── 3. ADMIN GROUP MANAGEMENT ─────────────
    """\
**👥 Admin guruh — KB'ni o'rgatish:**

Admin guruh ID: `{admin_group_id}`

**Bot bilmagan savol yuborganda:**
```
🆕 Yangi savol
👤 @username (id: 123)
🌐 Til: uz
⏰ 2026-05-06 10:30 UTC
❓ Savol matni
```

**Sizning ishingiz:**
1. Yuqoridagi xabarga **REPLY** qiling (Telegram'da ↩️ Reply tugmasi).
2. Reply ichiga to'g'ri javobni yozing.
3. Bot avtomatik:
   • Javobni embedding qiladi
   • `knowledge_base` ga `source='admin_taught'` bilan kiritadi
   • Pending'ni `answered` deb belgilaydi
   • Sizga ✅ tasdiq beradi (LEARN_ACK template)
4. Keyingi shu xil savol → bot avtomatik javob beradi.

**Eslatma:** Reply qilingan xabaringiz **to'liq javob** bo'lishi kerak. Foydalanuvchi shu matnni oladi (botning og'ziga "joylanmaydi" — to'g'ridan-to'g'ri shu matn ketadi).
""",
    # ───────────── 4. FASTAPI PANEL ─────────────
    """\
**🖥️ FastAPI Admin Panel:**

URL: http://localhost:8000/docs (Swagger UI)
Auth: JWT bearer. Login: `POST /api/v1/auth/login` → token oling, `Authorize` tugmasiga `Bearer <token>` qo'ying.

**Asosiy endpointlar:**

`GET  /api/v1/knowledge` — KB ro'yxati (filter: language, source, is_active)
`POST /api/v1/knowledge` — qo'lda yangi yozuv (4 tilda + javob bilan)
`PATCH /api/v1/knowledge/{{id}}` — yozuvni tahrirlash
`DELETE /api/v1/knowledge/{{id}}` — soft-delete
`POST /api/v1/knowledge/search` — semantic search (test uchun)

`GET  /api/v1/pending` — javobsiz savollar (status: waiting/answered/expired)
`POST /api/v1/pending/{{id}}/cancel` — bekor qilish

`GET  /api/v1/users` — Telegram foydalanuvchilar
`PATCH /api/v1/users/{{id}}` — bloklash / VIP belgilash

`GET  /api/v1/groups` — bog'langan guruhlar
`POST /api/v1/groups` — yangi guruh qo'shish

`GET  /api/v1/analytics/overview` — umumiy statistika
`GET  /api/v1/analytics/conversations` — suhbatlar grafik

`GET  /api/v1/external-apis` — tracking endpointlar
`POST /api/v1/external-apis` — yangi API qo'shish (auth_value Fernet bilan shifrlanadi)

`WS   /ws/live` — real-time event stream (yangi pending, learned)
""",
    # ───────────── 5. DAILY OPERATIONS ─────────────
    """\
**📋 Kundalik operatsiyalar:**

**KB qo'shish (qo'lda):**
```
POST /api/v1/knowledge
{{
  "question_uz": "Yetkazib berish narxi qancha?",
  "question_uz_cyr": "Етказиб бериш нархи қанча?",
  "question_ru": "Сколько стоит доставка?",
  "question_en": "What is the delivery price?",
  "answer_uz": "10 ming so'm",
  "answer_uz_cyr": "10 минг сўм",
  "answer_ru": "10 тысяч сум",
  "answer_en": "10 thousand sum"
}}
```
Bot avtomatik 4 ta savol uchun bitta embedding hisoblaydi.

**KB orqali manual seed:**
```bash
poetry run python -m scripts.seed_knowledge
```

**Migration:**
```bash
poetry run alembic upgrade head           # so'nggi versiya
poetry run alembic revision --autogenerate -m "add foo"
poetry run alembic downgrade -1           # bir bosqich orqaga
```

**Threshold sozlash:**
`.env` da `SIMILARITY_THRESHOLD` (hozir Gemini uchun 0.72 tavsiya). Past qilsangiz → ko'proq KB hit (yolg'on pozitiv xavfi). Yuqori → ko'proq escalation.
""",
    # ───────────── 6. TROUBLESHOOTING ─────────────
    """\
**🔧 Muammolarni hal qilish:**

**Bot javob bermayapti:**
1. `bot:status` Redis kalitini tekshiring — heartbeat har 1 daqiqada yangilanadi (Celery beat).
2. Loglar: `logs/app.log`, `logs/error.log`.
3. Userbot session: `sessions/mandarin_cargo.session` mavjudligini tekshiring.

**Embedding xato (HTTP 4xx/5xx):**
1. `EMBEDDING_PROVIDER` (.env) — `gemini` / `openai` / `kimi` / `local`
2. Tegishli API kalit to'g'rimi: `GEMINI_API_KEY` / `OPENAI_API_KEY` / `KIMI_API_KEY`
3. OpenAI 429 → billing yo'q. Gemini'ga o'ting.

**Threshold juda yuqori (har savol escalation'ga ketyapti):**
`.env` → `SIMILARITY_THRESHOLD=0.72` (Gemini) yoki `0.82` (OpenAI). Restart API + bot.

**Context rewrite ishlamayapti:**
`.env` → `CONTEXT_REWRITE_ENABLED=true`, `GEMINI_API_KEY` to'g'rimi. Loglar: `context rewrite: ... -> ...` chiqishi kerak.

**Pending xabar yo'qoldi:**
TTL 7 kun (`PENDING_QUESTION_TTL=604800`). Celery `cleanup_expired_pending` task soatida bir marta tozalaydi.

**Restart:**
```powershell
# Bot
poetry run python -m app.bot_main

# API
poetry run uvicorn app.api.main:app --host 0.0.0.0 --port 8000

# Celery
poetry run celery -A app.core.celery_app worker -l info
poetry run celery -A app.core.celery_app beat -l info

# Hammasi Docker bilan
docker compose up -d
```
""",
    # ───────────── 7. COMMANDS + SHORTCUTS ─────────────
    """\
**⚡ Foydali komandalar:**

**Saved Messages'da (siz o'zingizga yozadigan chat):**
• `/guide` — bu qo'llanmani qaytadan yuborish
• `/status` — bot holati (uptime, KB count, pending count)

**Admin guruhda:**
• Eskalatsiya xabariga **reply** → KB'ga qo'shadi
• `/cancel` reply → pending'ni bekor qiladi (javob yozmasdan)

**Redis kalitlar (debug):**
```
session:{{user_id}}                — user holati (lang, intro, history)
session:{{user_id}}:history        — oxirgi 6 turn (yangi!)
pending:msg:{{group_msg_id}}       — pending UUID, TTL 7d
ratelimit:{{user_id}}              — daqiqalik counter
embed:{{text_hash}}                — embedding cache, TTL 1h
bot:status                         — heartbeat
bot:guide:sent:{version}           — bu qo'llanmani yuborilgani
```

**`.env` muhim sozlamalar:**
• `EMBEDDING_PROVIDER` — qaysi provider
• `GEMINI_CHAT_MODEL=gemini-2.5-pro` — context rewrite uchun
• `SIMILARITY_THRESHOLD` — KB match cutoff
• `MAX_MESSAGES_PER_MINUTE` — user uchun rate limit
• `CONTEXT_HISTORY_TURNS=6` — qancha oldingi turn yodda

────────────────
✅ **Bot tayyor.** Savol yoki muammo bo'lsa: shu Saved Messages'da `/guide` yozing yoki `logs/error.log` ni qarab chiqing.
""",
]


def _format_section(text: str, **subs: object) -> str:
    return text.format(**subs)


class AdminGuideService:
    def __init__(self, client: "Client", admin_group_id: int, max_per_min: int) -> None:
        self.client = client
        self.admin_group_id = admin_group_id
        self.max_per_min = max_per_min

    def _build_messages(self) -> list[str]:
        subs = {
            "version": GUIDE_VERSION,
            "admin_group_id": self.admin_group_id,
            "max_per_min": self.max_per_min,
        }
        out: list[str] = []
        for raw in _GUIDE_SECTIONS:
            text = _format_section(raw, **subs)
            # If a section overruns Telegram's cap, split on paragraph boundary.
            while len(text) > TG_MAX_LEN:
                cut = text.rfind("\n\n", 0, TG_MAX_LEN)
                if cut <= 0:
                    cut = TG_MAX_LEN
                out.append(text[:cut].rstrip())
                text = text[cut:].lstrip()
            if text.strip():
                out.append(text)
        return out

    async def _send_messages(self, messages: list[str]) -> None:
        from pyrogram import enums

        for i, text in enumerate(messages, 1):
            try:
                await self.client.send_message(
                    chat_id="me",
                    text=text,
                    parse_mode=enums.ParseMode.MARKDOWN,
                    disable_web_page_preview=True,
                )
            except Exception as e:
                logger.warning(
                    f"admin guide send {i}/{len(messages)} markdown failed: {e}; "
                    "retrying as plain text"
                )
                try:
                    await self.client.send_message(
                        chat_id="me",
                        text=text,
                        parse_mode=enums.ParseMode.DISABLED,
                        disable_web_page_preview=True,
                    )
                except Exception as ee:
                    logger.error(f"admin guide send {i} failed: {ee}")

    async def send_if_new(self) -> bool:
        """Send the guide once per GUIDE_VERSION. Returns True if sent."""
        redis = get_redis()
        try:
            already = await redis.get(GUIDE_SENT_KEY)
        except Exception as e:
            logger.warning(f"admin guide redis check failed: {e}")
            already = None

        if already:
            logger.info(f"Admin guide {GUIDE_VERSION} already delivered; skipping")
            return False

        messages = self._build_messages()
        await self._send_messages(messages)

        try:
            await redis.set(GUIDE_SENT_KEY, "1")
        except Exception as e:
            logger.warning(f"admin guide redis mark failed: {e}")
        logger.info(f"Admin guide {GUIDE_VERSION} sent ({len(messages)} parts)")
        return True

    async def force_resend(self) -> None:
        """Resend the guide regardless of version flag (for /guide command)."""
        messages = self._build_messages()
        await self._send_messages(messages)
        logger.info(f"Admin guide {GUIDE_VERSION} force-resent ({len(messages)} parts)")
