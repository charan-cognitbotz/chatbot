import io
import json
import urllib.error
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from app.services.email import send_otp_email, send_welcome_email, send_login_notification_email


def _mock_settings(**overrides):
    base = {
        "brevo_api_key": "xkeysib_test_key",
        "brevo_from_email": "verified.sender@gmail.com",
        "brevo_from_name": "CognitChat",
        "otp_expiry_minutes": 10,
        "frontend_url": "https://cognitchat.vercel.app",
        "frontend_origin": "https://cognitchat.vercel.app",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_send_otp_email_brevo_success():
    mock_resp = MagicMock()
    mock_resp.status = 201
    mock_resp.__enter__.return_value = mock_resp

    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", return_value=mock_resp) as mock_open:
        send_otp_email("Student <student@outlook.com>", "482910", "register", name="Alex")
        req = mock_open.call_args[0][0]
        assert req.full_url == "https://api.brevo.com/v3/smtp/email"
        assert req.get_header("Api-key") == "xkeysib_test_key"
        body = json.loads(req.data.decode("utf-8"))
        assert body["sender"] == {"name": "CognitChat", "email": "verified.sender@gmail.com"}
        assert body["to"] == [{"email": "student@outlook.com"}]
        assert body["subject"] == "Verify Your CognitChat Account"
        assert "482910" in body["htmlContent"] and "482910" in body["textContent"]


def test_send_otp_email_missing_config():
    with patch("app.services.email.get_settings", return_value=_mock_settings(brevo_api_key="")):
        with pytest.raises(RuntimeError, match="BREVO_API_KEY"):
            send_otp_email("student@example.com", "482910", "register")


def test_send_otp_email_http_401():
    err_body = io.BytesIO(json.dumps({"message": "Key not found"}).encode("utf-8"))
    http_err = urllib.error.HTTPError("https://api.brevo.com/v3/smtp/email", 401, "Unauthorized", {}, err_body)
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=http_err):
        with pytest.raises(RuntimeError, match="Email service authentication failed"):
            send_otp_email("student@example.com", "482910", "forgot")


def test_send_otp_email_http_403():
    err_body = io.BytesIO(json.dumps({"message": "Sender not verified"}).encode("utf-8"))
    http_err = urllib.error.HTTPError("https://api.brevo.com/v3/smtp/email", 403, "Forbidden", {}, err_body)
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=http_err):
        with pytest.raises(RuntimeError, match="Email delivery rejected by Brevo"):
            send_otp_email("other@yahoo.com", "482910", "register")


def test_send_otp_email_timeout():
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=TimeoutError("timed out")):
        with pytest.raises(RuntimeError, match="Email service timed out"):
            send_otp_email("student@example.com", "482910", "register")


def test_welcome_and_login_emails_brevo():
    mock_resp = MagicMock()
    mock_resp.status = 201
    mock_resp.__enter__.return_value = mock_resp

    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", return_value=mock_resp) as mock_open:
        send_welcome_email("alex@gmail.com", "Alex")
        send_login_notification_email("alex@gmail.com", "Alex", "alex_1", "2026-12-20 05:30:00 PM IST")
        assert mock_open.call_count == 2
