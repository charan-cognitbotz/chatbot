import io
import json
import urllib.error
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from app.services.email import send_otp_email, send_welcome_email, send_login_notification_email


def _mock_settings(**overrides):
    base = {
        "resend_api_key": "re_test_key",
        "resend_from_email": "CognitChat <noreply@cognitchat.com>",
        "otp_expiry_minutes": 10,
        "frontend_url": "https://cognitchat.vercel.app",
        "frontend_origin": "https://cognitchat.vercel.app",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_send_otp_email_resend_success():
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp

    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", return_value=mock_resp) as mock_open:
        send_otp_email("student@example.com", "482910", "register", name="Alex")
        req = mock_open.call_args[0][0]
        assert req.full_url == "https://api.resend.com/emails"
        assert req.get_header("Authorization") == "Bearer re_test_key"
        body = json.loads(req.data.decode("utf-8"))
        assert body["to"] == ["student@example.com"]
        assert body["subject"] == "Verify Your CognitChat Account"
        assert "482910" in body["html"] and "482910" in body["text"]


def test_send_otp_email_missing_config():
    with patch("app.services.email.get_settings", return_value=_mock_settings(resend_api_key="")):
        with pytest.raises(RuntimeError, match="RESEND_API_KEY"):
            send_otp_email("student@example.com", "482910", "register")


def test_send_otp_email_http_error():
    err_body = io.BytesIO(json.dumps({"message": "Invalid API key"}).encode("utf-8"))
    http_err = urllib.error.HTTPError("https://api.resend.com/emails", 401, "Unauthorized", {}, err_body)
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=http_err):
        with pytest.raises(RuntimeError, match="Email service authentication failed"):
            send_otp_email("student@example.com", "482910", "forgot")


def test_welcome_and_login_emails_resend():
    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp

    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", return_value=mock_resp) as mock_open:
        send_welcome_email("alex@example.com", "Alex")
        send_login_notification_email("alex@example.com", "Alex", "alex_1", "2026-12-20 04:20:00 PM IST")
        assert mock_open.call_count == 2



def test_send_otp_email_timeout():
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=TimeoutError("timed out")):
        with pytest.raises(RuntimeError, match="Email service timed out"):
            send_otp_email("student@example.com", "482910", "register")



def test_send_otp_email_resend_testing_restriction_403():
    err_body = io.BytesIO(
        json.dumps({
            "message": "You can only send testing emails to your own email address (owner@example.com). To send emails to other recipients, please verify a domain at resend.com/domains."
        }).encode("utf-8")
    )
    http_err = urllib.error.HTTPError("https://api.resend.com/emails", 403, "Forbidden", {}, err_body)
    with patch("app.services.email.get_settings", return_value=_mock_settings()), \
         patch("app.services.email.urllib.request.urlopen", side_effect=http_err):
        with pytest.raises(RuntimeError, match="Resend testing mode only allows sending"):
            send_otp_email("other@example.com", "482910", "register")
