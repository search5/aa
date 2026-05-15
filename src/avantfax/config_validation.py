import os
import logging

logger = logging.getLogger(__name__)

REQUIRED_VARS = [
    "SECRET_KEY",
]

RECOMMENDED_VARS = [
    "DATABASE_URL",
]


def validate_config() -> list[str]:
    warnings: list[str] = []

    for var in REQUIRED_VARS:
        val = os.environ.get(var)
        if not val or val == "change-me-in-production":
            warnings.append(
                f"{var} is not set or still using default value. "
                f"Set it in your .env file or environment."
            )

    db_url = os.environ.get("DATABASE_URL", "")
    if db_url and "localhost" in db_url:
        logger.info("Using local database: %s", db_url)

    secret = os.environ.get("SECRET_KEY", "")
    if secret and len(secret) < 20:
        warnings.append(
            "SECRET_KEY is too short. Use at least 32 characters."
        )

    return warnings
