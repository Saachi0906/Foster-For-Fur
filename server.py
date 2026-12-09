#!/usr/bin/env python3
"""Small static web server and SMTP form handler for Foster for Fur."""
from email.message import EmailMessage
from html import escape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import os
import smtplib
import ssl

ROOT = Path(__file__).resolve().parent


def load_local_settings():
    """Load optional KEY=value settings from .env without a third-party package."""
    settings_file = ROOT / ".env"
    if not settings_file.exists():
        return
    for line in settings_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)


load_local_settings()
PORT = int(os.getenv("PORT", "8000"))
RECIPIENT = os.getenv("FOSTER_TO_EMAIL", "")
FROM_EMAIL = os.getenv("FOSTER_FROM_EMAIL", os.getenv("SMTP_USERNAME", ""))
SUBJECTS = {
    "rescue": "New animal rescue report", "adoption": "New adoption inquiry",
    "volunteer": "New volunteer inquiry", "general": "New general inquiry",
    "sponsor": "New sponsorship inquiry",
}
CONFIRMATIONS = {
    "rescue": ("Rescue report sent", "Thank you for helping an animal in need. We’ll review the report and contact you."),
    "adoption": ("Adoption inquiry sent", "Thank you for your interest in adoption. Our team will contact you."),
    "volunteer": ("Volunteer inquiry sent", "Thank you for offering to help. Our team will contact you."),
    "general": ("Message sent", "Thank you for contacting Foster for Fur. Our team will get back to you."),
    "sponsor": ("Sponsorship inquiry sent", "Thank you for supporting rescued animals. Our team will contact you."),
}


def result_page(status, title, message):
    return (status, f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | Foster for Fur</title><link rel="stylesheet" href="/styles.css"><main class="form-result"><h1>{escape(title)}</h1><p>{escape(message)}</p><p><a href="/index.html#contact">Back to Foster for Fur</a></p></main></html>""")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)
    def is_public_file(self):
        path = Path(self.translate_path(self.path)).resolve()

        try:
            relative = path.relative_to(ROOT)
        except ValueError:
            return False

        if any(part.startswith(".") for part in relative.parts):
            return False

        if path == ROOT:
            return True

        if not path.is_file():
            return False

        return path.suffix.lower() in {
            ".html", ".css", ".js",
            ".png", ".jpg", ".jpeg",
            ".gif", ".webp", ".svg",
            ".ico", ".avif", ".woff", ".woff2"
        }

    def do_GET(self):
        if not self.is_public_file():
            self.send_error(403)
            return

        super().do_GET()

    def do_HEAD(self):
        if not self.is_public_file():
            self.send_error(403)
            return

        super().do_HEAD()

    def list_directory(self, path):
        self.send_error(403)
        return None
    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 20000:
            self.respond(*result_page(400, "Invalid submission", "Please review the form and try again."))
            return
        form = {key: values[0].strip() for key, values in parse_qs(self.rfile.read(length).decode("utf-8", "replace"), keep_blank_values=True).items()}
        if form.get("website"):
            self.respond(*result_page(200, "Thank you", "Your message has been received."))
            return

        kind = form.get("inquiry_type", "rescue")
        name, email = form.get("name", ""), form.get("email", "")
        phone, details = form.get("phone", ""), form.get("details", "")
        if kind not in SUBJECTS or not name or len(name) > 100 or len(email) > 254 or "@" not in email or len(phone) > 30 or len(details) > 5000:
            self.respond(*result_page(400, "Please check your message", "Some information is missing or invalid. Go back and review the form."))
            return
        extra = []
        if kind == "rescue":
            if not form.get("animal") or not form.get("location"):
                self.respond(*result_page(400, "Please check your report", "Add the animal and location details, then try again.")); return
            extra = [f"Animal: {form['animal']}", f"Location: {form['location']}"]
        elif kind == "adoption":
            if not form.get("animal"):
                self.respond(*result_page(400, "Please check your inquiry", "Choose which dog you are interested in, then try again.")); return
            extra = [f"Interested in: {form['animal']}"]
        elif kind == "volunteer":
            if not form.get("availability"):
                self.respond(*result_page(400, "Please check your inquiry", "Add your availability, then try again.")); return
            extra = [f"Availability: {form['availability']}"]
        elif kind == "general":
            if not form.get("topic"):
                self.respond(*result_page(400, "Please check your message", "Add a topic, then try again.")); return
            extra = [f"Topic: {form['topic']}"]
        elif kind == "sponsor":
            if not form.get("support"):
                self.respond(*result_page(400, "Please check your inquiry", "Choose how you would like to sponsor, then try again.")); return
            extra = [f"Sponsorship: {form['support']}"]

        if not RECIPIENT or not FROM_EMAIL or not os.getenv("SMTP_USERNAME") or not os.getenv("SMTP_PASSWORD"):
            self.log_error("Email is not configured (set FOSTER_TO_EMAIL, SMTP_USERNAME, and SMTP_PASSWORD in .env)")
            self.respond(*result_page(503, "Email is not configured yet", "We could not send your message right now. Please try again later."))
            return
        message = EmailMessage()
        message["Subject"] = SUBJECTS[kind]
        message["From"] = FROM_EMAIL
        message["To"] = RECIPIENT
        message["Reply-To"] = email
        message.set_content("\n".join([f"A new {kind} message was submitted through Foster for Fur.", "", f"Name: {name}", f"Email: {email}", f"Phone: {phone or 'Not provided'}", *extra, "", "Details:", details or "Not provided"]))
        try:
            host = os.getenv("SMTP_HOST", "smtp.gmail.com")
            port = int(os.getenv("SMTP_PORT", "465"))
            username, password = os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"]
            if os.getenv("SMTP_USE_SSL", "true").lower() == "true":
                with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=20) as smtp:
                    if username: smtp.login(username, password)
                    smtp.send_message(message)
            else:
                with smtplib.SMTP(host, port, timeout=20) as smtp:
                    smtp.ehlo(); smtp.starttls(context=ssl.create_default_context()); smtp.ehlo()
                    if username: smtp.login(username, password)
                    smtp.send_message(message)
        except (OSError, ValueError, smtplib.SMTPException) as exc:
            self.log_error("SMTP delivery failed: %s", exc)
            self.respond(*result_page(503, "Message could not be sent", "Our email service is temporarily unavailable. Please try again later."))
            return
        self.respond(*result_page(200, *CONFIRMATIONS[kind]))

    def respond(self, status, html):
        payload = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    print(f"Foster for Fur running at http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
