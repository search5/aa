import argparse
import logging
import os
import sys
from datetime import datetime

from avantfax.extensions import db

logger = logging.getLogger("notify")

FATAL_REASONS = {
    "format_failed", "no_formatter", "poll_no_document",
    "killed", "rejected", "removed", "timedout",
    "poll_rejected", "poll_failed",
}
ALERT_REASONS = {"blocked", "requeued"}


def classify_status(why: str) -> str:
    if why == "done":
        return "success"
    if why in ALERT_REASONS:
        return "alert"
    return "fatal"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HylaFAX notify hook — fax delivery notifications"
    )
    parser.add_argument("qfile", help="Path to HylaFAX queue file")
    parser.add_argument("why", help="Reason string (done/blocked/killed/etc)")
    parser.add_argument("jobtime", nargs="?", default="", help="Job timestamp")
    parser.add_argument("next_try", nargs="?", default="", help="Next retry time")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")

    with app.app_context():
        from avantfax.models.syslog import SysLog
        from avantfax.mail.mailer import send_email

        status = classify_status(args.why)
        job_id = os.path.basename(args.qfile).replace(".q", "") if args.qfile else "unknown"

        log_msg = f"notify> job {job_id}: {args.why} ({status})"
        logger.info(log_msg)
        db.session.add(SysLog(log_text=log_msg))
        db.session.commit()

        if status == "fatal":
            send_email(
                to=Config.MAIL_FROM,
                subject=f"Fax {status}: job {job_id}",
                body=f"Fax job {job_id} status: {args.why}\nTime: {args.jobtime}",
            )

    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    sys.exit(main())
