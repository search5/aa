import argparse
import logging
import re
import sys
from datetime import date

logger = logging.getLogger("faxcover")

PLACEHOLDER_RE = re.compile(r"XXXX-([a-zA-Z0-9_-]+)")


def replace_placeholders(
    template: str,
    to_name: str = "",
    from_name: str = "",
    pages: int = 0,
    comments: str = "",
    regarding: str = "",
    to_company: str = "",
    to_location: str = "",
    to_voice_number: str = "",
    from_company: str = "",
    from_location: str = "",
    from_voice_number: str = "",
    from_fax_number: str = "",
    page_size: str = "",
) -> str:
    today = date.today().strftime("%Y-%m-%d")
    values = {
        "to": to_name,
        "from": from_name,
        "pages": str(pages),
        "comments": comments,
        "regarding": regarding,
        "to-company": to_company,
        "to-location": to_location,
        "to-voice-number": to_voice_number,
        "from-company": from_company,
        "from-location": from_location,
        "from-voice-number": from_voice_number,
        "from-fax-number": from_fax_number,
        "todays-date": today,
        "page-count": str(pages),
        "pageSize": page_size,
    }

    def replacer(match: re.Match) -> str:
        key = match.group(1)
        return values.get(key, match.group(0))

    return PLACEHOLDER_RE.sub(replacer, template)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AvantFAX cover page generator (HylaFAX faxcover replacement)"
    )
    parser.add_argument("-f", required=True, help="Sender name (from)")
    parser.add_argument("-n", required=True, help="Destination fax number")
    parser.add_argument("-t", default="", help="Recipient name (to)")
    parser.add_argument("-c", default="", help="Comments")
    parser.add_argument("-p", type=int, default=0, help="Page count")
    parser.add_argument("-r", default="", help="Regarding/Re")
    parser.add_argument("-l", default="", help="Recipient location")
    parser.add_argument("-x", default="", help="Recipient company")
    parser.add_argument("-v", default="", help="Recipient voice number")
    parser.add_argument("-C", default="", help="Cover page template file (.ps)")
    parser.add_argument("-L", default="", help="Sender location")
    parser.add_argument("-X", default="", help="Sender company")
    parser.add_argument("-N", default="", help="Sender fax number")
    parser.add_argument("-V", default="", help="Sender voice number")
    parser.add_argument("-s", default="", help="Page size")
    parser.add_argument("-D", default="", help="Date format (ignored, uses XXXX-todays-date)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    template = ""
    if args.C:
        try:
            with open(args.C) as f:
                template = f.read()
        except FileNotFoundError:
            logger.error("Template file not found: %s", args.C)
            return 1

    result = replace_placeholders(
        template,
        to_name=args.t,
        from_name=args.f,
        pages=args.p,
        comments=args.c,
        regarding=args.r,
        to_location=args.l,
        to_company=args.x,
        to_voice_number=args.v,
        from_location=args.L,
        from_company=args.X,
        from_fax_number=args.N,
        from_voice_number=args.V,
        page_size=args.s,
    )

    print(result)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    sys.exit(main())
