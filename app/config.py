import os


class Settings:
    def __init__(self) -> None:
        self.database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:postgres@localhost:5432/room_booking",
        )
        self.jwt_secret = os.getenv("JWT_SECRET", "super-secret-jwt-key")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")


settings = Settings()
