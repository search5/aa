from unittest.mock import patch, MagicMock
from subprocess import TimeoutExpired
from avantfax.sendfax.hylafax import is_allowed_file, sendfax_command


@patch("avantfax.sendfax.hylafax.subprocess.run")
class TestSendfaxCommand:
    def test_success(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout="Job 123", stderr=""
        )
        code, stdout, stderr = sendfax_command("/tmp/fax.tiff", "+1234567890")
        assert code == 0
        assert stdout == "Job 123"

    def test_with_cover_and_modem(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0, stdout="Job 124", stderr=""
        )
        code, stdout, stderr = sendfax_command(
            "/tmp/fax.tiff", "+1234567890", cover_id=1, modem="ttyS0"
        )
        assert code == 0

    def test_failure(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="No modem"
        )
        code, stdout, stderr = sendfax_command("/tmp/fax.tiff", "+1234567890")
        assert code == 1
        assert "No modem" in stderr

    def test_command_not_found(self, mock_run):
        mock_run.side_effect = FileNotFoundError
        code, stdout, stderr = sendfax_command("/tmp/fax.tiff", "+1234567890")
        assert code == 1
        assert "not found" in stderr

    def test_timeout(self, mock_run):
        mock_run.side_effect = TimeoutExpired("sendfax", 60)
        code, stdout, stderr = sendfax_command("/tmp/fax.tiff", "+1234567890")
        assert code == 1
        assert "timed out" in stderr


class TestIsAllowedFile:
    def test_allowed_tiff(self):
        assert is_allowed_file("test.tiff") is True

    def test_allowed_tif(self):
        assert is_allowed_file("test.tif") is True

    def test_allowed_pdf(self):
        assert is_allowed_file("test.pdf") is True

    def test_allowed_ps(self):
        assert is_allowed_file("test.ps") is True

    def test_not_allowed_exe(self):
        assert is_allowed_file("test.exe") is False

    def test_not_allowed_no_extension(self):
        assert is_allowed_file("test") is False

    def test_case_insensitive(self):
        assert is_allowed_file("test.TIFF") is True
        assert is_allowed_file("test.PDF") is True
