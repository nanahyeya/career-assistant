import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent
TOKEN_PATH = BASE_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/calendar.events"
]


def get_credentials():
    if not TOKEN_PATH.exists():
        raise FileNotFoundError(
            "token.json이 없습니다. google_auth.py를 먼저 실행하세요."
        )

    creds = Credentials.from_authorized_user_file(
        str(TOKEN_PATH),
        SCOPES
    )

    if not creds.valid:
        if creds.refresh_token:
            creds.refresh(Request())

            TOKEN_PATH.write_text(
                creds.to_json(),
                encoding="utf-8"
            )
            os.chmod(TOKEN_PATH, 0o600)

        else:
            raise RuntimeError("Google 재인증이 필요합니다.")

    return creds


def get_sheets():
    return build(
        "sheets", "v4",
        credentials=get_credentials()
    )


def get_gmail():
    return build(
        "gmail", "v1",
        credentials=get_credentials()
    )


def get_calendar():
    return build(
        "calendar", "v3",
        credentials=get_credentials()
    )
