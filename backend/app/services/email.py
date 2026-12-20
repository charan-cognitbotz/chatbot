from datetime import datetime, timezone, timedelta
from email.utils import parseaddr
import html
import json
import logging
import urllib.error
import urllib.request
from ..core.config import get_settings

log = logging.getLogger(__name__)


def _send_resend_email(*, to: str, subject: str, html_body: str, text_body: str, required: bool = True) -> None:
    s = get_settings()
    api_key = (s.resend_api_key or "").strip()
    from_email = (s.resend_from_email or "").strip()
    if not api_key or not from_email:
        if required:
            raise RuntimeError("Email service is not configured. Set RESEND_API_KEY and RESEND_FROM_EMAIL.")
        return

    recipient = (parseaddr(to)[1] or to).strip()
    payload = json.dumps({
        "from": from_email,
        "to": [recipient],
        "subject": subject,
        "html": html_body,
        "text": text_body,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "CognitChat/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status >= 400:
                raise RuntimeError(f"Resend email delivery failed (HTTP {resp.status}).")
        log.info("Email sent via Resend subject=%r", subject)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            err = json.loads(exc.read().decode("utf-8"))
            detail = err.get("message", "")
        except Exception:
            pass
        log.error("Resend API error status=%s subject=%r: %s", exc.code, subject, detail or exc.reason)
        if exc.code == 401:
            raise RuntimeError("Email service authentication failed. Check RESEND_API_KEY.") from exc
        if exc.code == 403:
            low = detail.lower()
            if "testing emails" in low or "own email" in low or "verify a domain" in low:
                raise RuntimeError(
                    "Resend testing mode only allows sending to your Resend account email. "
                    "Verify a custom domain in Resend to send to other recipients."
                ) from exc
            raise RuntimeError(f"Email delivery forbidden (Resend HTTP 403): {detail}" if detail else "Email delivery forbidden (Resend HTTP 403).") from exc
        raise RuntimeError(f"Email delivery failed (Resend HTTP {exc.code}): {detail}" if detail else f"Email delivery failed (Resend HTTP {exc.code}).") from exc
    except TimeoutError as exc:
        log.error("Resend HTTP request timed out subject=%r", subject)
        raise RuntimeError("Email service timed out while contacting Resend API.") from exc
    except urllib.error.URLError as exc:
        log.error("Resend network error subject=%r: %s", subject, exc.reason)
        raise RuntimeError("Unable to reach email service. Please try again.") from exc


_TEMPLATE_CONFIG = {
    "register": {
        "subject": "Verify Your CognitChat Account",
        "purpose_label": "Account Registration",
        "intro": (
            "Thank you for signing up for CognitChat. Use the verification code "
            "below to verify your email address and complete your account registration."
        ),
    },
    "forgot": {
        "subject": "CognitChat Password Reset Verification",
        "purpose_label": "Password Reset",
        "intro": (
            "We received a request to reset the password for your CognitChat account. "
            "Use the verification code below to confirm your identity and set a new password."
        ),
    },
    "resend": {
        "subject": "Your New CognitChat Verification Code",
        "purpose_label": "Verification Code Resend",
        "intro": (
            "You requested a new verification code for your CognitChat account. "
            "Use the updated code below to continue your verification."
        ),
    },
}


def _build_otp_html(
    *,
    greeting_name: str,
    otp: str,
    expiry_minutes: int,
    purpose_label: str,
    intro: str,
    current_year: int,
) -> str:
    safe_name = html.escape(greeting_name)
    safe_otp = html.escape(otp)
    safe_purpose = html.escape(purpose_label)
    safe_intro = html.escape(intro)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CognitChat Verification</title>
</head>
<body style="margin:0;padding:0;background-color:#0b1120;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0f172a;-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#0b1120;width:100%;margin:0;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;background-color:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #1e293b;">
          <!-- Header -->
          <tr>
            <td style="background-color:#0f172a;background-image:linear-gradient(135deg,#0f172a 0%,#1e3a8a 100%);padding:28px 28px 24px 28px;text-align:left;border-bottom:3px solid #3b82f6;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td>
                    <div style="display:inline-block;background-color:#1d4ed8;color:#ffffff;font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;padding:4px 10px;border-radius:999px;margin-bottom:10px;">
                      Powered by Cognitbotz
                    </div>
                    <div style="font-size:24px;font-weight:800;color:#ffffff;letter-spacing:-0.3px;line-height:1.2;">
                      Cognit<span style="color:#60a5fa;">Chat</span>
                    </div>
                    <div style="font-size:13px;color:#cbd5e1;margin-top:4px;letter-spacing:0.2px;">
                      Ask Anything. Understand Everything.
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Main Section -->
          <tr>
            <td style="padding:32px 28px 24px 28px;background-color:#ffffff;">
              <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.8px;color:#2563eb;margin-bottom:8px;">
                {safe_purpose}
              </div>
              <h1 style="margin:0 0 16px 0;font-size:22px;font-weight:700;color:#0f172a;line-height:1.3;">
                Verify Your Email Address
              </h1>
              <p style="margin:0 0 14px 0;font-size:15px;line-height:1.6;color:#334155;">
                Hi {safe_name},
              </p>
              <p style="margin:0 0 24px 0;font-size:15px;line-height:1.6;color:#334155;">
                {safe_intro}
              </p>

              <!-- Dedicated Verification Box -->
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 22px 0;">
                <tr>
                  <td align="center" style="background-color:#f8fafc;border:1px solid #cbd5e1;border-radius:12px;padding:22px 16px;">
                    <div style="font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:1px;color:#64748b;margin-bottom:10px;">
                      Your Verification Code
                    </div>
                    <div style="font-family:'Courier New',Courier,monospace;font-size:34px;font-weight:800;letter-spacing:8px;color:#0f172a;line-height:1.2;">
                      {safe_otp}
                    </div>
                    <div style="font-size:13px;color:#475569;margin-top:12px;">
                      This code expires in <strong style="color:#0f172a;">{expiry_minutes} minutes</strong>.
                    </div>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 8px 0;font-size:14px;line-height:1.6;color:#334155;">
                Enter this verification code in the <strong>CognitChat</strong> application to continue.
              </p>
            </td>
          </tr>

          <!-- Security Section -->
          <tr>
            <td style="padding:0 28px 28px 28px;background-color:#ffffff;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#eff6ff;border-left:4px solid #2563eb;border-radius:8px;">
                <tr>
                  <td style="padding:14px 16px;">
                    <div style="font-size:13px;font-weight:700;color:#1e3a8a;margin-bottom:4px;">
                      Security Notice
                    </div>
                    <div style="font-size:13px;line-height:1.5;color:#1e40af;">
                      Never share this OTP with anyone. CognitChat will never ask you for your verification code outside the application. If you did not request this verification, you can safely ignore this email.
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="background-color:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 28px;text-align:center;">
              <div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:4px;">
                CognitChat &middot; Powered by Cognitbotz
              </div>
              <div style="font-size:12px;line-height:1.5;color:#64748b;">
                This is an automated email notification. Please do not reply directly to this message.
              </div>
              <div style="font-size:12px;line-height:1.5;color:#64748b;margin-top:4px;">
                Need help? Contact us at <a href="mailto:support@cognitbotz.com" style="color:#2563eb;text-decoration:none;">support@cognitbotz.com</a>
              </div>
              <div style="font-size:11px;color:#94a3b8;margin-top:10px;">
                &copy; {current_year} CognitChat · Powered by Cognitbotz. All rights reserved.
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_otp_email(
    recipient: str,
    otp: str,
    purpose: str,
    name: str | None = None,
    is_resend: bool = False,
) -> None:
    s = get_settings()
    template_key = "resend" if is_resend else ("register" if purpose == "register" else "forgot")
    template = _TEMPLATE_CONFIG[template_key]
    greeting_name = (name or "").strip() or "there"
    current_year = datetime.now(timezone.utc).year

    plain_text = (
        f"CognitChat - Ask Anything. Understand Everything.\n"
        f"Powered by Cognitbotz\n"
        f"Verify Your Email Address\n\n"
        f"Hi {greeting_name},\n\n"
        f"{template['intro']}\n\n"
        f"Your verification code: {otp}\n"
        f"This code expires in {s.otp_expiry_minutes} minutes.\n\n"
        f"Enter this code in the CognitChat application to continue.\n\n"
        f"Security Notice: Never share your OTP with anyone. If you did not request "
        f"this verification, you can safely ignore this email.\n\n"
        f"---\n"
        f"CognitChat | Powered by Cognitbotz | Support: support@cognitbotz.com\n"
        f"© {current_year} CognitChat. All rights reserved."
    )

    html_body = _build_otp_html(
        greeting_name=greeting_name,
        otp=otp,
        expiry_minutes=s.otp_expiry_minutes,
        purpose_label=template["purpose_label"],
        intro=template["intro"],
        current_year=current_year,
    )

    _send_resend_email(
        to=recipient,
        subject=template["subject"],
        html_body=html_body,
        text_body=plain_text,
        required=True,
    )



def send_welcome_email(recipient: str, name: str | None = None) -> None:
    s = get_settings()

    greeting_name = html.escape((name or "").strip() or "there")
    login_url = html.escape((s.frontend_url or s.frontend_origin).rstrip("/"))
    current_year = datetime.now(timezone.utc).year

    plain_text = (
        f"Welcome to CognitChat. Your Account Is Ready!\n"
        f"Powered by Cognitbotz\n\n"
        f"Hi {(name or '').strip() or 'there'},\n\n"
        f"Your CognitChat account has been successfully created and verified.\n\n"
        f"CognitChat is your intelligent AI assistant for:\n"
        f"- Normal AI chat for everyday study and research\n"
        f"- PDF uploads and multi-document analysis\n"
        f"- Smart document summaries\n"
        f"- Document-based answers with page-level citations\n\n"
        f"Log in to CognitChat: {(s.frontend_url or s.frontend_origin).rstrip('/')}\n\n"
        f"Need help? Contact us at support@cognitbotz.com\n"
        f"© {current_year} CognitChat · Powered by Cognitbotz. All rights reserved."
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Welcome to CognitChat</title>
</head>
<body style="margin:0;padding:0;background-color:#0b1120;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0f172a;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#0b1120;width:100%;margin:0;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;background-color:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #1e293b;">
          <tr>
            <td style="background-color:#0f172a;background-image:linear-gradient(135deg,#0f172a 0%,#1e3a8a 60%,#4c1d95 100%);padding:28px;text-align:left;border-bottom:3px solid #3b82f6;">
              <div style="display:inline-block;background-color:#1d4ed8;color:#ffffff;font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;padding:4px 10px;border-radius:999px;margin-bottom:10px;">
                Powered by Cognitbotz
              </div>
              <div style="font-size:24px;font-weight:800;color:#ffffff;line-height:1.2;">
                Cognit<span style="color:#60a5fa;">Chat</span>
              </div>
              <div style="font-size:13px;color:#cbd5e1;margin-top:4px;">
                Ask Anything. Understand Everything.
              </div>
            </td>
          </tr>
          <tr>
            <td style="padding:32px 28px 24px 28px;background-color:#ffffff;">
              <h1 style="margin:0 0 14px 0;font-size:22px;font-weight:700;color:#0f172a;">
                Welcome to CognitChat. Your Account Is Ready!
              </h1>
              <p style="margin:0 0 14px 0;font-size:15px;line-height:1.6;color:#334155;">
                Hi {greeting_name},
              </p>
              <p style="margin:0 0 18px 0;font-size:15px;line-height:1.6;color:#334155;">
                Your CognitChat account has been verified and is ready to use. Start chatting with AI or upload your PDFs for instant, grounded answers.
              </p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;margin:0 0 24px 0;">
                <tr>
                  <td style="padding:16px 18px;font-size:14px;line-height:1.7;color:#334155;">
                    <strong style="color:#0f172a;">What you can do with CognitChat:</strong><br/>
                    &bull; Normal AI conversations for everyday study and research<br/>
                    &bull; PDF uploads and document analysis<br/>
                    &bull; Multiple PDF question answering<br/>
                    &bull; Document summaries and explanations<br/>
                    &bull; Personal chat history
                  </td>
                </tr>
              </table>
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 16px 0;">
                <tr>
                  <td align="center" style="border-radius:10px;background-color:#2563eb;background-image:linear-gradient(135deg,#2563eb,#6366f1);">
                    <a href="{login_url}" style="display:inline-block;padding:13px 26px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none;border-radius:10px;">
                      Login to CognitChat
                    </a>
                  </td>
                </tr>
              </table>
              <p style="margin:0;font-size:13px;color:#64748b;">
                Application URL: <a href="{login_url}" style="color:#2563eb;text-decoration:none;">{login_url}</a>
              </p>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 28px;text-align:center;">
              <div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:4px;">
                CognitChat &middot; Powered by Cognitbotz
              </div>
              <div style="font-size:12px;line-height:1.5;color:#64748b;">
                Need help? Contact us at <a href="mailto:support@cognitbotz.com" style="color:#2563eb;text-decoration:none;">support@cognitbotz.com</a>
              </div>
              <div style="font-size:11px;color:#94a3b8;margin-top:10px;">
                &copy; {current_year} CognitChat · Powered by Cognitbotz. All rights reserved.
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    _send_resend_email(
        to=recipient,
        subject="Welcome to CognitChat. Your Account Is Ready!",
        html_body=html_body,
        text_body=plain_text,
        required=False,
    )



def send_login_notification_email(
    recipient: str,
    name: str | None = None,
    username: str | None = None,
    login_time: str | None = None,
) -> None:

    greeting_name = html.escape((name or "").strip() or "there")
    safe_username = html.escape((username or "").strip() or recipient)
    ist = timezone(timedelta(hours=5, minutes=30))
    safe_time = html.escape((login_time or "").strip() or datetime.now(ist).strftime("%Y-%m-%d %I:%M:%S %p IST"))
    current_year = datetime.now(timezone.utc).year

    plain_text = (
        f"New Login to Your CognitChat Account\n"
        f"Powered by Cognitbotz\n\n"
        f"Hi {(name or '').strip() or 'there'},\n\n"
        f"A successful login to your CognitChat account was just detected.\n\n"
        f"Account username: {(username or '').strip() or recipient}\n"
        f"Login date & time: {(login_time or '').strip() or datetime.now(ist).strftime('%Y-%m-%d %I:%M:%S %p IST')}\n\n"
        f"If this was you, no further action is needed.\n"
        f"If you did not perform this login, please contact CognitChat support immediately at support@cognitbotz.com.\n\n"
        f"---\n"
        f"CognitChat | Powered by Cognitbotz | Support: support@cognitbotz.com\n"
        f"© {current_year} CognitChat. All rights reserved."
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>New Login to Your CognitChat Account</title>
</head>
<body style="margin:0;padding:0;background-color:#0b1120;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0f172a;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#0b1120;width:100%;margin:0;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;width:100%;background-color:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #1e293b;">
          <tr>
            <td style="background-color:#0f172a;background-image:linear-gradient(135deg,#0f172a 0%,#1e3a8a 60%,#4c1d95 100%);padding:28px;text-align:left;border-bottom:3px solid #3b82f6;">
              <div style="display:inline-block;background-color:#1d4ed8;color:#ffffff;font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;padding:4px 10px;border-radius:999px;margin-bottom:10px;">
                Powered by Cognitbotz
              </div>
              <div style="font-size:24px;font-weight:800;color:#ffffff;line-height:1.2;">
                Cognit<span style="color:#60a5fa;">Chat</span>
              </div>
              <div style="font-size:13px;color:#cbd5e1;margin-top:4px;">
                Ask Anything. Understand Everything.
              </div>
            </td>
          </tr>
          <tr>
            <td style="padding:32px 28px 24px 28px;background-color:#ffffff;">
              <h1 style="margin:0 0 14px 0;font-size:22px;font-weight:700;color:#0f172a;">
                New Login to Your CognitChat Account
              </h1>
              <p style="margin:0 0 14px 0;font-size:15px;line-height:1.6;color:#334155;">
                Hi {greeting_name},
              </p>
              <p style="margin:0 0 18px 0;font-size:15px;line-height:1.6;color:#334155;">
                We noticed a successful login to your CognitChat account. Here are the details:
              </p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#f8fafc;border:1px solid #cbd5e1;border-radius:12px;margin:0 0 22px 0;">
                <tr>
                  <td style="padding:16px 18px;font-size:14px;line-height:1.7;color:#334155;">
                    <strong style="color:#0f172a;">Account username:</strong> {safe_username}<br/>
                    <strong style="color:#0f172a;">Login date &amp; time:</strong> {safe_time}
                  </td>
                </tr>
              </table>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#eff6ff;border-left:4px solid #2563eb;border-radius:8px;">
                <tr>
                  <td style="padding:14px 16px;">
                    <div style="font-size:13px;font-weight:700;color:#1e3a8a;margin-bottom:4px;">
                      Security Notice
                    </div>
                    <div style="font-size:13px;line-height:1.5;color:#1e40af;">
                      If this was you, no action is needed. If you did not perform this login, please contact CognitChat support immediately at <a href="mailto:support@cognitbotz.com" style="color:#1d4ed8;text-decoration:underline;">support@cognitbotz.com</a>.
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 28px;text-align:center;">
              <div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:4px;">
                CognitChat &middot; Powered by Cognitbotz
              </div>
              <div style="font-size:12px;line-height:1.5;color:#64748b;">
                Support: <a href="mailto:support@cognitbotz.com" style="color:#2563eb;text-decoration:none;">support@cognitbotz.com</a>
              </div>
              <div style="font-size:11px;color:#94a3b8;margin-top:10px;">
                &copy; {current_year} CognitChat · Powered by Cognitbotz. All rights reserved.
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    _send_resend_email(
        to=recipient,
        subject="New Login to Your CognitChat Account",
        html_body=html_body,
        text_body=plain_text,
        required=False,
    )
