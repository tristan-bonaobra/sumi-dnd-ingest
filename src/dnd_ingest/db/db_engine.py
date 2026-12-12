from sqlalchemy import create_engine

print("Prepare an admin role for an empty Postgres database.")
print("WARNING: This program is DELETES EVERYTHING in the existing database. Do not run this in a production environment.")

database_url = input("Enter Database URL: ")

print()

def get_engine():
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=300,
    )
    return engine