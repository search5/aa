import argparse
import logging
import sys

from avantfax.extensions import db
from avantfax.models.config import DynConf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("import_blacklist")


def import_blacklist(filepath: str, device: str | None = None) -> int:
    count = 0
    with open(filepath) as f:
        for line in f:
            call_id = line.strip()
            if not call_id or call_id.startswith("#"):
                continue

            existing = db.session.query(DynConf).filter_by(
                device=device, call_id=call_id
            ).first()
            if existing:
                continue

            entry = DynConf(device=device, call_id=call_id)
            db.session.add(entry)
            count += 1

    db.session.commit()
    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import blacklist (call blocking) rules from a text file"
    )
    parser.add_argument("file", help="Text file with one CallID per line")
    parser.add_argument(
        "--device", help="Restrict blacklist to a specific modem device",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        count = import_blacklist(args.file, device=args.device)
        logger.info("Imported %d blacklist entries from %s", count, args.file)

    return 0


if __name__ == "__main__":
    sys.exit(main())
