from unittest.mock import patch, MagicMock, mock_open
from avantfax.cli.avantfaxcron import parse_args as cron_parse
from avantfax.cli.import_users import parse_args as users_parse
from avantfax.cli.import_archive import parse_args as arch_parse
from avantfax.cli.import_blacklist import parse_args as bl_parse
from avantfax.cli.ocr_import import parse_args as ocr_parse
from avantfax.cli.create_thumbnails import parse_args as thumb_parse
from avantfax.cli.reroute import parse_args as reroute_parse
from avantfax.cli.phb_export import parse_args as phb_parse


class TestAvantfaxCronArgs:
    def test_inbox_flag(self):
        args = cron_parse(["-i", "30"])
        assert args.inbox == 30
        assert args.archive is None
        assert args.tmp is None

    def test_all_flags(self):
        args = cron_parse(["-i", "30", "-d", "90", "-t", "7"])
        assert args.inbox == 30
        assert args.archive == 90
        assert args.tmp == 7

    def test_custom_tmp_dir(self):
        args = cron_parse(["-t", "7", "--tmp-dir", "/custom/tmp"])
        assert args.tmp == 7
        assert args.tmp_dir == "/custom/tmp"


class TestImportUsersArgs:
    def test_file_arg(self):
        args = users_parse(["users.txt"])
        assert args.file == "users.txt"
        assert args.delimiter == "\t"

    def test_custom_delimiter(self):
        args = users_parse(["users.csv", "--delimiter", ","])
        assert args.delimiter == ","


class TestImportArchiveArgs:
    def test_directory_arg(self):
        args = arch_parse(["/path/to/faxes"])
        assert args.directory == "/path/to/faxes"
        assert args.ext == ".tiff"

    def test_outbox_flag(self):
        args = arch_parse(["/path", "--outbox"])
        assert args.inbox is False


class TestImportBlacklistArgs:
    def test_file_arg(self):
        args = bl_parse(["blacklist.txt"])
        assert args.file == "blacklist.txt"

    def test_with_device(self):
        args = bl_parse(["blacklist.txt", "--device", "ttyS0"])
        assert args.device == "ttyS0"


class TestOcrImportArgs:
    def test_limit(self):
        args = ocr_parse(["--limit", "10"])
        assert args.limit == 10

    def test_default_tesseract(self):
        args = ocr_parse([])
        assert args.tesseract == "tesseract"


class TestThumbnailArgs:
    def test_limit(self):
        args = thumb_parse(["--limit", "5"])
        assert args.limit == 5

    def test_default_thumb_dir(self):
        args = thumb_parse([])
        assert "thumbnails" in args.thumb_dir


class TestRerouteArgs:
    def test_modem_contact(self):
        args = reroute_parse(["--modem", "ttyS0", "admin@test.com"])
        assert args.modem == "ttyS0"
        assert args.contact == "admin@test.com"

    def test_did_contact(self):
        args = reroute_parse(["--did", "1234", "admin@test.com"])
        assert args.did == "1234"

    def test_mutually_exclusive(self):
        import pytest
        with pytest.raises(SystemExit):
            reroute_parse([])


class TestPhbExportArgs:
    def test_output_file(self):
        args = phb_parse(["-o", "phonebook.txt"])
        assert args.output == "phonebook.txt"
