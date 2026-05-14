import os


class Config:
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    WTF_CSRF_ENABLED: bool = True
    BCRYPT_WORK_FACTOR: int = 12
    SESSION_LIFETIME_HOURS: int = 8
    MAX_LOGIN_ATTEMPTS: int = 5


class DevelopmentConfig(Config):
    DEBUG: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://avantfax:avantfax_dev@localhost:5432/avantfax",
    )


class TestingConfig(Config):
    TESTING: bool = True
    WTF_CSRF_ENABLED: bool = False
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://avantfax:avantfax_test@localhost:5433/avantfax_test",
    )


class ProductionConfig(Config):
    DEBUG: bool = False
    WTF_CSRF_ENABLED: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.environ["DATABASE_URL"]  # 미설정 시 즉시 실패


config_map: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
