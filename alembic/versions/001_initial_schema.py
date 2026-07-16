"""initial schema

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

EMBEDDING_DIM = 1536


def upgrade() -> None:
    # Extensions
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    op.create_table(
        "categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("name_uz", sa.String(255), nullable=False),
        sa.Column("name_ru", sa.String(255), nullable=False),
        sa.Column("name_en", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("ix_categories_slug", "categories", ["slug"], unique=True)

    op.create_table(
        "knowledge_base",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("question_original", sa.Text, nullable=False),
        sa.Column("question_uz", sa.Text, nullable=True),
        sa.Column("question_uz_cyr", sa.Text, nullable=True),
        sa.Column("question_ru", sa.Text, nullable=True),
        sa.Column("question_en", sa.Text, nullable=True),
        sa.Column("answer_uz", sa.Text, nullable=True),
        sa.Column("answer_uz_cyr", sa.Text, nullable=True),
        sa.Column("answer_ru", sa.Text, nullable=True),
        sa.Column("answer_en", sa.Text, nullable=True),
        sa.Column("question_embedding", Vector(EMBEDDING_DIM), nullable=True),
        sa.Column("category_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True),
        sa.Column("source", sa.String(50), nullable=False, server_default="manual"),
        sa.Column("confidence_score", sa.Float, nullable=False, server_default="1.0"),
        sa.Column("use_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(100), nullable=True),
        sa.Column("updated_by", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("ix_knowledge_base_is_active", "knowledge_base", ["is_active"])
    op.create_index("ix_knowledge_base_source", "knowledge_base", ["source"])
    op.create_index("ix_knowledge_base_category_id", "knowledge_base", ["category_id"])
    op.execute(
        "CREATE INDEX ix_knowledge_base_embedding_hnsw "
        "ON knowledge_base USING hnsw (question_embedding vector_cosine_ops) "
        "WITH (m = 16, ef_construction = 64);"
    )

    op.create_table(
        "telegram_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("telegram_id", sa.BigInteger, nullable=False, unique=True),
        sa.Column("username", sa.String(255), nullable=True),
        sa.Column("first_name", sa.String(255), nullable=True),
        sa.Column("last_name", sa.String(255), nullable=True),
        sa.Column("preferred_language", sa.String(10), nullable=True),
        sa.Column("is_introduced", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("message_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_blocked", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("ix_telegram_users_telegram_id", "telegram_users", ["telegram_id"], unique=True)

    op.create_table(
        "pending_questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("original_user_id", sa.BigInteger, nullable=False),
        sa.Column("original_username", sa.String(255), nullable=True),
        sa.Column("original_message", sa.Text, nullable=False),
        sa.Column("original_language", sa.String(10), nullable=False),
        sa.Column("admin_group_id", sa.BigInteger, nullable=False),
        sa.Column("admin_message_id", sa.Integer, nullable=False),
        sa.Column("admin_answer", sa.Text, nullable=True),
        sa.Column("answered_by", sa.String(255), nullable=True),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="waiting"),
        sa.Column("knowledge_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("knowledge_base.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW() + INTERVAL '7 days'")),
    )
    op.create_index("ix_pending_status", "pending_questions", ["status"])
    op.create_index("ix_pending_admin_msg", "pending_questions", ["admin_message_id"])
    op.create_index("ix_pending_user", "pending_questions", ["original_user_id"])

    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("telegram_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("telegram_user_id", sa.BigInteger, nullable=False),
        sa.Column("message_text", sa.Text, nullable=True),
        sa.Column("direction", sa.String(10), nullable=False),
        sa.Column("language", sa.String(10), nullable=True),
        sa.Column("knowledge_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("knowledge_base.id", ondelete="SET NULL"), nullable=True),
        sa.Column("media_type", sa.String(50), nullable=True),
        sa.Column("intent", sa.String(50), nullable=True),
        sa.Column("response_time_ms", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("ix_conversations_telegram_user_id", "conversations", ["telegram_user_id"])
    op.create_index("ix_conversations_created_at", "conversations", ["created_at"])

    op.create_table(
        "linked_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("group_id", sa.BigInteger, nullable=False, unique=True),
        sa.Column("group_title", sa.String(500), nullable=True),
        sa.Column("group_username", sa.String(255), nullable=True),
        sa.Column("is_admin_group", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("learn_from_group", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )
    op.create_index("ix_linked_groups_group_id", "linked_groups", ["group_id"], unique=True)

    op.create_table(
        "external_api_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("base_url", sa.String(1000), nullable=False),
        sa.Column("auth_type", sa.String(50), nullable=True),
        sa.Column("auth_value", sa.Text, nullable=True),
        sa.Column("endpoint_template", sa.String(500), nullable=True),
        sa.Column("trigger_keywords", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("response_mapping", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("timeout_seconds", sa.Integer, nullable=False, server_default="10"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )

    op.create_table(
        "template_imports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("format", sa.String(20), nullable=False),
        sa.Column("rows_total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_imported", sa.Integer, nullable=False, server_default="0"),
        sa.Column("rows_skipped", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("imported_by", sa.String(255), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("template_imports")
    op.drop_table("external_api_configs")
    op.drop_index("ix_linked_groups_group_id", table_name="linked_groups")
    op.drop_table("linked_groups")
    op.drop_index("ix_conversations_created_at", table_name="conversations")
    op.drop_index("ix_conversations_telegram_user_id", table_name="conversations")
    op.drop_table("conversations")
    op.drop_index("ix_pending_user", table_name="pending_questions")
    op.drop_index("ix_pending_admin_msg", table_name="pending_questions")
    op.drop_index("ix_pending_status", table_name="pending_questions")
    op.drop_table("pending_questions")
    op.drop_index("ix_telegram_users_telegram_id", table_name="telegram_users")
    op.drop_table("telegram_users")
    op.execute("DROP INDEX IF EXISTS ix_knowledge_base_embedding_hnsw;")
    op.drop_index("ix_knowledge_base_category_id", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_source", table_name="knowledge_base")
    op.drop_index("ix_knowledge_base_is_active", table_name="knowledge_base")
    op.drop_table("knowledge_base")
    op.drop_index("ix_categories_slug", table_name="categories")
    op.drop_table("categories")
