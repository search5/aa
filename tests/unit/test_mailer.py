from unittest.mock import patch, MagicMock
from avantfax.mail.mailer import send_email, send_fax_notification


class TestSendEmail:
    @patch("avantfax.mail.mailer.smtplib.SMTP")
    def test_send_email_success(self, mock_smtp):
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server

        result = send_email(
            to="recipient@test.com",
            subject="Test Subject",
            body="Test body content",
        )

        assert result is True
        mock_server.sendmail.assert_called_once()

    @patch("avantfax.mail.mailer.smtplib.SMTP")
    def test_send_email_with_tls(self, mock_smtp):
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server

        with patch("avantfax.mail.mailer.Config.MAIL_USE_TLS", True):
            result = send_email(
                to="recipient@test.com",
                subject="Test",
                body="Test",
            )

        assert result is True
        mock_server.starttls.assert_called_once()

    @patch("avantfax.mail.mailer.smtplib.SMTP")
    def test_send_email_with_auth(self, mock_smtp):
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server

        with patch("avantfax.mail.mailer.Config.MAIL_USERNAME", "user"):
            with patch("avantfax.mail.mailer.Config.MAIL_PASSWORD", "pass"):
                result = send_email(
                    to="recipient@test.com",
                    subject="Test",
                    body="Test",
                )

        assert result is True
        mock_server.login.assert_called_once_with("user", "pass")

    @patch("avantfax.mail.mailer.smtplib.SMTP", side_effect=Exception("SMTP Error"))
    def test_send_email_failure(self, mock_smtp):
        result = send_email(
            to="recipient@test.com",
            subject="Test",
            body="Test",
        )

        assert result is False


class TestSendFaxNotification:
    @patch("avantfax.mail.mailer.send_email")
    def test_fax_notification(self, mock_send):
        mock_send.return_value = True

        result = send_fax_notification(
            to_email="user@test.com",
            fax_number="+1234567890",
            pages=3,
            fax_path="/tmp/fax.tiff",
        )

        assert result is True
        mock_send.assert_called_once()
        kwargs = mock_send.call_args.kwargs
        assert "New Fax Received" in kwargs.get("subject", "")
        body = kwargs.get("body", "")
        assert "+1234567890" in body
        assert "3" in body

    @patch("avantfax.mail.mailer.send_email")
    def test_fax_notification_without_email(self, mock_send):
        result = send_fax_notification(
            to_email="",
            fax_number="+1234567890",
            pages=2,
            fax_path="/tmp/fax.tiff",
        )

        assert result is False
        mock_send.assert_not_called()
