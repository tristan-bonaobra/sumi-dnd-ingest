from sqlalchemy import create_engine

database_url = input("Enter Database URL: ")

def get_engine():
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=300,
    )
    return engine