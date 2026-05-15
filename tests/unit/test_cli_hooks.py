from unittest.mock import patch, MagicMock
from avantfax.cli.faxrcvd import parse_args as faxrcvd_parse
from avantfax.cli.notify import parse_args as notify_parse
from avantfax.cli.dynconf import parse_args as dynconf_parse


class TestFaxrcvdArgs:
    def test_minimal_args(self):
        args = faxrcvd_parse(["/tmp/fax.tif", "ttyS0", "comm1", ""])
        assert args.tiff_file == "/tmp/fax.tif"
        assert args.device == "ttyS0"
        assert args.comm_id == "comm1"
        assert args.error_msg == ""

    def test_full_args(self):
        args = faxrcvd_parse([
            "/tmp/fax.tif", "ttyS0", "comm1", "",
            "821012345678", "John", "1234",
        ])
        assert args.cid_number == "821012345678"
        assert args.cid_name == "John"
        assert args.did_num == "1234"

    def test_defaults(self):
        args = faxrcvd_parse(["/tmp/f.tif", "ttyS0", "", ""])
        assert args.cid_number is None
        assert args.cid_name is None
        assert args.did_num is None


class TestNotifyArgs:
    def test_minimal_args(self):
        args = notify_parse(["/tmp/qfile", "done"])
        assert args.qfile == "/tmp/qfile"
        assert args.why == "done"

    def test_full_args(self):
        args = notify_parse(["/tmp/qfile", "blocked", "2026-05-15 10:00", "2026-05-15 11:00"])
        assert args.why == "blocked"
        assert args.jobtime == "2026-05-15 10:00"
        assert args.next_try == "2026-05-15 11:00"


class TestDynconfArgs:
    def test_device_and_callid(self):
        args = dynconf_parse(["ttyS0", "821012345678"])
        assert args.device == "ttyS0"
        assert args.call_id == "821012345678"

    def test_empty_callid(self):
        args = dynconf_parse(["ttyS0", ""])
        assert args.call_id == ""


class TestFaxcoverFunction:
    def test_cover_placeholders(self):
        from avantfax.cli.faxcover import replace_placeholders
        result = replace_placeholders(
            "XXXX-to\nXXXX-from\nXXXX-pages\nXXXX-comments\nXXXX-regarding",
            to_name="John", from_name="Alice", pages=3,
            comments="Hello", regarding="Invoice",
        )
        assert "John" in result
        assert "Alice" in result
        assert "3" in result
        assert "Hello" in result
        assert "Invoice" in result

    def test_cover_empty_template(self):
        from avantfax.cli.faxcover import replace_placeholders
        result = replace_placeholders("", to_name="John", from_name="Alice")
        assert result == ""

    def test_cover_unmatched_placeholder(self):
        from avantfax.cli.faxcover import replace_placeholders
        result = replace_placeholders("XXXX-unknown\nkeep this", to_name="John")
        assert "XXXX-unknown" in result
        assert "keep this" in result

    def test_cover_date_placeholder(self):
        from avantfax.cli.faxcover import replace_placeholders
        result = replace_placeholders("XXXX-todays-date", to_name="A", from_name="B")
        from datetime import date
        assert str(date.today().year) in result


class TestDynconfLogic:
    def test_should_reject(self, app):
        with app.app_context():
            from avantfax.models.config import DynConf
            entry = DynConf(device="ttyS0", call_id="12345")
            from avantfax.extensions import db as _db
            _db.session.add(entry)
            _db.session.commit()
        with app.app_context():
            from avantfax.cli.dynconf import should_reject
            result = should_reject("ttyS0", "12345")
            assert result is True

    def test_should_not_reject(self, app):
        with app.app_context():
            from avantfax.cli.dynconf import should_reject
            result = should_reject("ttyS0", "99999")
            assert result is False

    def test_strip_sip(self):
        from avantfax.cli.dynconf import strip_sipinfo
        assert strip_sipinfo("12345@10.0.0.1") == "12345"
        assert strip_sipinfo("12345") == "12345"
        assert strip_sipinfo("") == ""


class TestNotifyStatusClassification:
    def test_done_is_success(self):
        from avantfax.cli.notify import classify_status
        assert classify_status("done") == "success"

    def test_blocked_is_alert(self):
        from avantfax.cli.notify import classify_status
        assert classify_status("blocked") == "alert"

    def test_fatal_statuses(self):
        from avantfax.cli.notify import classify_status
        for status in ["killed", "rejected", "removed", "timedout", "format_failed"]:
            assert classify_status(status) == "fatal"

    def test_unknown_status(self):
        from avantfax.cli.notify import classify_status
        assert classify_status("unknown_reason") == "fatal"
