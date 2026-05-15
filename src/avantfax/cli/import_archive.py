import argparse
import logging
import os
import sys

from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.address_book import AddressBook, AddressBookFax

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("import_archive")


def scan_directory(directory: str, ext: str = ".tiff") -> list[str]:
    files = []
    for entry in os.listdir(directory):
        path = os.path.join(directory, entry)
        if os.path.isfile(path) and entry.lower().endswith(ext):
            files.append(path)
    return sorted(files)


def import_faxes(
    directory: str,
    ext: str = ".tiff",
    company: str | None = None,
    is_inbox: bool = True,
) -> int:
    files = scan_directory(directory, ext)
    count = 0

    company_id = None
    if company:
        ab = db.session.query(AddressBook).filter_by(company=company).first()
        if not ab:
            ab = AddressBook(company=company)
            db.session.add(ab)
            db.session.commit()
        company_id = ab.id

    for filepath in files:
        filename = os.path.basename(filepath)
        existing = db.session.query(Fax).filter_by(fax_path=filepath).first()
        if existing:
            logger.debug("Skipping existing fax: %s", filename)
            continue

        fax = Fax(
            fax_path=filepath,
            pages=1,
            is_inbox=is_inbox,
            company_id=company_id,
        )
        db.session.add(fax)
        count += 1

    db.session.commit()
    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import fax files from a directory into the archive"
    )
    parser.add_argument("directory", help="Directory containing fax files")
    parser.add_argument(
        "--ext", default=".tiff",
        help="File extension to scan (default: .tiff)",
    )
    parser.add_argument(
        "--company", help="Assign all faxes to this company",
    )
    parser.add_argument(
        "--inbox", action="store_true", default=True,
        help="Import as inbox faxes (default)",
    )
    parser.add_argument(
        "--outbox", action="store_false", dest="inbox",
        help="Import as outbox faxes",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not os.path.isdir(args.directory):
        logger.error("Directory not found: %s", args.directory)
        return 1

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        count = import_faxes(
            args.directory,
            ext=args.ext,
            company=args.company,
            is_inbox=args.inbox,
        )
        logger.info("Imported %d faxes from %s", count, args.directory)

    return 0


if __name__ == "__main__":
    sys.exit(main())
