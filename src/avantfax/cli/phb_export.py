import argparse
import logging
import sys

from avantfax.extensions import db
from avantfax.models.address_book import AddressBook, AddressBookFax

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("phb_export")


def export_phb() -> list[str]:
    lines: list[str] = []
    companies = db.session.query(AddressBook).order_by(AddressBook.company).all()

    for company in companies:
        if not company.company:
            continue
        faxes = (
            db.session.query(AddressBookFax)
            .filter_by(address_book_id=company.id)
            .all()
        )
        for fax in faxes:
            person = fax.to_person or company.company
            faxnum = fax.fax_number
            lines.append(f"{faxnum}|{person}")

    return lines


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export address book to HylaFAX PBOOK format"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file (default: stdout)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        lines = export_phb()
        output = "\n".join(lines)

        if args.output:
            with open(args.output, "w") as f:
                f.write(output)
                f.write("\n")
            logger.info("Exported %d entries to %s", len(lines), args.output)
        else:
            print(output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
