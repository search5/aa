from datetime import datetime
from avantfax.extensions import db
from avantfax.models.syslog import SysLog


class TestSysLogModel:
    def test_create_syslog(self, app):
        with app.app_context():
            log = SysLog(log_text="Test log entry")
            db.session.add(log)
            db.session.commit()
            assert log.id is not None

    def test_syslog_with_date(self, app):
        with app.app_context():
            log = SysLog(log_text="Log with date")
            db.session.add(log)
            db.session.commit()
            assert log.log_date is not None
