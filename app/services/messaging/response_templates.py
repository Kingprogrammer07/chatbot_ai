"""All static response templates in 4 languages. No logic — just dict lookups."""
from __future__ import annotations

from enum import Enum

from app.services.ai.language import Language


class TemplateKey(str, Enum):
    GREETING_FIRST = "greeting_first"
    GREETING_REPEAT = "greeting_repeat"
    THANKS_REPLY = "thanks_reply"
    GOODBYE = "goodbye"
    THINKING = "thinking"
    MEDIA_RECEIVED = "media_received"
    TRACKING_NOT_FOUND = "tracking_not_found"
    ADMIN_NEW_QUESTION = "admin_new_question"
    ADMIN_LEARNED_ACK = "admin_learned_ack"
    LEARN_FAILED = "learn_failed"


_DEFAULT_LANG = Language.ENGLISH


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
            "Мен Мандарин Карго админининг сунъий интеллект ёрдамчисиман. "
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
        Language.UZBEK_LATIN: "Alaykum assalom! Nima yordam kerak? 😊",
        Language.UZBEK_CYRILLIC: "Алайкум ассалом! Нима ёрдам керак? 😊",
        Language.RUSSIAN: "И вам здравствуйте! Чем помочь? 😊",
        Language.ENGLISH: "Hello again! How can I help? 😊",
    },
    TemplateKey.THANKS_REPLY: {
        Language.UZBEK_LATIN: "Arzimaydi! Yana savolingiz bo'lsa, yozing.",
        Language.UZBEK_CYRILLIC: "Арзимайди! Яна саволингиз бўлса, ёзинг.",
        Language.RUSSIAN: "Пожалуйста! Если есть ещё вопросы — пишите.",
        Language.ENGLISH: "You're welcome! Feel free to ask anything else.",
    },
    TemplateKey.GOODBYE: {
        Language.UZBEK_LATIN: "Xayr! Yana ko'rishguncha. 👋",
        Language.UZBEK_CYRILLIC: "Хайр! Яна кўришгунча. 👋",
        Language.RUSSIAN: "До свидания! 👋",
        Language.ENGLISH: "Goodbye! 👋",
    },
    TemplateKey.THINKING: {
        Language.UZBEK_LATIN: "Bir lahza, javob qidiryapman... 🤔",
        Language.UZBEK_CYRILLIC: "Бир лаҳза, жавоб қидиряпман... 🤔",
        Language.RUSSIAN: "Минутку, ищу ответ... 🤔",
        Language.ENGLISH: "One moment, looking that up... 🤔",
    },
    TemplateKey.MEDIA_RECEIVED: {
        Language.UZBEK_LATIN: "Faylni qabul qildim, o'qiyapman... 📎",
        Language.UZBEK_CYRILLIC: "Файлни қабул қилдим, ўқияпман... 📎",
        Language.RUSSIAN: "Файл получил, читаю... 📎",
        Language.ENGLISH: "Got the file, reading it... 📎",
    },
    TemplateKey.TRACKING_NOT_FOUND: {
        Language.UZBEK_LATIN: "Bu kod bo'yicha ma'lumot topilmadi. Iltimos, kodni tekshirib qayta yuboring.",
        Language.UZBEK_CYRILLIC: "Бу код бўйича маълумот топилмади. Илтимос, кодни текшириб қайта юборинг.",
        Language.RUSSIAN: "По этому коду информация не найдена. Проверьте код и отправьте заново.",
        Language.ENGLISH: "No information for that code. Please check it and try again.",
    },
    TemplateKey.ADMIN_NEW_QUESTION: {
        Language.UZBEK_LATIN: (
            "❓ *Yangi savol — javob yo'q*\n\n"
            "👤 Foydalanuvchi: {username}\n"
            "🆔 ID: `{user_id}`\n"
            "🌐 Til: `{language}`\n"
            "🕐 Vaqt: {time}\n\n"
            "💬 *Savol:*\n{question}\n\n"
            "_Reply qiling — men o'rganib olaman._"
        ),
        Language.UZBEK_CYRILLIC: (
            "❓ *Янги савол — жавоб йўқ*\n\n"
            "👤 Фойдаланувчи: {username}\n"
            "🆔 ID: `{user_id}`\n"
            "🌐 Тил: `{language}`\n"
            "🕐 Вақт: {time}\n\n"
            "💬 *Савол:*\n{question}\n\n"
            "_Reply қилинг — мен ўрганиб оламан._"
        ),
        Language.RUSSIAN: (
            "❓ *Новый вопрос — нет ответа*\n\n"
            "👤 Пользователь: {username}\n"
            "🆔 ID: `{user_id}`\n"
            "🌐 Язык: `{language}`\n"
            "🕐 Время: {time}\n\n"
            "💬 *Вопрос:*\n{question}\n\n"
            "_Ответьте reply — я выучу._"
        ),
        Language.ENGLISH: (
            "❓ *New question — no answer*\n\n"
            "👤 User: {username}\n"
            "🆔 ID: `{user_id}`\n"
            "🌐 Lang: `{language}`\n"
            "🕐 Time: {time}\n\n"
            "💬 *Question:*\n{question}\n\n"
            "_Reply to teach me._"
        ),
    },
    TemplateKey.ADMIN_LEARNED_ACK: {
        Language.UZBEK_LATIN: "✅ O'rganildi.",
        Language.UZBEK_CYRILLIC: "✅ Ўргандим.",
        Language.RUSSIAN: "✅ Запомнил.",
        Language.ENGLISH: "✅ Learned.",
    },
    TemplateKey.LEARN_FAILED: {
        Language.UZBEK_LATIN: "⚠️ O'rgana olmadim — savol topilmadi yoki muddati o'tgan.",
        Language.UZBEK_CYRILLIC: "⚠️ Ўргана олмадим — савол топилмади ёки муддати ўтган.",
        Language.RUSSIAN: "⚠️ Не смог выучить — вопрос не найден или истёк срок.",
        Language.ENGLISH: "⚠️ Couldn't learn — pending question not found or expired.",
    },
}


def get_template(key: TemplateKey, language: Language) -> str:
    group = TEMPLATES.get(key, {})
    return group.get(language) or group.get(_DEFAULT_LANG, "")
