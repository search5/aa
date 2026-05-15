from unittest.mock import patch, MagicMock
from avantfax.auth.plugins import PAMAuth, PWAuth


class TestPAMAuth:
    @patch("avantfax.auth.plugins.importlib.import_module")
    def test_login_success(self, mock_import):
        mock_pam = MagicMock()
        mock_pam_instance = MagicMock()
        mock_pam_instance.authenticate.return_value = True
        mock_pam.pam.return_value = mock_pam_instance
        mock_import.return_value = mock_pam
        auth = PAMAuth()
        assert auth.login("testuser", "password") is True

    @patch("avantfax.auth.plugins.importlib.import_module")
    def test_login_failure(self, mock_import):
        mock_pam = MagicMock()
        mock_pam_instance = MagicMock()
        mock_pam_instance.authenticate.return_value = False
        mock_pam.pam.return_value = mock_pam_instance
        mock_import.return_value = mock_pam
        auth = PAMAuth()
        assert auth.login("testuser", "wrongpass") is False

    @patch("avantfax.auth.plugins.importlib.import_module",
           side_effect=ImportError("No PAM module"))
    def test_pam_not_available(self, mock_import):
        auth = PAMAuth()
        assert auth._pam is None
        assert auth.login("testuser", "password") is False

    @patch("avantfax.auth.plugins.importlib.import_module")
    def test_logging_on_success(self, mock_import, app):
        mock_pam = MagicMock()
        mock_pam_instance = MagicMock()
        mock_pam_instance.authenticate.return_value = True
        mock_pam.pam.return_value = mock_pam_instance
        mock_import.return_value = mock_pam
        with app.app_context():
            from avantfax.extensions import db as _db
            from avantfax.models.syslog import SysLog
            auth = PAMAuth()
            auth.login("testuser", "password")
            log = _db.session.query(SysLog).filter(
                SysLog.log_text.ilike("%testuser%")
            ).first()
            assert log is not None

    @patch("avantfax.auth.plugins.importlib.import_module")
    def test_logging_on_failure(self, mock_import, app):
        mock_pam = MagicMock()
        mock_pam_instance = MagicMock()
        mock_pam_instance.authenticate.return_value = False
        mock_pam.pam.return_value = mock_pam_instance
        mock_import.return_value = mock_pam
        with app.app_context():
            from avantfax.extensions import db as _db
            from avantfax.models.syslog import SysLog
            auth = PAMAuth()
            auth.login("testuser", "wrong")
            log = _db.session.query(SysLog).filter(
                SysLog.log_text.ilike("%testuser%")
            ).first()
            assert log is not None


class TestPWAuth:
    @patch("avantfax.auth.plugins.subprocess.run")
    def test_login_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        auth = PWAuth()
        assert auth.login("testuser", "password") is True

    @patch("avantfax.auth.plugins.subprocess.run")
    def test_login_wrong_credentials(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1)
        auth = PWAuth()
        assert auth.login("testuser", "wrong") is False

    @patch("avantfax.auth.plugins.subprocess.run")
    def test_login_wrong_password(self, mock_run):
        mock_run.return_value = MagicMock(returncode=2)
        auth = PWAuth()
        assert auth.login("testuser", "wrong") is False

    @patch("avantfax.auth.plugins.subprocess.run",
           side_effect=FileNotFoundError)
    def test_pwauth_not_installed(self, mock_run):
        auth = PWAuth()
        assert auth.login("testuser", "password") is False

    @patch("avantfax.auth.plugins.subprocess.run")
    def test_pwauth_called_with_correct_input(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        auth = PWAuth()
        auth.login("testuser", "mypassword")
        args = mock_run.call_args
        assert args is not None
        proc_args = args[0][0]
        assert any("pwauth" in arg for arg in proc_args)
