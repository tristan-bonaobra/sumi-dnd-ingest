from dnd_ingest.tag import tag_class
from dnd_ingest.db import db_engine
from sqlalchemy import text

engine = db_engine.get_engine()

def seed_tags():
    print("Seeding tags")
    with engine.begin() as conn:
        for e in tag_class.TargetType:
            conn.execute(
                text("INSERT INTO target_type(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )

        for e in tag_class.Effect:
            conn.execute(
                text("INSERT INTO effect(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )