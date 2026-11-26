from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:Naiza2022@localhost:5432/bug_diagnosis"
    )

    class Config:
        env_file = ".env"


settings = Settings()