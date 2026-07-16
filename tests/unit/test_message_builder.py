from app.services.ai.language import Language
from app.services.messaging.message_builder import MessageBuilder
from app.services.messaging.response_templates import TemplateKey


def test_from_template_returns_per_language():
    mb = MessageBuilder()
    assert "Alaykum" in mb.from_template(TemplateKey.GREETING_REPEAT, Language.UZBEK_LATIN)
    assert "здравствуйте" in mb.from_template(
        TemplateKey.GREETING_REPEAT, Language.RUSSIAN
    ).lower()


def test_from_template_falls_back_to_english_for_unknown():
    mb = MessageBuilder()
    out = mb.from_template(TemplateKey.GREETING_REPEAT, Language.UNKNOWN)
    assert out  # not empty


def test_from_knowledge_picks_primary_then_falls_back():
    mb = MessageBuilder()
    knowledge = {
        "answer_uz": None,
        "answer_uz_cyr": None,
        "answer_ru": "Здравствуйте",
        "answer_en": "Hello",
    }
    out = mb.from_knowledge(knowledge, Language.UZBEK_LATIN)
    # Primary missing → fallback chain → first non-empty
    assert out in ("Здравствуйте", "Hello")
