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

    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN")

    # 1. Be My Agent 배포 환경
    if any([client_id, client_secret, refresh_token]):

        if not all([
            client_id,
            client_secret,
            refresh_token
        ]):
            raise RuntimeError(
                "Google OAuth 환경변수가 누락되었습니다."
            )

        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
            scopes=SCOPES
        )

        creds.refresh(Request())

        return creds

    # 2. 로컬 개발 환경
    if not TOKEN_PATH.exists():
        raise FileNotFoundError(
            "token.json 또는 Google OAuth 환경변수가 필요합니다."
        )

    creds = Credentials.from_authorized_user_file(
        str(TOKEN_PATH),
        SCOPES
    )

    if not creds.valid:

        if not creds.refresh_token:
            raise RuntimeError(
                "Google OAuth 재인증이 필요합니다."
            )

        creds.refresh(Request())

        TOKEN_PATH.write_text(
            creds.to_json(),
            encoding="utf-8"
        )

        os.chmod(TOKEN_PATH, 0o600)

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
