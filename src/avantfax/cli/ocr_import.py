import argparse
import logging
import subprocess
import sys
import tempfile

from avantfax.extensions import db
from avantfax.models.fax import Fax

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("ocr_import")


def ocr_fax(fax_path: str, tesseract_cmd: str = "tesseract") -> str:
    try:
        with tempfile.NamedTemporaryFile(suffix=".txt") as tmp:
            result = subprocess.run(
                [tesseract_cmd, fax_path, tmp.name.replace(".txt", "")],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode != 0:
                logger.warning("OCR failed for %s: %s", fax_path, result.stderr)
                return ""
            output_file = tmp.name
            if os.path.exists(output_file):
                with open(output_file) as f:
                    return f.read().strip()
    except FileNotFoundError:
        logger.error("tesseract not found. Install tesseract-ocr.")
        return ""
    except subprocess.TimeoutExpired:
        logger.warning("OCR timed out for %s", fax_path)
        return ""
    return ""


def process_all(limit: int | None = None, tesseract_cmd: str = "tesseract") -> int:
    query = db.session.query(Fax).filter(
        (Fax.fax_content.is_(None)) | (Fax.fax_content == "")
    )
    if limit:
        query = query.limit(limit)

    faxes = query.all()
    count = 0

    for fax in faxes:
        text = ocr_fax(fax.fax_path, tesseract_cmd)
        if text:
            fax.fax_content = text
            count += 1
            logger.info("OCR completed for fax %d", fax.id)
        else:
            fax.fax_content = ""
        db.session.commit()

    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run OCR on faxes without extracted text"
    )
    parser.add_argument(
        "--limit", type=int,
        help="Maximum number of faxes to process",
    )
    parser.add_argument(
        "--tesseract", default="tesseract",
        help="Path to tesseract executable (default: tesseract)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    import os

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        count = process_all(limit=args.limit, tesseract_cmd=args.tesseract)
        logger.info("OCR completed for %d faxes", count)

    return 0


if __name__ == "__main__":
    main()
