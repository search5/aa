import argparse
import logging
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone

from avantfax.extensions import db
from avantfax.models.fax import Fax

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("avantfaxcron")


def prune_inbox(days: int) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    count = (
        db.session.query(Fax)
        .filter(Fax.is_inbox == True, Fax.last_mod_date < cutoff)
        .delete(synchronize_session=False)
    )
    db.session.commit()
    return count


def prune_archive(days: int) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    count = (
        db.session.query(Fax)
        .filter(Fax.is_inbox == False, Fax.last_mod_date < cutoff)
        .delete(synchronize_session=False)
    )
    db.session.commit()
    return count


def clean_tmp(days: int, tmp_dir: str = "/tmp/avantfax") -> int:
    cutoff = datetime.now().timestamp() - (days * 86400)
    count = 0
    if not os.path.isdir(tmp_dir):
        logger.warning("Temp directory %s does not exist", tmp_dir)
        return 0
    for entry in os.listdir(tmp_dir):
        path = os.path.join(tmp_dir, entry)
        if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
            os.remove(path)
            count += 1
    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AvantFAX maintenance cron job"
    )
    parser.add_argument(
        "-i", "--inbox", type=int, metavar="DAYS",
        help="Prune inbox faxes older than DAYS",
    )
    parser.add_argument(
        "-d", "--archive", type=int, metavar="DAYS",
        help="Prune archive faxes older than DAYS",
    )
    parser.add_argument(
        "-t", "--tmp", type=int, metavar="DAYS",
        help="Clean temp files older than DAYS",
    )
    parser.add_argument(
        "--tmp-dir", default="/tmp/avantfax",
        help="Temp directory path (default: /tmp/avantfax)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        if args.inbox:
            count = prune_inbox(args.inbox)
            logger.info("Pruned %d inbox faxes older than %d days", count, args.inbox)

        if args.archive:
            count = prune_archive(args.archive)
            logger.info("Pruned %d archive faxes older than %d days", count, args.archive)

        if args.tmp:
            count = clean_tmp(args.tmp, args.tmp_dir)
            logger.info("Cleaned %d temp files older than %d days", count, args.tmp)

    return 0


if __name__ == "__main__":
    sys.exit(main())
