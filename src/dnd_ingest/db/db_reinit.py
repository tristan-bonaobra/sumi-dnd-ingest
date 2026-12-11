from dnd_ingest.db import db_engine
from sqlalchemy import text
from loguru import logger
from pathlib import Path
import os

dnd_ingest_dir = Path(__file__).resolve().parents[1]
script_dir = Path(__file__).parent
schema_source_path = script_dir / "sql" / "schema.sql"

def nuke_schema():
    logger.info("Nuking database")

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        conn.execute(text("""
            DROP SCHEMA IF EXISTS public CASCADE;
            CREATE SCHEMA public;
        """))

def create_readonly_role():
    logger.info("Creating readonly role")

    engine = db_engine.get_engine()
    with engine.connect() as conn:
        try:
            conn.execute(text(f"CREATE ROLE readonly WITH LOGIN PASSWORD  '{os.getenv("READONLY_PASSWORD")}';"))
            conn.commit()
        except Exception:
            conn.rollback()

        # Guardrails
        conn.execute(text("""
            GRANT pg_read_all_data TO readonly;
            ALTER ROLE readonly SET default_transaction_read_only = on;
            ALTER ROLE readonly SET statement_timeout = '2000';
            ALTER ROLE readonly SET idle_in_transaction_session_timeout = '5000';
            ALTER ROLE readonly SET lock_timeout = '1000';
            ALTER ROLE readonly CONNECTION LIMIT 5;
        """))

        conn.commit()

def init_schema():
    logger.info("Initializing schema")

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        with open(schema_source_path, "r", encoding="utf-8") as file:
            conn.execute(text(file.read()))

def reinitialize_database():
    nuke_schema()
    create_readonly_role()
    init_schema()