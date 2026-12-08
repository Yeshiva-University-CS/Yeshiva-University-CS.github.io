from sqlmodel import Session, SQLModel, create_engine
from app.utils.logger import logger
from sqlalchemy import text

sqlite_file_name = "/db/database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"


connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

    # Check and add missing columns to the pod table
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(pod)"))
        existing_columns = [row[1] for row in result.fetchall()]

        # Define the columns we expect to exist with their types
        expected_columns = {
            "service_name": "TEXT",
            "number_of_replicas": "INTEGER",
            "resources": "TEXT",
        }

        # Check each column and add if missing
        for column_name, column_type in expected_columns.items():
            if column_name not in existing_columns:
                logger.info(f"Adding {column_name} column to pod table")
                conn.execute(
                    text(f"ALTER TABLE pod ADD COLUMN {column_name} {column_type}")
                )
                conn.commit()
                logger.info(f"Added {column_name} column successfully")

        if all(col in existing_columns for col in expected_columns):
            logger.info("All required columns already exist")


def get_session():
    with Session(engine) as session:
        yield session
