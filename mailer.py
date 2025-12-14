import os
import base64
from email.mime.text import MIMEText

from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request


SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def get_gmail_service():
    """
    Authorize and return Gmail API service.
    Uses client_secret.json and token.json in current folder.
    """
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "client_secret.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def send_change_email(to_email: str, changed_sites: list[str]):
    """
    Send an email with the list of changed sites.
    """
    if not changed_sites:
        # Nothing to send
        return

    service = get_gmail_service()

    subject = "Theater monitor: site changes detected"
    body_lines = ["The following sites have changed:", ""]
    body_lines.extend(f"- {url}" for url in changed_sites)
    body = "\n".join(body_lines)

    message = MIMEText(body)
    message["to"] = to_email
    message["subject"] = subject

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": raw_message},
    ).execute()

    print("✅ Email notification sent!")