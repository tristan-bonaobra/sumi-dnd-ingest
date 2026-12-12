import traceback

if __name__ == "__main__":
    try:
        from dnd_ingest.tag import tag_insert
        from dnd_ingest.db import db_reinit
        from dnd_ingest.ocr import ocr_insert

        db_reinit.reinitialize_database()
        ocr_insert.insert_all()
        tag_insert.seed_tags()
        tag_insert.insert_tags_for_all_skills()
    except BaseException:
        print("\nAn unexpected error occurred:")
        traceback.print_exc()
    finally:
        input("\nPress Enter to exit...")