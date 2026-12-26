import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    password = os.environ["POSTGRES_PASSWORD"]
    SQLALCHEMY_DATABASE_URI = f"postgresql://gridwatch:{password}@127.0.0.1:5433/gridwatch_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
