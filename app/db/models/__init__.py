"""Re-export all models so Alembic autogenerate sees them."""
from app.db.models.base import Base, TimestampMixin
from app.db.models.category import Category
from app.db.models.conversation import Conversation
from app.db.models.external_api import ExternalAPIConfig
from app.db.models.knowledge import KnowledgeBase
from app.db.models.linked_group import LinkedGroup
from app.db.models.pending_question import PendingQuestion
from app.db.models.template_import import TemplateImport
from app.db.models.user import TelegramUser

__all__ = [
    "Base",
    "TimestampMixin",
    "Category",
    "Conversation",
    "ExternalAPIConfig",
    "KnowledgeBase",
    "LinkedGroup",
    "PendingQuestion",
    "TemplateImport",
    "TelegramUser",
]
