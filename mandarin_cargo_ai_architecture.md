# MANDARIN CARGO AI — TO'LIQ LOYIHA ARXITEKTURASI
### MVVM + SOLID + Clean Architecture | Professional Hujjat v1.0

---

## MUNDARIJA

1. [Tizimning Maqsadi va Umumiy Ko'rinishi](#1-tizimning-maqsadi)
2. [Texnologiyalar Steki](#2-texnologiyalar-steki)
3. [Arxitektura Tamoyillari (Scalability Structure and Architecture + SOLID)](#3-arxitektura-tamoyillari)
4. [To'liq Loyiha Strukturasi](#4-to-liq-loyiha-strukturasi)
5. [Ma'lumotlar Bazasi Sxemasi](#5-malumotlar-bazasi-sxemasi)
6. [Har Bir Faylning Vazifasi (Ikir-Chikir)](#6-har-bir-faylning-vazifasi)
7. [Ko'p Tillilik Tizimi (UZ/RU/EN)](#7-ko-p-tillilik-tizimi)
8. [O'rganish Mexanizmi (Learning Flow)](#8-organish-mexanizmi)
9. [Media Qayta Ishlash (Rasm, PDF, DOCX)](#9-media-qayta-ishlash)
10. [Tashqi API Integratsiya](#10-tashqi-api-integratsiya)
11. [FastAPI Endpointlar Ro'yxati](#11-fastapi-endpointlar)
12. [Redis Ishlatish Strategiyasi](#12-redis-ishlatish-strategiyasi)
13. [Muhit O'zgaruvchilari (.env)](#13-muhit-ozgaruvchilari)
14. [Bosqichma-Bosqich Amalga Oshirish Plani](#14-amalga-oshirish-plani)
15. [Xavfsizlik va Best Practices](#15-xavfsizlik-va-best-practices)

---

## 1. TIZIMNING MAQSADI

### 1.1 Nima Quriladi?

Bu tizim Telegram userbot asosida ishlaydigan, o'z-o'zini o'rgatuvchi AI yordamchi hisoblanadi. Tizim Mandarin Cargo kompaniyasining mijozlarga xizmat ko'rsatish jarayonini avtomatlashtiradi. Eng muhim xususiyati shundaki, tizim statik emas — har bir yangi savol orqali o'zini rivojlantiradi.

### 1.2 Asosiy Funksiyalar

Tizim quyidagi vazifalarni bajaradi:

- Foydalanuvchi Telegram da DM yuborsa, tizim o'z bilim bazasidan javob qidiradi
- Bilmagan savolni admin guruhga yuboradi va admin javob berguncha jim turadi
- Admin reply qilgach, o'sha savol-javob juftini bazaga saqlaydi va boshqa hech qachon guruhga yubormasdan o'zi javob beradi
- Foydalanuvchi yozgan til (o'zbek, rus, ingliz) da javob qaytaradi
- Rasm, PDF, DOCX fayllarni o'qiydi va ichidagi ma'lumotdan foydalanadi
- Tashqi API (tracking, narxlar va boshqalar) ga so'rov yuboradi
- FastAPI orqali web va Flutter ilovalariga ham xizmat qiladi

### 1.3 Tizim Diagrammasi (Umumiy)

```
[Telegram Foydalanuvchi]
        |
        | DM yozadi
        ▼
[Pyrogram Userbot Handler]
        |
        | 1. Tilni aniql
        | 2. Intent aniql (salom? savol? fayl?)
        | 3. Semantic qidiruv
        ▼
[Brain Service]
        |
    ┌───┴──────────────────┐
    |                      |
[Topildi]           [Topilmadi]
    |                      |
[Javob ber]     [Admin guruhga yuborv]
                           |
                    [Admin reply qiladi]
                           |
                    [O'rganadi + Saqlaydi]
```

---

## 2. TEXNOLOGIYALAR STEKI

### 2.1 Backend Yadro

| Texnologiya | Versiya | Maqsad |
|---|---|---|
| Python | 3.11+ | Asosiy til |
| FastAPI | 0.110+ | REST API va WebSocket |
| Pyrogram | 2.0+ | Telegram userbot ulanish |
| SQLAlchemy | 2.0+ | ORM (async rejim) |
| Alembic | 1.13+ | DB migratsiyalar |
| Pydantic | 2.0+ | Ma'lumot validatsiya va schema |
| Celery | 5.3+ | Fon vazifalari (background tasks) |

### 2.2 Ma'lumotlar Bazasi

| Texnologiya | Maqsad |
|---|---|
| PostgreSQL 16+ | Asosiy baza — Q&A, foydalanuvchilar, konfiguratsiya |
| pgvector | PostgreSQL extension — semantic search uchun vektor saqlash |
| Redis 7+ | Session, kesh, pending questions, rate limiting |

### 2.3 AI va Media Qayta Ishlash

| Kutubxona | Maqsad |
|---|---|
| openai yoki sentence-transformers | Matn embedding (vektor hisoblash) |
| langdetect + lingua | Til aniqlash |
| pytesseract + Pillow | Rasm OCR |
| pymupdf (fitz) | PDF o'qish |
| python-docx | DOCX o'qish |
| python-magic | Fayl turi aniqlash |

### 2.4 Infratuzilma

| Texnologiya | Maqsad |
|---|---|
| Docker + Docker Compose | Containerlashtirish |
| Nginx | Reverse proxy |
| Uvicorn | ASGI server |
| Loguru | Professional logging |

---

## 3. ARXITEKTURA TAMOYILLARI

### 3.1 MVVM Qatlamlarining Loyihaga Moslashuvi

Klassik MVVM (Model-View-ViewModel) web/mobile uchun yaratilgan bo'lsa-da, biz buni backend mikroservis arxitekturasiga quyidagicha moslashtiramiz:

```
MODEL (ma'lumot qatlami)
  └── db/models/         — SQLAlchemy ORM modellari
  └── schemas/           — Pydantic input/output sxemalari

VIEWMODEL (biznes mantiq qatlami)
  └── services/          — Barcha biznes mantiq shu yerda
  └── repositories/      — DB bilan ishlash abstraktsiyasi

VIEW (interfeys qatlami)
  └── telegram/handlers/ — Telegram "view" sifatida
  └── api/routes/        — REST API "view" sifatida
```

Bu yondashuv juda muhim: **handler faqat So'rovni qabul qiladi va Javobni uzatadi** — hech qanday biznes mantiq handler ichida bo'lmaydi. Biznes mantiq faqat service qatlamida yashaydi.

### 3.2 SOLID Tamoyillarining Qo'llanilishi

**S — Single Responsibility (Bitta Mas'uliyat)**
Har bir sinf faqat bitta ish qiladi. Masalan, `LanguageDetector` faqat til aniqlaydi — javob yaratmaydi, bazaga yozmaydi. `KnowledgeRepository` faqat bazadan o'qiydi va yozadi — embedding hisoblashni bilmaydi.

**O — Open/Closed (Ochiq/Yopiq)**
Tizimga yangi til qo'shish uchun mavjud kodni o'zgartirish shart emas — faqat yangi `LanguageHandler` interfeysi implementatsiyasini qo'shamiz. Yangi media turi qo'shish uchun `BaseMediaProcessor` dan meros olamiz.

**L — Liskov Substitution (Almashtirish Tamoyili)**
`OpenAIEmbeddingService` ni `SentenceTransformerEmbeddingService` bilan almashtirsak, qolgan kod hech narsa bilmasligi kerak — ikkalasi ham `BaseEmbeddingService` interfeysi orqali ishlaydi.

**I — Interface Segregation (Interfeys Ajratish)**
`IReadableKnowledge` va `IWritableKnowledge` alohida interfeys sifatida ajratilgan. O'qish kerak bo'lganda faqat o'qish interfeysiga bog'lanamiz.

**D — Dependency Inversion (Bog'liqlik Inversiyasi)**
`BrainService` to'g'ridan-to'g'ri `PostgresKnowledgeRepository` ga emas, `IKnowledgeRepository` abstrakt interfeysiga bog'liq. Bu testlash va almashtirish imkonini beradi. FastAPI `Depends()` mexanizmi dependency injection uchun ishlatiladi.

---

## 4. TO'LIQ LOYIHA STRUKTURASI

```
mandarin_cargo_ai/
│
├── 📁 app/                              # Asosiy ilova kodi
│   │
│   ├── 📁 core/                         # Tizim yadro konfiguratsiyasi
│   │   ├── __init__.py
│   │   ├── config.py                    # Pydantic Settings — barcha .env o'zgaruvchilari
│   │   ├── database.py                  # Async SQLAlchemy engine va session factory
│   │   ├── redis_client.py              # Redis ulanish pool
│   │   ├── celery_app.py                # Celery konfiguratsiya
│   │   ├── logging.py                   # Loguru konfiguratsiya
│   │   └── exceptions.py               # Global maxsus xatoliklar (CustomException siniflari)
│   │
│   ├── 📁 db/                           # MA'LUMOTLAR BAZASI QATLAMI (Model)
│   │   ├── __init__.py
│   │   ├── 📁 models/                   # SQLAlchemy ORM modellari
│   │   │   ├── __init__.py
│   │   │   ├── base.py                  # Base model (id, created_at, updated_at)
│   │   │   ├── knowledge.py             # KnowledgeBase — savol-javob jadvali
│   │   │   ├── pending_question.py      # PendingQuestion — admin kutayotgan savollar
│   │   │   ├── conversation.py          # Conversation — suhbat tarixi
│   │   │   ├── user.py                  # TelegramUser — foydalanuvchilar
│   │   │   ├── linked_group.py          # LinkedGroup — bog'langan guruhlar
│   │   │   ├── external_api.py          # ExternalAPIConfig — tashqi API sozlamalari
│   │   │   ├── template_import.py       # TemplateImport — shablon yuklamalar tarixi
│   │   │   └── category.py              # Category — bilim kategoriyalari
│   │   │
│   │   └── 📁 migrations/               # Alembic migratsiya fayllari
│   │       ├── env.py
│   │       ├── script.py.mako
│   │       └── 📁 versions/             # Har bir migratsiya alohida fayl
│   │
│   ├── 📁 schemas/                      # PYDANTIC SXEMALARI (Model — I/O validatsiya)
│   │   ├── __init__.py
│   │   ├── knowledge.py                 # KnowledgeCreate, KnowledgeUpdate, KnowledgeResponse
│   │   ├── pending_question.py          # PendingQuestionResponse, AnswerPayload
│   │   ├── conversation.py              # ConversationResponse
│   │   ├── user.py                      # UserResponse
│   │   ├── linked_group.py              # GroupCreate, GroupResponse
│   │   ├── external_api.py              # APIConfigCreate, APIConfigResponse
│   │   ├── template.py                  # TemplateImportPayload
│   │   └── common.py                    # Pagination, StatusResponse, ErrorResponse
│   │
│   ├── 📁 repositories/                 # REPOZITORIY QATLAMI (ViewModel — DB abstraktsiya)
│   │   ├── __init__.py
│   │   ├── base.py                      # BaseRepository — umumiy CRUD metodlar
│   │   ├── interfaces/                  # Abstrakt interfeyslari
│   │   │   ├── __init__.py
│   │   │   ├── i_knowledge_repository.py
│   │   │   ├── i_pending_repository.py
│   │   │   ├── i_user_repository.py
│   │   │   └── i_conversation_repository.py
│   │   ├── knowledge_repository.py      # Q&A CRUD + vector search
│   │   ├── pending_repository.py        # Pending savollar bilan ishlash
│   │   ├── user_repository.py           # Foydalanuvchi bilan ishlash
│   │   ├── conversation_repository.py   # Suhbat tarixi yozish
│   │   ├── group_repository.py          # Guruh bilan ishlash
│   │   └── api_config_repository.py     # Tashqi API config CRUD
│   │
│   ├── 📁 services/                     # BIZNES MANTIQ QATLAMI (ViewModel — Core)
│   │   ├── __init__.py
│   │   │
│   │   ├── 📁 ai/                       # AI va NLP xizmatlari
│   │   │   ├── __init__.py
│   │   │   ├── interfaces/
│   │   │   │   ├── i_embedding_service.py   # Abstrakt embedding interfeysi
│   │   │   │   └── i_language_detector.py   # Abstrakt til aniqlash interfeysi
│   │   │   ├── embedding_service.py         # OpenAI yoki SentenceTransformer
│   │   │   ├── language_detector.py         # Tilni aniqlash (UZ/RU/EN + kril/lotin)
│   │   │   └── intent_classifier.py         # Niyat aniqlash (salom? savol? tracking?)
│   │   │
│   │   ├── 📁 knowledge/                # Bilim bazasi xizmatlari
│   │   │   ├── __init__.py
│   │   │   ├── brain_service.py         # Asosiy "miya" — savol+javob mos. topish
│   │   │   ├── learning_service.py      # Admin javobidan o'rganish mantiq
│   │   │   └── template_service.py      # Shablon asosida baza to'ldirish
│   │   │
│   │   ├── 📁 media/                    # Media qayta ishlash xizmatlari
│   │   │   ├── __init__.py
│   │   │   ├── interfaces/
│   │   │   │   └── i_media_processor.py # Abstrakt media processor interfeysi
│   │   │   ├── image_processor.py       # Rasm OCR (pytesseract)
│   │   │   ├── pdf_processor.py         # PDF matn chiqarish (pymupdf)
│   │   │   ├── docx_processor.py        # DOCX o'qish (python-docx)
│   │   │   └── media_router.py          # Fayl turini aniqlab to'g'ri processor ga yo'naltirish
│   │   │
│   │   ├── 📁 external/                 # Tashqi API integratsiya
│   │   │   ├── __init__.py
│   │   │   ├── api_caller.py            # Generic HTTP so'rov yuboruvchi
│   │   │   ├── tracking_service.py      # Tracking kodi bo'yicha ma'lumot olish
│   │   │   └── response_formatter.py    # API javobini Telegram uchun formatlash
│   │   │
│   │   ├── 📁 messaging/                # Xabar yuborish va formatlash
│   │   │   ├── __init__.py
│   │   │   ├── message_builder.py       # Javob matnini yaratish (til + shablon)
│   │   │   ├── admin_notifier.py        # Admin guruhga xabar yuborish
│   │   │   └── response_templates.py   # Barcha javob shablonlari (3 tilda)
│   │   │
│   │   └── 📁 session/                  # Foydalanuvchi sessiya boshqaruvi
│   │       ├── __init__.py
│   │       └── session_service.py       # Redis sessiya: til, holat, intro flag
│   │
│   ├── 📁 telegram/                     # TELEGRAM QATLAMI (View)
│   │   ├── __init__.py
│   │   ├── client.py                    # Pyrogram client yaratish va ishga tushirish
│   │   ├── middleware.py                # Har xabardan oldin: user yaratish, sessiya boshlash
│   │   ├── 📁 handlers/                 # Xabar handler'lari (faqat qabul qil va service ga uzat)
│   │   │   ├── __init__.py
│   │   │   ├── private_handler.py       # Shaxsiy DM xabarlar
│   │   │   ├── group_handler.py         # Guruh xabarlari (o'rganish uchun)
│   │   │   ├── media_handler.py         # Rasm, PDF, hujjat xabarlari
│   │   │   └── admin_reply_handler.py   # Admin guruhda reply — o'rganish trigger
│   │   └── 📁 filters/                  # Pyrogram filterlari
│   │       ├── __init__.py
│   │       ├── is_private.py            # Faqat DM filtri
│   │       ├── is_admin_group.py        # Faqat admin guruh filtri
│   │       └── is_reply_to_bot.py       # Bot xabariga reply filtri
│   │
│   ├── 📁 api/                          # FASTAPI QATLAMI (View — REST API)
│   │   ├── __init__.py
│   │   ├── main.py                      # FastAPI app instance va router ulash
│   │   ├── dependencies.py              # Umumiy Depends() — DB session, auth, pagination
│   │   ├── 📁 middleware/
│   │   │   ├── auth_middleware.py        # API key yoki JWT tekshirish
│   │   │   └── cors_middleware.py        # CORS sozlama
│   │   └── 📁 routes/
│   │       ├── __init__.py
│   │       ├── knowledge.py             # /knowledge — CRUD + qidiruv
│   │       ├── pending.py               # /pending — javob kutayotganlar ro'yxati
│   │       ├── conversations.py         # /conversations — suhbat tarixi
│   │       ├── users.py                 # /users — foydalanuvchilar
│   │       ├── groups.py                # /groups — guruhlar boshqaruvi
│   │       ├── external_apis.py         # /external-apis — tashqi API config
│   │       ├── templates.py             # /templates — shablon import
│   │       └── analytics.py             # /analytics — statistika
│   │
│   └── 📁 tasks/                        # CELERY FON VAZIFALARI
│       ├── __init__.py
│       ├── embedding_tasks.py           # Yangi savol uchun embedding hisoblash
│       ├── cleanup_tasks.py             # Eski pending savollarni tozalash
│       └── sync_tasks.py               # Guruhlardan o'rganish (periodically)
│
├── 📁 tests/                            # Testlar
│   ├── __init__.py
│   ├── conftest.py                      # Pytest fixtures (test DB, mock services)
│   ├── 📁 unit/
│   │   ├── test_brain_service.py
│   │   ├── test_language_detector.py
│   │   ├── test_media_processors.py
│   │   └── test_learning_service.py
│   ├── 📁 integration/
│   │   ├── test_knowledge_repository.py
│   │   └── test_external_api.py
│   └── 📁 e2e/
│       └── test_full_flow.py
│
├── 📁 alembic/                          # Alembic root (env.py va versions/)
│   ├── env.py
│   └── versions/
│       └── 001_initial_schema.py
│
├── 📁 scripts/                          # Yordamchi skriptlar
│   ├── seed_knowledge.py               # Boshlang'ich bilim bazasini to'ldirish
│   ├── import_template.py              # CSV/JSON shablon importi
│   └── create_admin.py                 # Birinchi admin API kalitini yaratish
│
├── 📁 docker/
│   ├── Dockerfile.api                   # FastAPI uchun
│   ├── Dockerfile.bot                   # Pyrogram userbot uchun
│   └── nginx.conf
│
├── .env.example                         # .env namunasi (haqiqiy qiymatlar yo'q)
├── .env                                 # Haqiqiy sozlamalar (gitignore da!)
├── docker-compose.yml                   # Barcha servislar: api, bot, db, redis, celery
├── docker-compose.dev.yml              # Development uchun qo'shimcha sozlamalar
├── alembic.ini                          # Alembic konfiguratsiya
├── pyproject.toml                       # Dependencylar va tooling (Poetry)
├── poetry.lock
└── README.md
```

---

## 5. MA'LUMOTLAR BAZASI SXEMASI

### 5.1 knowledge_base — Asosiy Bilim Jadvali

Bu tizimning eng muhim jadvali. Har bir savol-javob juftligi shu yerda saqlanadi.

```sql
CREATE TABLE knowledge_base (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Savol ma'lumotlari (3 tilda saqlash)
    question_original   TEXT NOT NULL,          -- Asl savol (qanday kelgan)
    question_uz         TEXT,                   -- O'zbek versiyasi (lotin)
    question_uz_cyr     TEXT,                   -- O'zbek versiyasi (kril)
    question_ru         TEXT,                   -- Rus versiyasi
    question_en         TEXT,                   -- Ingliz versiyasi

    -- Javob ma'lumotlari (3 tilda)
    answer_uz           TEXT,                   -- O'zbek javob (lotin)
    answer_uz_cyr       TEXT,                   -- O'zbek javob (kril)
    answer_ru           TEXT,                   -- Rus javob
    answer_en           TEXT,                   -- Ingliz javob

    -- Vektor embedding (semantic search uchun)
    question_embedding  vector(1536),           -- pgvector — asosiy qidiruv uchun

    -- Metadata
    category_id         UUID REFERENCES categories(id),
    source              VARCHAR(50) NOT NULL,   -- 'admin_taught' | 'template_import' | 'group_learned' | 'manual'
    confidence_score    FLOAT DEFAULT 1.0,      -- 0.0 dan 1.0 gacha
    use_count           INTEGER DEFAULT 0,      -- Necha marta ishlatilgan
    is_active           BOOLEAN DEFAULT TRUE,   -- Soft delete

    -- Audit
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    created_by          VARCHAR(100),           -- kim qo'shdi (admin username)
    updated_by          VARCHAR(100)
);

-- Semantic search uchun HNSW index (tezlik uchun muhim)
CREATE INDEX ON knowledge_base
    USING hnsw (question_embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
```

### 5.2 pending_questions — Admin Kutayotgan Savollar

```sql
CREATE TABLE pending_questions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    original_user_id    BIGINT NOT NULL,         -- Telegram user ID
    original_username   VARCHAR(255),
    original_message    TEXT NOT NULL,           -- Asl savol matni
    original_language   VARCHAR(10) NOT NULL,    -- 'uz' | 'uz_cyr' | 'ru' | 'en'

    -- Admin guruhda yuborilgan xabar haqida ma'lumot
    admin_group_id      BIGINT NOT NULL,         -- Guruh ID
    admin_message_id    INTEGER NOT NULL,        -- Guruhda xabarning ID si (reply uchun)

    -- Admin javobi (kelgandan keyin to'ldiriladi)
    admin_answer        TEXT,                    -- Admin bergan javob
    answered_by         VARCHAR(255),            -- Admin username
    answered_at         TIMESTAMPTZ,

    -- Holat
    status              VARCHAR(20) DEFAULT 'waiting',  -- 'waiting' | 'answered' | 'ignored' | 'expired'
    knowledge_id        UUID REFERENCES knowledge_base(id),  -- O'rganilgandan keyin

    created_at          TIMESTAMPTZ DEFAULT NOW(),
    expires_at          TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days'
);
```

### 5.3 categories — Bilim Kategoriyalari

```sql
CREATE TABLE categories (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name_uz     VARCHAR(255) NOT NULL,
    name_ru     VARCHAR(255) NOT NULL,
    name_en     VARCHAR(255) NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,    -- 'tracking' | 'pricing' | 'delivery' | 'general'
    description TEXT,
    is_active   BOOLEAN DEFAULT TRUE,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
```

### 5.4 telegram_users — Foydalanuvchilar

```sql
CREATE TABLE telegram_users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    telegram_id         BIGINT UNIQUE NOT NULL,
    username            VARCHAR(255),
    first_name          VARCHAR(255),
    last_name           VARCHAR(255),
    preferred_language  VARCHAR(10),            -- 'uz' | 'uz_cyr' | 'ru' | 'en'
    is_introduced       BOOLEAN DEFAULT FALSE,   -- AI o'zini tanishtirdimi?
    message_count       INTEGER DEFAULT 0,
    last_seen           TIMESTAMPTZ,
    is_blocked          BOOLEAN DEFAULT FALSE,   -- Bloklangan foydalanuvchi
    created_at          TIMESTAMPTZ DEFAULT NOW()
);
```

### 5.5 conversations — Suhbat Tarixi

```sql
CREATE TABLE conversations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES telegram_users(id),
    telegram_user_id BIGINT NOT NULL,
    message_text    TEXT,
    direction       VARCHAR(10) NOT NULL,        -- 'in' | 'out'
    language        VARCHAR(10),                 -- Aniqlangan til
    knowledge_id    UUID REFERENCES knowledge_base(id),  -- Qaysi javobdan foydalanildi
    media_type      VARCHAR(50),                 -- 'text' | 'photo' | 'pdf' | 'docx'
    intent          VARCHAR(50),                 -- Aniqlangan niyat
    response_time_ms INTEGER,                    -- Javob vaqti (ms)
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### 5.6 linked_groups — Bog'langan Guruhlar

```sql
CREATE TABLE linked_groups (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id        BIGINT UNIQUE NOT NULL,
    group_title     VARCHAR(500),
    group_username  VARCHAR(255),
    is_admin_group  BOOLEAN DEFAULT FALSE,       -- Bu admin guruhmi?
    learn_from_group BOOLEAN DEFAULT FALSE,      -- Bu guruhdan ham o'rgansinmi?
    is_active       BOOLEAN DEFAULT TRUE,
    added_at        TIMESTAMPTZ DEFAULT NOW()
);
```

### 5.7 external_api_configs — Tashqi API Konfiguratsiyalari

```sql
CREATE TABLE external_api_configs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255) NOT NULL,    -- 'Tracking API' | 'Price API'
    description         TEXT,
    base_url            VARCHAR(1000) NOT NULL,
    auth_type           VARCHAR(50),             -- 'bearer' | 'api_key' | 'basic' | 'none'
    auth_value          TEXT,                    -- Shifrlangan holda saqlanadi
    endpoint_template   VARCHAR(500),            -- '/api/track/{code}'
    trigger_keywords    JSONB DEFAULT '[]',      -- ["track", "trek", "трек", "tracking"]
    response_mapping    JSONB DEFAULT '{}',      -- API javobini qanday formatlash
    is_active           BOOLEAN DEFAULT TRUE,
    timeout_seconds     INTEGER DEFAULT 10,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 6. HAR BIR FAYLNING VAZIFASI

### 6.1 `app/core/config.py`

Pydantic `BaseSettings` yordamida `.env` fayldan barcha sozlamalarni o'qiydi. Bu faylda hech qanday mantiq yo'q — faqat sozlama yig'ish.

```python
# app/core/config.py

from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Ilova sozlamalari
    APP_NAME: str = "Mandarin Cargo AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str                          # API autentifikatsiya uchun

    # PostgreSQL
    DATABASE_URL: str                        # postgresql+asyncpg://user:pass@host/db
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str                           # redis://host:6379/0

    # Telegram
    TELEGRAM_API_ID: int
    TELEGRAM_API_HASH: str
    TELEGRAM_SESSION_NAME: str = "mandarin_cargo"
    TELEGRAM_PHONE_NUMBER: str               # Profilga ulanadigan telefon raqam
    ADMIN_GROUP_ID: int                      # Bilmagan savollar yuboriladi

    # AI / Embedding
    EMBEDDING_PROVIDER: str = "openai"      # 'openai' yoki 'local'
    OPENAI_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    SIMILARITY_THRESHOLD: float = 0.82      # Qancha o'xshash bo'lsa javob bersin

    # Celery
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str

    # Session vaqti
    REDIS_SESSION_TTL: int = 86400          # 24 soat (sekundda)
    PENDING_QUESTION_TTL: int = 604800      # 7 kun

    # Rate limiting
    MAX_MESSAGES_PER_MINUTE: int = 10       # Bitta foydalanuvchidan

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    # lru_cache — har safar yangi obyekt yaratilmasligi uchun
    return Settings()
```

### 6.2 `app/db/models/base.py`

Barcha modellar shu Base dan meros oladi. Har bir jadvalda avtomatik `id`, `created_at`, `updated_at` bo'ladi.

```python
# app/db/models/base.py

from sqlalchemy import Column, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase
import uuid

class Base(DeclarativeBase):
    pass

class TimestampMixin:
    """Barcha modellarda kerak bo'ladigan umumiy maydonlar."""
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(),
                       onupdate=func.now(), nullable=False)
```

### 6.3 `app/repositories/interfaces/i_knowledge_repository.py`

Bu fayl faqat abstrakt interfeys. Real implementatsiya PostgreSQL bilan ishlaydigan fayl bo'ladi. Shu tufayli test paytida Mock implementatsiyasini ishlatamiz.

```python
# app/repositories/interfaces/i_knowledge_repository.py

from abc import ABC, abstractmethod
from typing import Optional, List
from uuid import UUID

class IKnowledgeRepository(ABC):

    @abstractmethod
    async def find_similar(
        self, embedding: list[float], threshold: float, limit: int = 5
    ) -> list[dict]:
        """Vektor bo'yicha eng o'xshash savollarni topadi."""
        ...

    @abstractmethod
    async def create(self, data: dict) -> dict:
        """Yangi savol-javob juftini yaratadi."""
        ...

    @abstractmethod
    async def update(self, knowledge_id: UUID, data: dict) -> dict:
        """Mavjud yozuvni yangilaydi."""
        ...

    @abstractmethod
    async def delete(self, knowledge_id: UUID) -> bool:
        """Soft delete — is_active = False qiladi."""
        ...

    @abstractmethod
    async def increment_use_count(self, knowledge_id: UUID) -> None:
        """Har ishlatilganda statistikani yangilaydi."""
        ...
```

### 6.4 `app/services/ai/language_detector.py`

Bu xizmat foydalanuvchi xabarining tilini aniqlab, `Language` enum qaytaradi. Qo'shimcha murakkablik: o'zbek tilini kril va lotin skriptlarda farqlaydi.

```python
# app/services/ai/language_detector.py
# Bu fayl kontseptual tushuntirish — real implementatsiyada to'liq yoziladi

from enum import Enum

class Language(str, Enum):
    UZBEK_LATIN = "uz"           # lotin yozuvi
    UZBEK_CYRILLIC = "uz_cyr"   # kril yozuvi
    RUSSIAN = "ru"
    ENGLISH = "en"
    UNKNOWN = "unknown"

class LanguageDetector:
    """
    Vazifasi: Faqat tilni aniqlash.
    Boshqa hech narsa: javob yaratmaydi, bazaga yozmaydi.

    Kril va lotin farqlash mantiq:
    - Kril harflar (А-Я, а-я) ko'p bo'lsa va o'zbek so'zlari bo'lsa → uz_cyr
    - Lotin, lekin "sh", "ch", "o'", "g'" belgilari bo'lsa → uz
    - Kril, lekin o'zbek so'zlari yo'q → ru
    """

    UZBEK_CYRILLIC_CHARS = set("ЎўҚқҒғҲҳ")  # Faqat o'zbekchada bor kril harflar
    UZBEK_LATIN_MARKERS = ["sh", "ch", "o'", "g'", "o`", "g`"]

    def detect(self, text: str) -> Language:
        ...

    def _has_uzbek_cyrillic(self, text: str) -> bool:
        return any(ch in self.UZBEK_CYRILLIC_CHARS for ch in text)

    def _has_uzbek_latin_markers(self, text: str) -> bool:
        return any(marker in text.lower() for marker in self.UZBEK_LATIN_MARKERS)
```

### 6.5 `app/services/knowledge/brain_service.py`

Bu tizimning "miyasi". Foydalanuvchi xabari kelganda barcha qadamlarni boshqaradi. Lekin o'zi hech narsa qilmaydi — faqat boshqa xizmatlarni to'g'ri tartibda chaqiradi (Orchestrator pattern).

```python
# app/services/knowledge/brain_service.py — ORCHESTRATOR
# SOLID: bitta mas'uliyat — faqat oqimni boshqarish

class BrainService:
    """
    Bu klass hech qanday biznes mantiqni o'zi qilmaydi.
    U faqat boshqa xizmatlarni to'g'ri tartibda chaqiradi:

    1. LanguageDetector → tilni aniql
    2. IntentClassifier → niyatni aniql (salom? savol? fayl? tracking?)
    3. SessionService → foydalanuvchi holati (birinchi marta?)
    4. EmbeddingService → savolni vektorga ayla
    5. KnowledgeRepository → o'xshash savolni qidir
    6. [topilsa] → MessageBuilder → javob formatlash
    7. [topilmasa] → AdminNotifier → guruhga yuborish

    Qaytaradi: BrainResponse(text, should_send, language, knowledge_id)
    """
    def __init__(
        self,
        language_detector: ILanguageDetector,     # DI — interfeysi orqali
        intent_classifier: IntentClassifier,
        embedding_service: IEmbeddingService,     # DI — interfeysi orqali
        knowledge_repo: IKnowledgeRepository,     # DI — interfeysi orqali
        session_service: SessionService,
        admin_notifier: AdminNotifier,
        message_builder: MessageBuilder,
        external_api_service: ExternalAPIService,
    ):
        # Barcha bog'liqliklar tashqaridan kiritiladi (Dependency Inversion)
        ...

    async def process_message(
        self, user_id: int, message: str, username: str = None
    ) -> BrainResponse:
        ...

    async def process_media(
        self, user_id: int, file_path: str, file_type: str
    ) -> BrainResponse:
        ...
```

### 6.6 `app/services/knowledge/learning_service.py`

Bu xizmat faqat bitta narsani qiladi: Admin guruhda reply kelganda, o'sha reply'ni o'rganib, knowledge_base ga saqlaydi.

```python
# app/services/knowledge/learning_service.py
# Ishga tushish holati:
#   1. Admin guruhda botning xabariga reply keldi
#   2. admin_reply_handler.py bu xizmatni chaqiradi
#   3. Redis dan original savol topiladi (admin_message_id → pending_id)
#   4. Savol + javob embeddingga solinadi
#   5. knowledge_base ga 3 tilda saqlanadi
#   6. pending_questions jadvalida status = 'answered' qilinadi

class LearningService:

    async def learn_from_admin_reply(
        self,
        admin_message_id: int,      # Guruhda reply qilingan xabar ID
        admin_reply_text: str,       # Admin bergan javob matni
        admin_username: str
    ) -> Optional[UUID]:
        """
        Muvaffaqiyatli o'rgansa → yangi knowledge_id qaytaradi
        O'rgana olmasa (pending topilmasa) → None qaytaradi
        """
        ...
```

### 6.7 `app/services/messaging/response_templates.py`

Barcha belgilangan javob shablonlari shu yerda. Bu yerda mantiq yo'q — faqat matnlar.

```python
# app/services/messaging/response_templates.py

from enum import Enum
from app.services.ai.language_detector import Language

class TemplateKey(str, Enum):
    GREETING_FIRST = "greeting_first"        # Birinchi marta salom
    GREETING_REPEAT = "greeting_repeat"      # Keyingi salomlar
    UNKNOWN_QUESTION = "unknown_question"    # Bilmagan savol (jim turish)
    THINKING = "thinking"                    # Javob qidirilyapti
    MEDIA_RECEIVED = "media_received"        # Fayl qabul qilindi
    TRACKING_NOT_FOUND = "tracking_not_found"

TEMPLATES: dict[TemplateKey, dict[Language, str]] = {

    TemplateKey.GREETING_FIRST: {
        Language.UZBEK_LATIN: (
            "Assalomu alaykum! 👋\n\n"
            "Men Mandarin Cargo adminining sun'iy intellekt yordamchisiman. "
            "Sizga yuk jo'natish, kuzatish va narxlar bo'yicha yordam bera olaman.\n\n"
            "Nima yordam kerak?"
        ),
        Language.UZBEK_CYRILLIC: (
            "Ассалому алайкум! 👋\n\n"
            "Мен Мандарин Карго админининг сун'ий интеллект ёрдамчисиман. "
            "Сизга юк жўнатиш, кузатиш ва нархлар бўйича ёрдам бера оламан.\n\n"
            "Нима ёрдам керак?"
        ),
        Language.RUSSIAN: (
            "Ассалому алайкум! 👋\n\n"
            "Я — ИИ-помощник администратора Mandarin Cargo. "
            "Могу помочь с отправкой грузов, отслеживанием и ценами.\n\n"
            "Чем могу помочь?"
        ),
        Language.ENGLISH: (
            "Assalamu alaykum! 👋\n\n"
            "I'm the AI assistant of Mandarin Cargo admin. "
            "I can help you with shipping, tracking, and pricing.\n\n"
            "How can I help you?"
        ),
    },

    TemplateKey.GREETING_REPEAT: {
        Language.UZBEK_LATIN:      "Alaykum assalom! Nima yordam kerak? 😊",
        Language.UZBEK_CYRILLIC:   "Алайкум ассалом! Нима ёрдам керак? 😊",
        Language.RUSSIAN:          "И вам здравствуйте! Чем помочь? 😊",
        Language.ENGLISH:          "Hello again! How can I help? 😊",
    },

    # Bilmagan savolda foydalanuvchiga HECH NARSA YUBORILMAYDI
    # Lekin admin guruhga yuboriladi. Bu template admin guruh uchun:
    TemplateKey.UNKNOWN_QUESTION: {
        Language.UZBEK_LATIN: (
            "❓ *Yangi savol (javob yo'q)*\n\n"
            "👤 Foydalanuvchi: {username}\n"
            "💬 Savol: {question}\n"
            "🌐 Til: {language}\n"
            "🕐 Vaqt: {time}\n\n"
            "_Reply qiling — men o'rganib olaman_"
        ),
        # ... boshqa tillar ham xuddi shunday
    },
}

def get_template(key: TemplateKey, language: Language) -> str:
    """
    Berilgan kalit va til bo'yicha shablonni qaytaradi.
    Til topilmasa — ingliz tilidagini qaytaradi (fallback).
    """
    template_group = TEMPLATES.get(key, {})
    return template_group.get(language) or template_group.get(Language.ENGLISH, "")
```

### 6.8 `app/telegram/handlers/private_handler.py`

Bu handler faqat xabarni qabul qiladi va `BrainService` ga uzatadi. Handler da hech qanday biznes mantiq bo'lmaydi.

```python
# app/telegram/handlers/private_handler.py
# MVVM da BU "VIEW" — faqat qabul qil va javob ber

from pyrogram import Client, filters
from pyrogram.types import Message
from app.services.knowledge.brain_service import BrainService
from app.core.logging import logger

# Dependency Injection: handler yaratilib, unga service kiritiladi
def register_private_handlers(app: Client, brain_service: BrainService):

    @app.on_message(filters.private & filters.text)
    async def handle_private_text(client: Client, message: Message):
        """
        Bu handler quyidagilarni QILMAYDI:
        - Tilni aniqlamaydi
        - Bazaga yozmaydi
        - Javob matni yaratmaydi

        Faqat qiladi:
        - BrainService ni chaqiradi
        - Qaytgan javobni foydalanuvchiga yuboradi
        """
        try:
            response = await brain_service.process_message(
                user_id=message.from_user.id,
                message=message.text,
                username=message.from_user.username,
            )

            # Agar tizim javob bermasligi kerak bo'lsa (bilmagan savol)
            # response.should_send = False bo'ladi
            if response.should_send and response.text:
                await message.reply_text(response.text)

        except Exception as e:
            # Foydalanuvchiga xatolik ko'rsatilmaydi — logga yoziladi
            logger.error(f"Private handler error: {e}", exc_info=True)
```

### 6.9 `app/telegram/handlers/admin_reply_handler.py`

Bu handler eng muhim o'rganish triggerini boshqaradi.

```python
# app/telegram/handlers/admin_reply_handler.py
# Mantiq: Admin guruhda bot xabariga reply keldi → o'rgan

def register_admin_reply_handler(
    app: Client,
    learning_service: LearningService,
    redis_client: Redis
):

    @app.on_message(
        filters.chat(settings.ADMIN_GROUP_ID) &
        filters.reply &
        filters.text
    )
    async def handle_admin_reply(client: Client, message: Message):
        """
        Faqat admin guruhda ishlaydi.
        Faqat reply xabarlarda ishlaydi.

        Oqim:
        1. reply_to_message_id ni olamiz
        2. Redis dan shu ID ga tegishli pending_id ni qidiramiz
        3. LearningService.learn_from_admin_reply() ni chaqiramiz
        4. Muvaffaqiyatli bo'lsa — emoji bilan tasdiqlash
        """
        if not message.reply_to_message_id:
            return

        # Redis da bu xabar ID ga tegishli pending bor-yo'qligini tekshir
        pending_id = await redis_client.get(
            f"pending:msg:{message.reply_to_message_id}"
        )

        if not pending_id:
            return  # Bu oddiy guruh suhbati, bot xabariga reply emas

        knowledge_id = await learning_service.learn_from_admin_reply(
            admin_message_id=message.reply_to_message_id,
            admin_reply_text=message.text,
            admin_username=message.from_user.username or "admin"
        )

        if knowledge_id:
            # Admin ga tasdiqlash
            await message.reply_text("✅ O'rgandim! Keyingi safar o'zim javob beraman.")
        else:
            await message.reply_text("⚠️ Saqlashda xatolik. Qayta urinib ko'ring.")
```

### 6.10 `app/services/media/media_router.py`

SOLID — Open/Closed tamoyili misoli. Yangi fayl turi qo'shganda bu faylni o'zgartirmaymiz.

```python
# app/services/media/media_router.py

import magic  # fayl turini aniqlash

class MediaRouter:
    """
    Fayl turini aniqlab, to'g'ri processor ga yo'naltiradi.
    Yangi tur qo'shganda: faqat ro'yxatga qo'shamiz — mavjud kod o'zgarmaydi.
    Bu Open/Closed tamoyilining to'g'ridan-to'g'ri qo'llanilishi.
    """

    def __init__(self, processors: dict[str, IMediaProcessor]):
        # processors = {
        #     'image/jpeg': ImageProcessor(),
        #     'image/png':  ImageProcessor(),
        #     'application/pdf': PDFProcessor(),
        #     'application/vnd.openxmlformats..': DocxProcessor(),
        # }
        self._processors = processors

    async def process(self, file_path: str) -> MediaProcessResult:
        mime_type = magic.from_file(file_path, mime=True)

        # Fayl turiga mos processor topish
        processor = self._find_processor(mime_type)

        if not processor:
            return MediaProcessResult(
                success=False,
                error=f"Qo'llab-quvvatlanmagan fayl turi: {mime_type}"
            )

        return await processor.process(file_path)

    def _find_processor(self, mime_type: str) -> Optional[IMediaProcessor]:
        # To'liq mos kelishi
        if mime_type in self._processors:
            return self._processors[mime_type]
        # Umumiy tur bo'yicha (masalan 'image/*')
        base_type = mime_type.split('/')[0] + '/*'
        return self._processors.get(base_type)
```

---

## 7. KO'P TILLILIK TIZIMI (UZ/RU/EN)

### 7.1 Til Aniqlash Strategiyasi

Tizim 4 xil til variantini qo'llab-quvvatlaydi: o'zbek lotin, o'zbek kril, rus, ingliz. Til aniqlash ketma-ketligi quyidagicha:

**1-qadam: Kril yoki Lotin skript?**
Matnda kril harflar foizi 60% dan oshsa → kril deb hisoblanadi.

**2-qadam: Kril matn bo'lsa — Rus yoki O'zbek Kril?**
O'zbek krilida faqat shu harflar bor: `Ў, ў, Қ, қ, Ғ, ғ, Ҳ, ҳ`. Agar shu harflardan biri bo'lsa → o'zbek kril. Aks holda → rus.

**3-qadam: Lotin matn bo'lsa — O'zbek Lotin yoki Ingliz?**
O'zbekcha belgilar (`o'`, `g'`, `sh`, `ch`) yoki o'zbekcha so'zlar (`nima`, `qanday`, `salom`) bo'lsa → o'zbek lotin. Aks holda → ingliz.

**4-qadam: Aniqlanmasa**
`langdetect` kutubxonasi bilan tekshirish. Hali ham aniqlanmasa → ingliz (fallback).

### 7.2 Foydalanuvchi Til Preferensiyasi

Foydalanuvchi tilini Redis da saqlaymiz:

```
redis key: "user:lang:{telegram_user_id}"
value: "uz" | "uz_cyr" | "ru" | "en"
TTL: 24 soat (keyin qayta aniqlanadi)
```

Foydalanuvchi har yangi xabar yozganda tili qayta aniqlanadi va Redis yangilanadi. Bu muhim: odam bitta suhbatda til almashishi mumkin.

### 7.3 Knowledge Base da Ko'p Tillilik

Har bir savol-javob juftida 4 til varianti saqlanadi. `answer_uz`, `answer_uz_cyr`, `answer_ru`, `answer_en`. Admin faqat bir tilda javob bersa ham, tizim qolgan tillarga avtomatik tarjima qiladi (yoki bo'sh qoldiradi — bu holatda mavjud tildan foydalaniladi).

**Semantic qidiruv qanday ishlaydi ko'p tilda:**
Savol istalgan tilda kelishi mumkin. Embedding esa multilingual model ishlatgani uchun (masalan `multilingual-e5-large` yoki OpenAI `text-embedding-3-small`) bir xil mazmundagi savollar turli tillarda ham bir-biriga yaqin vektor hosil qiladi. Demak, rus tilida savol kelsa ham, o'zbekcha saqlangan javob topilishi mumkin.

---

## 8. O'RGANISH MEXANIZMI (LEARNING FLOW)

### 8.1 Bosqichlar (To'liq Oqim)

```
[1] Foydalanuvchi savol yozadi
         │
[2] BrainService: Embedding hisoblash (async Celery task)
         │
[3] KnowledgeRepository: Semantic qidiruv
    (cosine_similarity > SIMILARITY_THRESHOLD = 0.82)
         │
    ┌────┴────────────────────┐
    │ Topildi (sim > 0.82)   │ Topilmadi (sim < 0.82)
    │                         │
[4a] Javob olish             [4b] Pending yaratish
[5a] Tilga mos formatlash    [5b] Redis ga saqlash:
[6a] Foydalanuvchiga         │    "pending:msg:{group_msg_id}" → pending_id
     javob berish            [6b] Admin guruhga xabar yuborish
[7a] use_count + 1           [7b] Foydalanuvchiga HECH NARSA aytilmaydi
[8a] Conversation log        [7c] Admin Reply kutiladi...
         │                         │
         └──────────────────────────┘
                   [8] Admin Reply keldi
                         │
                   [9] admin_reply_handler:
                       Redis da msg_id → pending_id
                         │
                   [10] LearningService:
                        a) Pending dan original savol olish
                        b) Embedding hisoblash (har ikkala tilda)
                        c) knowledge_base ga saqlash
                        d) pending status = 'answered'
                        e) Redis dan o'chirish
                         │
                   [11] Admin ga: "✅ O'rgandim!"
```

### 8.2 Aqlning Oshishi (Confidence Score)

Har bir savol-javob juftida `confidence_score` bor (0.0 – 1.0). Yangi o'rganilgan bilim 0.8 dan boshlanadi. Har ishlatilganda 0.01 oshadi, max 1.0. Agar admin biron javobni o'chirsa — o'sha knowledge_base yozuvi `is_active = False` bo'ladi (Soft Delete).

### 8.3 Guruhdan O'rganish

Agar guruh `learn_from_group = True` bo'lsa, o'sha guruhda bo'ladigan savol-javob suhbatlaridan ham o'rganishi mumkin. Bunda suhbat tahlil qilinib, savol + javob juftlari aniqlanadi. Bu `tasks/sync_tasks.py` da Celery periodic task sifatida ishlaydi.

### 8.4 Shablon Orqali Baza Kiritish

```json
// template_format.json — Shablon fayl formati
{
  "version": "1.0",
  "category": "tracking",
  "entries": [
    {
      "question_uz": "Yukni qanday kuzatish mumkin?",
      "question_ru": "Как отследить груз?",
      "question_en": "How to track my shipment?",
      "answer_uz": "Track kodingizni @mandarin_track botga yuboring.",
      "answer_ru": "Отправьте ваш трек-код боту @mandarin_track.",
      "answer_en": "Send your track code to @mandarin_track bot.",
      "keywords": ["track", "kuzat", "трекинг", "tracking"]
    }
  ]
}
```

`scripts/import_template.py` va `/api/templates/` endpoint orqali import qilinadi.

---

## 9. MEDIA QAYTA ISHLASH

### 9.1 Rasm (OCR)

```
Foydalanuvchi rasm yuboradi
    │
Pyrogram → fayl yuklab olinadi (tmp/)
    │
MediaRouter: mime_type = 'image/jpeg' yoki 'image/png'
    │
ImageProcessor:
    1. Pillow bilan rasmni ochamiz
    2. Preprocessing: contrast, sharpen (OCR aniqligini oshirish)
    3. pytesseract.image_to_string(lang='uzb+rus+eng')
    4. Olingan matn BrainService ga uzatiladi
    │
Matn ichida tracking kodi bor-yo'qligini tekshirish:
    - Regex: [A-Z]{2,3}[0-9]{8,12}[A-Z]{2} (standart tracking format)
    │
[Topilsa] → ExternalAPIService ga yuborish
[Topilmasa] → Oddiy matn sifatida BrainService ga yuborish
```

### 9.2 PDF

```python
# app/services/media/pdf_processor.py — Kontseptual

class PDFProcessor(IMediaProcessor):
    """
    pymupdf (fitz) ishlatadi.
    Har sahifadan matn chiqaradi.
    Rasm bo'lsa → OCR qo'llaniladi.
    Maksimum 20 sahifa (katta PDF larda).
    """
    MAX_PAGES = 20
    MAX_TEXT_LENGTH = 5000  # Character

    async def process(self, file_path: str) -> MediaProcessResult:
        import fitz
        doc = fitz.open(file_path)
        text_parts = []

        for page_num in range(min(len(doc), self.MAX_PAGES)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                text_parts.append(text)
            else:
                # Matn yo'q → rasm bo'lishi mumkin → OCR
                pix = page.get_pixmap()
                # ... OCR qo'llaniladi

        full_text = "\n".join(text_parts)[:self.MAX_TEXT_LENGTH]
        return MediaProcessResult(success=True, text=full_text)
```

### 9.3 DOCX

```python
# app/services/media/docx_processor.py — Kontseptual

class DocxProcessor(IMediaProcessor):
    """
    python-docx ishlatadi.
    Barcha paragraflar va jadval katakchalaridan matn chiqaradi.
    """
    async def process(self, file_path: str) -> MediaProcessResult:
        from docx import Document
        doc = Document(file_path)
        texts = []

        # Paragraflar
        for para in doc.paragraphs:
            if para.text.strip():
                texts.append(para.text)

        # Jadvallar
        for table in doc.tables:
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    texts.append(" | ".join(row_texts))

        return MediaProcessResult(success=True, text="\n".join(texts))
```

---

## 10. TASHQI API INTEGRATSIYA

### 10.1 Qanday Ishlaydi

Ma'mur admin panelida yangi tashqi API qo'shadi: nom, URL, auth, trigger kalit so'zlar, endpoint shablon. Tizim foydalanuvchi xabarida shu kalit so'zlarni uchratsa, API ga so'rov yuboradi.

```
Foydalanuvchi: "MN123456789CN tracking ko'rsating"
    │
IntentClassifier: intent = 'tracking'
    │
ExternalAPIService:
    1. external_api_configs dan 'tracking' intent uchun config topish
    2. Matndan tracking kodini regex bilan ajratish: [A-Z]{2}[0-9]+[A-Z]{2}
    3. Config.endpoint_template: '/api/v1/track/{code}'
    4. HTTP GET so'rovi: base_url + endpoint
    5. Javobni response_mapping ga asosida formatlash
    │
MessageBuilder: Tilga mos natija matni yaratish
    │
Foydalanuvchiga javob
```

### 10.2 Tracking Natijasi Formatlash

```python
# response_mapping misoli (DB da JSON sifatida saqlanadi):
{
    "status": "$.data.status",          # JSONPath
    "location": "$.data.current_location",
    "expected_date": "$.data.eta",
    "template_uz": "📦 Yuk holati: {status}\n📍 Joylashuv: {location}\n📅 Kutilgan sana: {expected_date}",
    "template_ru": "📦 Статус груза: {status}\n📍 Местоположение: {location}\n📅 Ожидаемая дата: {expected_date}",
    "template_en": "📦 Shipment status: {status}\n📍 Location: {location}\n📅 Expected date: {expected_date}"
}
```

---

## 11. FASTAPI ENDPOINTLAR

### 11.1 Knowledge Base Endpointlari

```
GET    /api/v1/knowledge/           — Ro'yxat (pagination, filter, search)
POST   /api/v1/knowledge/           — Yangi savol-javob qo'shish
GET    /api/v1/knowledge/{id}       — Bitta ko'rish
PUT    /api/v1/knowledge/{id}       — To'liq yangilash
PATCH  /api/v1/knowledge/{id}       — Qisman yangilash
DELETE /api/v1/knowledge/{id}       — Soft delete
POST   /api/v1/knowledge/search     — Semantic qidiruv
POST   /api/v1/knowledge/bulk       — Ko'p yozuv bir vaqtda
```

### 11.2 Pending Savollar

```
GET    /api/v1/pending/             — Javob kutayotganlar (filter: waiting/answered)
GET    /api/v1/pending/{id}         — Bitta ko'rish
POST   /api/v1/pending/{id}/answer  — API orqali javob berish (web panel uchun)
DELETE /api/v1/pending/{id}         — Bekor qilish
```

### 11.3 Guruhlar va Konfiguratsiya

```
GET    /api/v1/groups/              — Bog'langan guruhlar
POST   /api/v1/groups/              — Guruh qo'shish
PATCH  /api/v1/groups/{id}          — Guruh sozlamalarini o'zgartirish
DELETE /api/v1/groups/{id}          — Guruhni ajratish

GET    /api/v1/external-apis/       — Tashqi API konfiguratsiyalari
POST   /api/v1/external-apis/       — Yangi API qo'shish
PUT    /api/v1/external-apis/{id}   — Yangilash
DELETE /api/v1/external-apis/{id}   — O'chirish

POST   /api/v1/templates/import     — JSON/CSV shablon import
GET    /api/v1/templates/exports    — Bazani eksport qilish
```

### 11.4 Analitika

```
GET    /api/v1/analytics/overview   — Umumiy statistika
GET    /api/v1/analytics/top-questions  — Eng ko'p so'ralgan savollar
GET    /api/v1/analytics/unanswered    — Javobsiz savollar
GET    /api/v1/analytics/languages     — Tillar bo'yicha taqsimot
GET    /api/v1/analytics/daily         — Kunlik faollik grafigi
```

### 11.5 WebSocket

```
WS     /ws/live                     — Real-vaqt yangi savollar (web panel uchun)
```

---

## 12. REDIS ISHLATISH STRATEGIYASI

Redis da barcha kalitlar prefiks bilan saqlanadi — bu kelajakda cluster ga o'tishni osonlashtiradi.

```
# Foydalanuvchi sessiyasi
"session:{user_id}"           → JSON: {lang, is_introduced, last_intent, state}
TTL: 86400 (24 soat)

# Pending savollar xaritalash (admin message ID → pending UUID)
"pending:msg:{group_msg_id}"  → pending_uuid (string)
TTL: 604800 (7 kun)

# Rate limiting
"ratelimit:{user_id}"         → so'rovlar soni (integer)
TTL: 60 (1 daqiqa)

# Embedding keshi (qayta-qayta bir xil savolni embed qilmaslik uchun)
"embed:{text_hash}"           → JSON (embedding vector)
TTL: 3600 (1 soat)

# Bot holati (ishga tushgan-tushmaganini tekshirish)
"bot:status"                  → "running" | "stopped"
TTL: yo'q (manual boshqaruv)

# Guruhdan o'rganish — oxirgi sinxronizatsiya vaqti
"group:sync:{group_id}"       → timestamp
TTL: yo'q
```

---

## 13. MUHIT O'ZGARUVCHILARI (.env)

```ini
# .env.example — Haqiqiy qiymatlar bo'lmagan namuna

# ===== ASOSIY =====
APP_NAME=Mandarin Cargo AI
DEBUG=false
SECRET_KEY=your-very-long-random-secret-key-here

# ===== PostgreSQL =====
DATABASE_URL=postgresql+asyncpg://mcargo_user:password@localhost:5432/mcargo_db
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

# ===== Redis =====
REDIS_URL=redis://:password@localhost:6379/0

# ===== Telegram =====
TELEGRAM_API_ID=123456
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_SESSION_NAME=mandarin_cargo
TELEGRAM_PHONE_NUMBER=+998901234567
ADMIN_GROUP_ID=-1001234567890

# ===== Embedding =====
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=sk-...
EMBEDDING_MODEL=text-embedding-3-small
SIMILARITY_THRESHOLD=0.82

# ===== Celery =====
CELERY_BROKER_URL=redis://:password@localhost:6379/1
CELERY_RESULT_BACKEND=redis://:password@localhost:6379/2

# ===== Sessiya =====
REDIS_SESSION_TTL=86400
PENDING_QUESTION_TTL=604800
MAX_MESSAGES_PER_MINUTE=10
```

---

## 14. AMALGA OSHIRISH PLANI

### 1-Bosqich: Asos (2-3 hafta)

Bu bosqichda tizimning skeletini quramiz. Maqsad: bitta savol kelganda javob bersin, bilmagan savol admin guruhga ketsin.

- PostgreSQL va Redis ulanish (core/database.py, core/redis_client.py)
- Barcha DB modellari va Alembic migratsiyalari
- `LanguageDetector` va `IntentClassifier` (salom/savol farqlash)
- `EmbeddingService` (OpenAI bilan)
- `KnowledgeRepository` (CRUD + pgvector qidiruv)
- `BrainService` (asosiy oqim)
- `LearningService` (admin reply → o'rganish)
- Pyrogram handlers (private + admin_reply)
- `SessionService` Redis bilan
- Boshlang'ich bilim bazasini to'ldirish (seed)

### 2-Bosqich: Media va Tashqi API (1-2 hafta)

- `ImageProcessor` (pytesseract + Pillow)
- `PDFProcessor` (pymupdf)
- `DocxProcessor` (python-docx)
- `MediaRouter` (MIME type → processor)
- `ExternalAPIService` (tracking API)
- Pyrogram `media_handler`

### 3-Bosqich: FastAPI Admin Panel Backend (1-2 hafta)

- Barcha CRUD endpointlar
- JWT autentifikatsiya
- Template import/export
- Analytics endpointlar
- WebSocket (real-time)
- Swagger dokumentatsiyasi

### 4-Bosqich: Sifat va Kengayish (1 hafta)

- Unit va integration testlar
- Celery background tasks
- Rate limiting
- Docker va Docker Compose sozlash
- Nginx konfiguratsiya
- Logging tizimi (Loguru)

---

## 15. XAVFSIZLIK VA BEST PRACTICES

### 15.1 Xavfsizlik Qoidalari

**Autentifikatsiya:** Tashqi API kalitlari va Telegram session fayli `.env` da saqlanadi, hech qachon git ga yuklanmaydi. `.gitignore` da `.env`, `*.session`, `__pycache__` bo'lishi shart.

**Ma'lumot xavfsizligi:** Tashqi API kalitlari DB da shifrlangan holda saqlanadi (Fernet simmetrik shifrlash). Foydalanuvchi telefon raqami log fayllariga yozilmaydi.

**Rate Limiting:** Bitta foydalanuvchi 1 daqiqada 10 tadan ko'p xabar yubora olmaydi. Bu Redis Counter bilan amalga oshiriladi.

**SQL Injection:** SQLAlchemy ORM ishlatgani uchun to'g'ridan-to'g'ri SQL yozmay, injection xavfi yo'q.

### 15.2 Kod Sifati Best Practices

**Type Hints:** Barcha funksiyalarda kiruvchi va chiquvchi turlar ko'rsatiladi. Bu kodni o'qishni va debug qilishni osonlashtiradi.

**Async/Await:** Barcha DB va HTTP so'rovlar `async` — tizim bir vaqtda ko'p foydalanuvchiga xizmat qilishi uchun.

**Dependency Injection:** FastAPI `Depends()` va sinf konstruktorlari orqali barcha bog'liqliklar tashqaridan kiritiladi. Testda Mock implementatsiya ishlatilaveradi.

**Logging:** `logger.info()`, `logger.error()` har muhim qadamda yoziladi. Foydalanuvchi ma'lumotlari (telefon, to'liq matn) log ga yozilmaydi — faqat anonimlar (user_id).

**Error Handling:** Barcha handler lar try/except bilan o'ralgan. Xato foydalanuvchiga ko'rsatilmaydi — logga yoziladi va admin guruhga xabar ketadi.

**Migrations:** Har DB o'zgarishi uchun yangi Alembic migratsiyasi yaratiladi. Hech qachon production DB ni qo'lda o'zgartirmaydi.

**Soft Delete:** Hech qanday muhim ma'lumot to'liq o'chirilmaydi — `is_active = False` qilinadi. Bu ma'lumotlarni tiklash imkonini beradi.

---

> **Hujjat versiyasi:** 1.0 | Oxirgi yangilanish: 2025
> **Mualliflik:** Mandarin Cargo AI Loyihasi
> **Texnologiyalar:** Python 3.11 · FastAPI · Pyrogram · PostgreSQL/pgvector · Redis · Alembic · Celery · Docker
```
