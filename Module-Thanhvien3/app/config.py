from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Module 3 - Service Request Management"
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    database_url: str = "sqlite:///./module3.db"
    test_database_url: str = "sqlite:///./module3_test.db"
    auth_disabled: bool = False
    auth_api_key: str = "change-this-api-key"
    auth_header: str = "X-API-Key"
    jwt_secret: str = "module-3-local-jwt-secret-change-2026"
    jwt_algorithm: str = "HS256"


settings = Settings()
