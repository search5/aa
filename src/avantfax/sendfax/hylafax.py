import subprocess
from avantfax.config import Config


ALLOWED_EXTENSIONS = {".tiff", ".tif", ".pdf", ".ps"}


def is_allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return f".{ext}" in ALLOWED_EXTENSIONS


def sendfax_command(
    file_path: str,
    destination: str,
    cover_id: int | None = None,
    modem: str | None = None,
) -> tuple[int, str, str]:
    cmd = [
        "sendfax",
        "-n",
        "-d", destination,
    ]

    if cover_id:
        cmd.extend(["-c", str(cover_id)])
    if modem:
        cmd.extend(["-m", modem])

    cmd.append(file_path)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return result.returncode, result.stdout, result.stderr
    except FileNotFoundError:
        return 1, "", "sendfax command not found"
    except subprocess.TimeoutExpired:
        return 1, "", "sendfax command timed out"
