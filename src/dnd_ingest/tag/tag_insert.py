from dnd_ingest.config import CONFIG
from dnd_ingest.db import db_engine
from sqlalchemy import text
from typing import Literal
from loguru import logger
from pathlib import Path
from enum import Enum
import ollama
import httpx
import json
import time

# -----------------------------------------------------------------------------------------------
#   SEED DIMENSION TABLES
# -----------------------------------------------------------------------------------------------

class TargetType(str, Enum):
    SINGLE = "Single"
    MULTI = "Multi"
    SELF = "Self"
    RANDOM = "Random"
    REVENGE = "Revenge"
    AUTO = "Auto"
    SACRIFICE = "Sacrifice"
    FIELD = "Field"
    NOT_APPLICABLE = "<null>"

class Effect(str, Enum):
    DAMAGE = "Damage"
    DOT = "DoT"
    CC = "CC"
    BUFF = "Buff"
    DEBUFF = "Debuff"
    CLEANSE = "Cleanse"
    SUSTAIN = "Sustain"
    ANTIHEAL = "Antiheal"
    STEALTH = "Stealth"
    PERCEPTION = "Perception"
    RESOURCES = "Resources"
    SUMMON = "Summon"
    PERSUASION = "Persuasion"
    ANY = "Any"
    NOT_APPLICABLE = "<null>"

def seed_tags():
    logger.info("Seeding tags")

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        for e in TargetType:
            conn.execute(
                text("INSERT INTO target_type(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )

        for e in Effect:
            conn.execute(
                text("INSERT INTO effect(name) VALUES (:name) ON CONFLICT DO NOTHING;"),
                {"name": e.value}
            )

# -----------------------------------------------------------------------------------------------
#   RESPONSE FORMAT
# -----------------------------------------------------------------------------------------------

def get_response_format():
    return {
        "type": "object",
        "properties": {
            "target_type": {
                "type": "string",
                "enum": [e.value for e in TargetType]
            },
            "effects": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [e.value for e in Effect]
                }
            }
        },
        "required": ["target_type", "effects"]
    }

# -----------------------------------------------------------------------------------------------
#   AI STUFF
# -----------------------------------------------------------------------------------------------

SYSTEM_PROMPT = """
# Target Type Guide

Single (Affects one other ally or enemy)
Multi (Affects multiple allies or enemies)
Self (Affects the user)
Random (Affects a random ally or enemy)
Field (Affects the surroundings, such as a conjuring a summon or manipulating terrain)
Revenge (Takes effect upon receiving damage or debuffs)
Auto (Takes effect automatically as soon as a condition is met)
Sacrifice (Takes effect with a cost to health or life)

# Effect Guide

Damage (Deals damage, reducing the target's health)
DoT (Explicitly deals damage ticks over time)
CC (Crowd control, limiting mobility or suppressing abilities)
Buff (Boosts a stat or capability)
Debuff (Decreases a stat or the effectiveness an ability)
Cleanse (Cures inflictions such as debuffs, crowd control, or damage over time)
Sustain (Heals, reduces damage taken, or otherwise improves longevity)
Antiheal (Decreases or negates the effect of healing or sustain)
Stealth (Prevents being targeted entirely)
Perception (Reveals otherwise hidden information)
Resources (Manifests materials, tools, ammunition, etc.)
Summon (Manifests an autonomous entity onto the field)
Persuasion (Influences motive, feelings, or speech)
Any (Enables any possible effect, e.g. luck and roll chances)
<null> (No or unknown effect)"""

def get_bot_response(row):
    timeout = CONFIG["AI_TIMEOUT_SEC"]
    max_retries = CONFIG["AI_MAX_RETRIES"]
    temp_per_attempt = CONFIG["AI_TEMP_PER_ATTEMPT"]
    client = ollama.Client(timeout=timeout)

    for attempt in range(1, max_retries + 1):
        if attempt > 1:
            logger.info(f"\tOllama failed. Retrying...")

        try:
            response = client.chat(
                model="llama3.2",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": getattr(row, "def")},
                ],
                format=get_response_format(),
                options={
                    "temperature": temp_per_attempt * (attempt - 1),
                    "seed": (0 if attempt == 1 else None),
                },
            )
            return json.loads(response.message.content)

        except (httpx.TimeoutException, json.JSONDecodeError) as e:
            if attempt == max_retries:
                logger.info(f"\tOllama failed after {max_retries} attempts: {e}")
                return None
            else:
                time.sleep(1)

# -----------------------------------------------------------------------------------------------
#   DB STUFF
# -----------------------------------------------------------------------------------------------

SkillType = Literal["ability", "passive"]
script_dir = Path(__file__).parent

def insert_tags_for_skills(skill_type: SkillType):
    n_skills_processed = 0
    engine = db_engine.get_engine()

    with engine.connect() as conn:
        rows = conn.execute(text(f"SELECT * FROM {skill_type};")).fetchall()

    for row in rows:
        skill_name = getattr(row, "name", "<?>")
        logger.info(f"Inserting tags for {skill_type} {skill_name}")
        n_skills_processed += 1

        bot_response = get_bot_response(row)
        if not bot_response: continue

        with engine.connect() as conn:
            conn.execute(
                text(f"""
                    INSERT INTO {skill_type}_target_type ({skill_type}_id, type_id)
                    SELECT :skill_id, id 
                    FROM target_type 
                    WHERE target_type.name = :generated_target_type
                    ON CONFLICT ({skill_type}_id, type_id) DO NOTHING;
                """),
                {"skill_id": row.id, "generated_target_type": bot_response["target_type"]}
            )

            for generated_effect in bot_response["effects"]:
                conn.execute(
                    text(f"""
                        INSERT INTO {skill_type}_effect ({skill_type}_id, effect_id)
                        SELECT :skill_id, id 
                        FROM effect 
                        WHERE effect.name = :generated_effect
                        ON CONFLICT ({skill_type}_id, effect_id) DO NOTHING;
                    """),
                    {"skill_id": row.id, "generated_effect": generated_effect}
                )

            conn.commit()

    return n_skills_processed

def insert_tags_for_all_skills():
    abilities_processed = insert_tags_for_skills("ability")
    passives_processed = insert_tags_for_skills("passive")
    finalities_processed = insert_tags_for_skills("finality")
    attacks_processed = insert_tags_for_skills("attack")

    skills_processed = abilities_processed + passives_processed + finalities_processed + attacks_processed
    logger.info(f"Finished inserting tags for {skills_processed} skills")