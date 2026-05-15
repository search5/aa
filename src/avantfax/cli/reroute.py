import argparse
import logging
import sys

from avantfax.extensions import db
from avantfax.models.modem import Modem
from avantfax.models.routing import DIDRoute

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("reroute")


def set_modem_contact(device: str, contact: str) -> bool:
    modem = db.session.query(Modem).filter_by(device=device).first()
    if modem is None:
        logger.error("Modem not found: %s", device)
        return False
    modem.contact = contact
    db.session.commit()
    logger.info("Modem %s contact set to %s", device, contact)
    return True


def set_did_contact(route_code: str, contact: str) -> bool:
    route = db.session.query(DIDRoute).filter_by(route_code=route_code).first()
    if route is None:
        logger.error("DID route not found: %s", route_code)
        return False
    route.contact = contact
    db.session.commit()
    logger.info("DID route %s contact set to %s", route_code, contact)
    return True


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Change fax-to-email destination for a modem or DID route"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--modem", metavar="DEVICE",
        help="Modem device name (e.g. ttyS0)",
    )
    group.add_argument(
        "--did", metavar="ROUTE_CODE",
        help="DID route code (e.g. 1234)",
    )
    parser.add_argument(
        "contact", help="New contact email address",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        if args.modem:
            ok = set_modem_contact(args.modem, args.contact)
        elif args.did:
            ok = set_did_contact(args.did, args.contact)
        else:
            ok = False

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
