import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY")
    model_name: str = os.getenv("MODEL_NAME", "llama-3.3-70b-versatile")
    qdrant_url: str = os.getenv("QDRANT_URL")
    qdrant_key: str = os.getenv("QDRANT_API_KEY")
    supabase_url: str = os.getenv("SUPABASE_URL")
    supabase_key: str = os.getenv("SUPABASE_KEY")


sett = Settings()