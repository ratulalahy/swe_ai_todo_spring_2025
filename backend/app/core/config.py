from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Pulse"
    DATABASE_URL: str = "sqlite+aiosqlite:///./pulse.db"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///./test_pulse.db"

settings = Settings()
