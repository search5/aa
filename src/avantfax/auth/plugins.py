import importlib
import logging
import subprocess
from abc import ABC, abstractmethod

from avantfax.models.syslog import SysLog
from avantfax.extensions import db

logger = logging.getLogger(__name__)


class AuthPlugin(ABC):
    @abstractmethod
    def login(self, username: str, password: str) -> bool: ...


class PAMAuth(AuthPlugin):
    def __init__(self) -> None:
        self._pam = None
        try:
            pam_module = importlib.import_module("pam")
            self._pam = pam_module.pam()
        except ImportError:
            logger.warning("PAM module not available, PAM auth disabled")

    def login(self, username: str, password: str) -> bool:
        if self._pam is None:
            return False
        try:
            result = self._pam.authenticate(username, password)
            self._log(username, result)
            return result
        except Exception as e:
            logger.error("PAM auth error: %s", e)
            return False

    def _log(self, username: str, success: bool) -> None:
        try:
            status = "success" if success else "failure"
            db.session.add(SysLog(
                log_text=f"PAM auth {status} for user {username}"
            ))
            db.session.commit()
        except Exception:
            pass


class PWAuth(AuthPlugin):
    PWAUTH_PATH = "/usr/local/bin/pwauth"

    def login(self, username: str, password: str) -> bool:
        try:
            result = subprocess.run(
                [self.PWAUTH_PATH],
                input=f"{username}\n{password}\n",
                capture_output=True,
                text=True,
                timeout=10,
            )
            success = result.returncode == 0
            self._log(username, success, result.returncode)
            return success
        except FileNotFoundError:
            logger.error("pwauth binary not found at %s", self.PWAUTH_PATH)
            return False
        except subprocess.TimeoutExpired:
            logger.error("pwauth timed out for user %s", username)
            return False

    def _log(self, username: str, success: bool, returncode: int) -> None:
        try:
            status = f"success (code={returncode})" if success else f"failure (code={returncode})"
            db.session.add(SysLog(
                log_text=f"pwauth auth {status} for user {username}"
            ))
            db.session.commit()
        except Exception:
            pass
