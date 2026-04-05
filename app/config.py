import os


def read_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:postgres@localhost:5432/room_booking",
        )
        self.jwt_secret = os.getenv("JWT_SECRET", "super-secret-jwt-key")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.conference_service_fail = read_bool_env("CONFERENCE_SERVICE_FAIL", False)
        self.conference_link_base_url = os.getenv("CONFERENCE_LINK_BASE_URL", "https://conference.local")


settings = Settings()
