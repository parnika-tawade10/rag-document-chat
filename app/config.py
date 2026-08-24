import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:root@localhost:5432/ragdb",
    )
    COLLECTION_NAME = "document_chunks"
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200


settings = Settings()

if not settings.GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY not set. Add it to your .env file. "
        "Get a free key at https://aistudio.google.com/apikey"
    )
