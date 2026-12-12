from dnd_ingest.ocr import ocr_vision, ocr_image_extractor
from dnd_ingest.db import db_engine
from sqlalchemy import text
from typing import Literal
from loguru import logger
import re

SkillType = Literal["ability", "passive"]

def extract_skills(scan_data, prefix, n_skills):
    skills = []
    for i in range(1, n_skills + 1):
        skill = scan_data.get(
            f"{prefix}_{i}" if n_skills > 1 else prefix,
            {}
        )

        if skill.get("is_field_visible"):
            # Fit it into the schema
            skills.append({
                "name": skill.get("name"),
                "def": skill.get("description"),
                "ac_cost": skill.get("ac_cost"),
            })

    return skills

def insert_scans(scans):
    n_classes_inserted = 0
    n_skills_inserted = 0

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        for scan in scans:
            scan_data = scan.get("scan_data", {})
            
            if not scan_data.get("is_character_overview"):
                logger.info(f"{scan.get("file")} is not a class overview; skipping")
                continue

            class_name = scan_data["character_name"]
            logger.info(f"Inserting class {class_name}")

            # Insert class
            returned_class_id = conn.execute(
                text("""
                    INSERT INTO class(name) VALUES(:name)
                    ON CONFLICT (name) DO UPDATE
                        SET name = EXCLUDED.name
                    RETURNING id;
                """),
                {"name": class_name}
            ).scalar()
            n_classes_inserted += 1

            # Insert passives
            passives = extract_skills(scan_data, "passive", n_skills=2)
            for new_passive in passives:
                logger.info(f"Inserting passive {new_passive["name"]}")
                returned_passive_id = conn.execute(
                    text("""
                        INSERT INTO passive(name, def) VALUES (:name, :def)
                        ON CONFLICT (name) DO UPDATE
                            SET name = EXCLUDED.name
                        RETURNING id;
                    """),
                    {
                        "name": new_passive["name"],
                        "def": new_passive["def"]
                    }
                ).scalar()
                conn.execute(
                    text("""
                        INSERT INTO class_passive(class_id, passive_id)
                        VALUES (:class_id, :passive_id)
                        ON CONFLICT DO NOTHING;
                    """),
                    {
                        "class_id": returned_class_id,
                        "passive_id": returned_passive_id
                    }
                )
                n_skills_inserted += 1

            # Insert abilities
            abilities = extract_skills(scan_data, "ability", n_skills=2)
            for new_ability in abilities:
                logger.info(f"Inserting ability {new_ability["name"]}")
                returned_ability_id = conn.execute(
                    text("""
                        INSERT INTO ability(name, def, ac_cost) VALUES (:name, :def, :ac_cost)
                        ON CONFLICT (name) DO UPDATE
                            SET name = EXCLUDED.name
                        RETURNING id;
                    """),
                    {
                        "name": new_ability["name"],
                        "def": new_ability["def"],
                        "ac_cost": new_ability["ac_cost"]
                    }
                ).scalar()
                conn.execute(
                    text("""
                        INSERT INTO class_ability(class_id, ability_id)
                        VALUES (:class_id, :ability_id)
                        ON CONFLICT DO NOTHING;
                    """),
                    {
                        "class_id": returned_class_id,
                        "ability_id": returned_ability_id
                    }
                )
                n_skills_inserted += 1

            # Insert finalities
            finalities = extract_skills(scan_data, "finality", n_skills=1)
            for new_finality in finalities:
                logger.info(f"Inserting finality {new_finality["name"]}")
                returned_finality_id = conn.execute(
                    text("""
                        INSERT INTO finality(name, def) VALUES (:name, :def)
                        ON CONFLICT (name) DO UPDATE
                            SET name = EXCLUDED.name
                        RETURNING id;
                    """),
                    {
                        "name": new_finality["name"],
                        "def": new_finality["def"]
                    }
                ).scalar()
                conn.execute(
                    text("""
                        INSERT INTO class_finality(class_id, finality_id)
                        VALUES (:class_id, :finality_id)
                        ON CONFLICT DO NOTHING;
                    """),
                    {
                        "class_id": returned_class_id,
                        "finality_id": returned_finality_id
                    }
                )
                n_skills_inserted += 1

            # Insert basic attacks
            attacks = extract_skills(scan_data, "basic_attack", n_skills=1)
            for new_attack in attacks:
                logger.info(f"Inserting basic attack {new_attack["name"]}")
                returned_attack_id = conn.execute(
                    text("""
                        INSERT INTO attack(name, def) VALUES (:name, :def)
                        ON CONFLICT (name) DO UPDATE
                            SET name = EXCLUDED.name
                        RETURNING id;
                    """),
                    {
                        "name": new_attack["name"],
                        "def": new_attack["def"]
                    }
                ).scalar()
                conn.execute(
                    text("""
                        INSERT INTO class_attack(class_id, attack_id)
                        VALUES (:class_id, :attack_id)
                        ON CONFLICT DO NOTHING;
                    """),
                    {
                        "class_id": returned_class_id,
                        "attack_id": returned_attack_id
                    }
                )
                n_skills_inserted += 1

    logger.info(f"Finished inserting {n_skills_inserted} skills from {n_classes_inserted} classes")

def insert_keywords_for_skill_type(skill_type: SkillType):
    logger.info(f"Inserting keywords for {skill_type}")

    engine = db_engine.get_engine()
    with engine.begin() as conn:
        rows = conn.execute(text(f"SELECT id, name, def FROM {skill_type};")).fetchall()
        for row in rows:
            if not getattr(row, "def", None):
                continue
            keywords = re.findall(r'\[(.*?)\]', getattr(row, "def", None))
            for keyword in keywords:
                returned_keyword_id = conn.execute(
                    text("""
                        INSERT INTO keyword(name) VALUES (:name)
                        ON CONFLICT (name) DO UPDATE
                            SET name = EXCLUDED.name
                        RETURNING id;
                    """),
                    {
                        "name": clean_keyword(keyword)
                    }
                ).scalar()
                conn.execute(
                    text(f"""
                        INSERT INTO {skill_type}_keyword({skill_type}_id, keyword_id)
                        VALUES (:{skill_type}_id, :keyword_id)
                        ON CONFLICT DO NOTHING;
                    """),
                    {
                        f"{skill_type}_id": row.id,
                        "keyword_id": returned_keyword_id
                    }
                )

def clean_keyword(text_str: str) -> str:
    return re.sub(r'[^a-z\s]', '', text_str.lower()).strip()

def insert_all():
    image_paths = ocr_image_extractor.extract_images_from_all_listed_files()
    scans = ocr_vision.scan_images(image_paths)
    insert_scans(scans)
    insert_keywords_for_skill_type("ability")
    insert_keywords_for_skill_type("passive")