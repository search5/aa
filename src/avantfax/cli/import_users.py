import argparse
import csv
import logging
import sys

from avantfax.extensions import db
from avantfax.models.user import User
from avantfax.auth.utils import hash_password

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("import_users")


def import_users(filepath: str, delimiter: str = "\t") -> int:
    count = 0
    with open(filepath, newline="") as f:
        reader = csv.reader(f, delimiter=delimiter)
        for row in reader:
            if len(row) < 3:
                logger.warning("Skipping row (need at least 3 columns): %s", row)
                continue
            name = row[0].strip()
            username = row[1].strip()
            password = row[2].strip()
            email = row[3].strip() if len(row) > 3 else f"{username}@localhost"

            if not username or not password:
                logger.warning("Skipping row with empty username or password")
                continue

            existing = db.session.query(User).filter_by(username=username).first()
            if existing:
                logger.info("User %s already exists, skipping", username)
                continue

            user = User(
                name=name,
                username=username,
                password_hash=hash_password(password),
                email=email,
            )
            db.session.add(user)
            count += 1

    db.session.commit()
    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import users from a tab-separated file"
    )
    parser.add_argument("file", help="Path to tab-separated user file")
    parser.add_argument(
        "--delimiter", default="\t",
        help="Field delimiter (default: tab)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        count = import_users(args.file, delimiter=args.delimiter)
        logger.info("Imported %d users from %s", count, args.file)

    return 0


if __name__ == "__main__":
    sys.exit(main())
