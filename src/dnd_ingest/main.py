from loguru import logger
import traceback
import sys

def main():
    from dnd_ingest.tag import tag_insert
    from dnd_ingest.db import db_reinit
    from dnd_ingest.ocr import ocr_insert

    logger.remove()
    logger.add(sys.stderr, format="<green>[{time:HH:mm:ss}]</green> {message}")

    db_reinit.reinitialize_database()
    ocr_insert.insert_all()
    tag_insert.seed_tags()
    tag_insert.insert_tags_for_all_skills()

    logger.info("Ingestion complete!")

if __name__ == "__main__":
    try:
        main()
    except BaseException:
        print("\nAn unexpected error occurred:")
        traceback.print_exc()
    finally:
        input("\nPress Enter to exit...")