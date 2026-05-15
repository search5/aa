import argparse
import logging
import sys

from avantfax.extensions import db
from avantfax.models.config import DynConf

logger = logging.getLogger("dynconf")


def strip_sipinfo(call_id: str) -> str:
    if "@" in call_id:
        return call_id.split("@")[0]
    return call_id


def should_reject(device: str, call_id: str) -> bool:
    entry = (
        db.session.query(DynConf)
        .filter(
            ((DynConf.device == device) | (DynConf.device.is_(None)) | (DynConf.device == "")),
            DynConf.call_id == call_id,
        )
        .first()
    )
    return entry is not None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HylaFAX DynamicConfig hook — call rejection (blacklist)"
    )
    parser.add_argument("device", help="Modem device name")
    parser.add_argument("call_id", help="Caller ID number (CallID1)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")

    with app.app_context():
        from avantfax.models.syslog import SysLog

        clean_cid = strip_sipinfo(args.call_id) if args.call_id else "EMPTY CALLID"

        logger.info("Checking CallID %s on device %s", clean_cid, args.device)
        db.session.add(SysLog(log_text=f"dynconf> checking {clean_cid} on {args.device}"))
        db.session.commit()

        if should_reject(args.device, clean_cid):
            logger.info("Rejecting %s on device %s", clean_cid, args.device)
            db.session.add(SysLog(log_text=f"dynconf> rejecting {clean_cid} on {args.device}"))
            db.session.commit()
            print("RejectCall: true")
            return 0

    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    sys.exit(main())
