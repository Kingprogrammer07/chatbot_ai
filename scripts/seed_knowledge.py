"""Seed initial knowledge base with a handful of multi-language Q&A.

Usage: poetry run python -m scripts.seed_knowledge
"""
from __future__ import annotations

import asyncio

from app.core.database import db_session
from app.core.logging import configure_logging, logger
from app.repositories.knowledge_repository import KnowledgeRepository
from app.services.ai.embedding_service import build_embedding_service

SEEDS = [
    {
        "question_original": "Salom",
        "question_uz": "Salom",
        "question_uz_cyr": "Салом",
        "question_ru": "Привет",
        "question_en": "Hello",
        "answer_uz": "Assalomu alaykum! Mandarin Cargo yordamchisiman. Sizga qanday yordam bera olaman?",
        "answer_uz_cyr": "Ассалому алайкум! Мандарин Карго ёрдамчисиман. Сизга қандай ёрдам бера оламан?",
        "answer_ru": "Здравствуйте! Я помощник Mandarin Cargo. Чем могу помочь?",
        "answer_en": "Hello! I'm the Mandarin Cargo assistant. How can I help you?",
        "source": "manual",
    },
    {
        "question_original": "Yetkazib berish narxi qancha?",
        "question_uz": "Yetkazib berish narxi qancha?",
        "question_uz_cyr": "Етказиб бериш нархи қанча?",
        "question_ru": "Сколько стоит доставка?",
        "question_en": "How much does delivery cost?",
        "answer_uz": "Yetkazib berish narxi yuk og'irligi va manziliga bog'liq. Iltimos, manzil va og'irlikni yuboring — aniq narxni hisoblab beraman.",
        "answer_uz_cyr": "Етказиб бериш нархи юк оғирлиги ва манзилига боғлиқ. Илтимос, манзил ва оғирликни юборинг — аниқ нархни ҳисоблаб бераман.",
        "answer_ru": "Стоимость доставки зависит от веса и направления. Пришлите адрес и вес — рассчитаю точную цену.",
        "answer_en": "Delivery cost depends on weight and destination. Send the address and weight — I'll calculate the exact price.",
        "source": "manual",
    },
    {
        "question_original": "Yukni qanday kuzatsam bo'ladi?",
        "question_uz": "Yukni qanday kuzatsam bo'ladi?",
        "question_uz_cyr": "Юкни қандай кузатсам бўлади?",
        "question_ru": "Как отследить груз?",
        "question_en": "How can I track my parcel?",
        "answer_uz": "Tracking kodingizni shu yerga yuboring — men holatini ko'rsataman.",
        "answer_uz_cyr": "Tracking кодингизни шу ерга юборинг — мен ҳолатини кўрсатаман.",
        "answer_ru": "Пришлите трек-код сюда — я покажу статус.",
        "answer_en": "Send your tracking code here — I'll show the status.",
        "source": "manual",
    },
]


async def main() -> None:
    configure_logging()
    embedding_service = build_embedding_service()
    inserted = 0
    skipped = 0

    for seed in SEEDS:
        try:
            embedding = await embedding_service.embed(seed["question_original"])
        except Exception as e:
            logger.error(f"Embed failed for seed: {e}")
            skipped += 1
            continue

        payload = {**seed, "question_embedding": embedding}
        try:
            async with db_session() as session:
                await KnowledgeRepository(session).create(payload)
            inserted += 1
        except Exception as e:
            logger.error(f"Insert failed: {e}")
            skipped += 1

    logger.info(f"Seeding done. inserted={inserted} skipped={skipped}")


if __name__ == "__main__":
    asyncio.run(main())
