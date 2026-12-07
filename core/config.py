from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOT_TOKEN: str
    GROUP_ID: str
    ADMIN_USERNAMES: str = ""
    ADMIN_PASSWORD: str
    ANTHROPIC_API_KEY: str
    ANTHROPIC_MODEL: str = "claude-sonnet-4-6"
    DATABASE_URL: str = "sqlite:///./database/laporan.db"
    APP_ENV: str = "development"
    API_PORT: int = 8000
    GOOGLE_CREDENTIALS_PATH: str = "credentials.json"
    GOOGLE_CREDENTIALS_JSON: str = ""
    SPREADSHEET_ID: str = ""

    @property
    def admin_list(self) -> list[str]:
        return [u.strip().lower() for u in self.ADMIN_USERNAMES.split(",") if u.strip()]

    class Config:
        env_file = ".env"

settings = Settings()