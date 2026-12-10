from dnd_ingest.tag import seed_tags, insert_tags_for_skills, nuke_database_and_generate_prompts
from dnd_ingest.db import reinitialize_database
from dnd_ingest.ocr import ocr_insert

def main():
    nuke_database_and_generate_prompts()
    reinitialize_database()
    ocr_insert.insert_all()
    seed_tags()
    for skill_type in ["ability", "passive"]: insert_tags_for_skills(skill_type)