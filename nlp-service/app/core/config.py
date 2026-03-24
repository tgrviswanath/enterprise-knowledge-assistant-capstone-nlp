from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SPACY_MODEL: str = "en_core_web_sm"
    EMBED_MODEL: str = "all-MiniLM-L6-v2"
    OLLAMA_MODEL: str = "llama3"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    CHUNK_SIZE: int = 300
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5

    class Config:
        env_file = ".env"

settings = Settings()
