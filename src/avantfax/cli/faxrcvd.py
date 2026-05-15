import argparse
import logging
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from avantfax.config import Config
from avantfax.extensions import db

logger = logging.getLogger("faxrcvd")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HylaFAX received fax hook — process inbound faxes"
    )
    parser.add_argument("tiff_file", help="Path to received TIFF file")
    parser.add_argument("device", help="Modem device name (e.g. ttyS0)")
    parser.add_argument("comm_id", help="Communication ID")
    parser.add_argument("error_msg", help="Error message (empty if success)")
    parser.add_argument("cid_number", nargs="?", default=None, help="Caller ID number")
    parser.add_argument("cid_name", nargs="?", default=None, help="Caller ID name")
    parser.add_argument("did_num", nargs="?", default=None, help="DID/DTMF number")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")

    with app.app_context():
        from avantfax.models.fax import Fax
        from avantfax.models.address_book import AddressBook, AddressBookFax
        from avantfax.models.modem import Modem
        from avantfax.models.routing import DIDRoute
        from avantfax.models.syslog import SysLog
        from avantfax.mail.mailer import send_fax_notification

        tiff_path = args.tiff_file
        if not os.path.isfile(tiff_path):
            logger.error("TIFF file not found: %s", tiff_path)
            db.session.add(SysLog(log_text=f"faxrcvd> TIFF not found: {tiff_path}"))
            db.session.commit()
            return 1

        pages = 1
        modem_dev = args.device
        orig_fax_num = args.cid_number or ""
        did_num = args.did_num or ""

        fax = Fax(
            fax_path=os.path.abspath(tiff_path),
            pages=pages,
            modem_dev=modem_dev,
            orig_fax_num=orig_fax_num,
            is_inbox=True,
        )
        db.session.add(fax)
        db.session.commit()

        logger.info("Inbound fax %d recorded from %s on %s", fax.id, orig_fax_num, modem_dev)
        db.session.add(SysLog(log_text=f"faxrcvd> Fax #{fax.id} received from {orig_fax_num}"))
        db.session.commit()

        if orig_fax_num:
            clean_num = orig_fax_num.lstrip("+")
            company = db.session.query(AddressBook).filter(
                AddressBook.company.ilike(f"%{clean_num}%")
            ).first()
            if company:
                fax.company_id = company.id
                db.session.commit()

        contact_email = None
        modem = db.session.query(Modem).filter_by(device=modem_dev).first()
        if modem and modem.contact:
            contact_email = modem.contact

        if did_num:
            route = db.session.query(DIDRoute).filter_by(route_code=did_num).first()
            if route and route.contact:
                contact_email = route.contact

        if contact_email:
            send_fax_notification(
                to_email=contact_email,
                fax_number=orig_fax_num,
                pages=pages,
                fax_path=tiff_path,
            )

    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    sys.exit(main())
