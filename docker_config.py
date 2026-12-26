import os
from sqlalchemy import URL


class Config:
    SQLALCHEMY_DATABASE_URI = URL.create(
        "postgresql+psycopg2", username="gridwatch",
        password=os.environ["POSTGRES_PASSWORD"],
        host="db", port=5432, database="gridwatch_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
