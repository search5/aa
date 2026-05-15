import argparse
import logging
import os
import sys
from PIL import Image

from avantfax.extensions import db
from avantfax.models.fax import Fax

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("create_thumbnails")


def make_thumbnail(fax_path: str, thumb_dir: str, size: tuple[int, int] = (200, 260)) -> str | None:
    if not os.path.isfile(fax_path):
        logger.warning("File not found: %s", fax_path)
        return None

    os.makedirs(thumb_dir, exist_ok=True)
    basename = os.path.splitext(os.path.basename(fax_path))[0]
    thumb_path = os.path.join(thumb_dir, f"{basename}_thumb.png")

    if os.path.exists(thumb_path):
        return thumb_path

    try:
        img = Image.open(fax_path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        img.save(thumb_path, "PNG")
        return thumb_path
    except Exception as e:
        logger.error("Failed to create thumbnail for %s: %s", fax_path, e)
        return None


def process_all(thumb_dir: str, limit: int | None = None) -> int:
    query = db.session.query(Fax).order_by(Fax.id.desc())
    if limit:
        query = query.limit(limit)

    faxes = query.all()
    count = 0

    for fax in faxes:
        if make_thumbnail(fax.fax_path, thumb_dir):
            count += 1
            logger.info("Thumbnail created for fax %d", fax.id)

    return count


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create/regenerate fax thumbnail images"
    )
    parser.add_argument(
        "--thumb-dir", default="/var/spool/avantfax/thumbnails",
        help="Thumbnail output directory",
    )
    parser.add_argument(
        "--limit", type=int,
        help="Maximum number of faxes to process",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from avantfax.app import create_app
    app = create_app("production")
    with app.app_context():
        count = process_all(thumb_dir=args.thumb_dir, limit=args.limit)
        logger.info("Created %d thumbnails in %s", count, args.thumb_dir)

    return 0


if __name__ == "__main__":
    sys.exit(main())
