from sqlalchemy import create_engine

database_url = input("Enter Database URL: ")
engine = create_engine(database_url)

def get_engine():
    return engine