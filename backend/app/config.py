import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "gemma2-9b-it"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/hcp_crm"
    SQLITE_FALLBACK_URL: str = "sqlite:///./hcp_crm.db"
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    ENV: str = "development"

    class Config:
        env_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '../.env'))
        env_file_encoding = 'utf-8'
        extra = 'ignore'

settings = Settings()
# Explicitly expose GROQ_API_KEY to os environment for LangChain integrations
os.environ["GROQ_API_KEY"] = settings.GROQ_API_KEY
