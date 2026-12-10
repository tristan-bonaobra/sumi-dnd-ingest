from dnd_ingest.tag import tag_insert
from dnd_ingest.db import db_reinit
from dnd_ingest.ocr import ocr_insert

def main():
    db_reinit.reinitialize_database()
    ocr_insert.insert_all()
    tag_insert.seed_tags()
    for skill_type in ["ability", "passive"]: tag_insert.insert_tags_for_skills(skill_type)

def test():
    if __name__ == "__main__":
        main()

# test()