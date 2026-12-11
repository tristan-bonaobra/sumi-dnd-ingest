from dnd_ingest.tag import tag_insert
from dnd_ingest.db import db_reinit
from dnd_ingest.ocr import ocr_insert

def main():
    db_reinit.reinitialize_database()
    ocr_insert.insert_all()
    tag_insert.seed_tags()
    tag_insert.insert_tags_for_skills("ability")
    tag_insert.insert_tags_for_skills("passive")
    tag_insert.insert_tags_for_skills("finality")
    tag_insert.insert_tags_for_skills("attack")

def test():
    if __name__ == "__main__":
        main()

# test()