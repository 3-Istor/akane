from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_enabled: bool = True
    db_type: str = "sqlite"
    sqlite_path: str = "./app.db"
    db_host: str = "db"
    db_port: int = 5432
    db_name: str = "app_db"
    db_user: str = "postgres"
    db_password: str = "postgres"
    # Comma-separated user ids who can read the usage dashboard; empty: nobody.
    admin_user_ids: str = ""
    # Le monde: the dev server's --monde-debug (every quest open, POST /api/monde/debug/items). Never deployed.
    monde_debug: bool = False
    oidc_issuer: str = "https://auth.3istor.com/realms/akane"
    # La boucle de nuit: the MCP tools the platform's agent gateway calls, mounted at /mcp on the API's
    # port (the public nginx forwards only /api/*). Their callers carry tokens of the platform realm.
    mcp_enabled: bool = False
    mcp_issuer: str = "https://auth.3istor.com/realms/3istor"
    mcp_project: str = "akane"
    # The `azp` (Keycloak client) of the night agent, the only caller allowed to write a plan.
    # Empty: no plan can be written.
    mcp_write_azp: str = ""

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), env_file_encoding="utf-8")

    @property
    def database_url(self) -> str | None:
        if not self.db_enabled:
            return None

        if self.db_type == "sqlite":
            return f"sqlite:///{self.sqlite_path}"

        if self.db_type == "postgres":
            return (
                f"postgresql+psycopg://{self.db_user}:{self.db_password}"
                f"@{self.db_host}:{self.db_port}/{self.db_name}"
            )

        raise ValueError(f"Unsupported DB_TYPE: {self.db_type}")


@lru_cache
def get_settings() -> Settings:
    return Settings()
