# Foster for Fur

Foster for Fur is a small website for reporting animals in need, adopting, volunteering, and supporting rescue dogs.

## Run the Python site

Python 3.9 or newer is required. From this directory, run:

```sh
python3 server.py
```

Then open <http://localhost:8000>. The server hosts the static site and handles all form submissions at `/submit`.

## Receive form submissions at your email

Configure your own SMTP account and inbox in a local `.env` file. The checked-in `.env.example` is a template; replace every placeholder before starting the server.

For Gmail:

1. Choose the Gmail account you want the site to send mail from. Enable 2-Step Verification and create an App Password in that account's Google Account security settings. Use the App Password, not your normal Gmail password.
2. Copy `.env.example` to `.env` in this folder.
3. In `.env`, set `SMTP_USERNAME` to your Gmail address, `SMTP_PASSWORD` to its App Password, and `FOSTER_FROM_EMAIL` to that same Gmail address.
4. Set `FOSTER_TO_EMAIL` to the inbox where you want to receive form submissions. This can be a different address from the sender.
5. Keep `.env` private; it is excluded from Git. Restart the server after changing it.

Example (replace these values with your own):

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USE_SSL=true
SMTP_USERNAME=your-sender@gmail.com
SMTP_PASSWORD=your-16-character-app-password
FOSTER_FROM_EMAIL=your-sender@gmail.com
FOSTER_TO_EMAIL=your-inbox@example.com
```

For another email provider, use the SMTP host, port, encryption mode, username, and password supplied by that provider. The sender address must be allowed by your SMTP account. A form shows success only after the SMTP server accepts the message. If sending fails, check the server's Terminal output for the SMTP error. Messages may be filtered into Spam by the recipient mailbox.
