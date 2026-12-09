# Foster for Fur

Foster for Fur is a small website for reporting animals in need, adopting, volunteering, and supporting rescue dogs.

## Run the Python site

Python 3.9 or newer is required. From this directory, run:

```sh
python3 server.py
```

Then open <http://localhost:8000>. The server hosts the static site and handles all form submissions at `/submit`.

## Set up Gmail delivery

The site sends all submissions to `saachig2106@gmail.com` by default. To send them, configure Gmail SMTP once:

1. Turn on 2-Step Verification for the Google account `saachig2106@gmail.com`.
2. Create an App Password in that account's Google Account security settings. Use the 16-character app password, not your normal Gmail password.
3. Copy `.env.example` to `.env` in this folder and replace `SMTP_PASSWORD` with the app password. Keep `.env` private; it is excluded from Git.
4. Stop the server with Control+C, then run `python3 server.py` again.

The `.env.example` file is prefilled for Gmail and the requested inbox. The sender is also set to that Gmail account, so authenticate with that account's App Password. If Google does not offer App Passwords for the account, use an SMTP provider that supplies SMTP credentials and update the SMTP settings.

A form shows success only after Gmail accepts the message. Check the Terminal output if sending fails; the detailed SMTP error appears there. Messages can still be filtered into Spam by the recipient mailbox.
