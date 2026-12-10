import os
import copy
import threading
from pathlib import Path

import httplib2
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_httplib2 import AuthorizedHttp
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent
TOKEN_PATH = BASE_DIR / "token.json"
HTTP_TIMEOUT = 8

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/calendar.events"
]

_CREDENTIAL_LOCK = threading.Lock()
_CACHED_CREDENTIALS = None


class BoundedRequest(Request):
    def __call__(self, url, method="GET", body=None, headers=None, timeout=HTTP_TIMEOUT, **kwargs):
        # Socket/request timeout, not an end-to-end deadline for the entire refresh.
        timeout = min(timeout, HTTP_TIMEOUT) if isinstance(timeout, (int, float)) else HTTP_TIMEOUT
        return super().__call__(url, method=method, body=body, headers=headers, timeout=timeout, **kwargs)


def get_credentials():
    global _CACHED_CREDENTIALS
    if not _CREDENTIAL_LOCK.acquire(timeout=2):
        raise RuntimeError("Google 인증 갱신 처리 중입니다.")
    try:
        if _CACHED_CREDENTIALS is not None and _CACHED_CREDENTIALS.valid:
            # A separate mutable Credentials instance per client.
            return copy.copy(_CACHED_CREDENTIALS)

        client_id = os.getenv("GOOGLE_CLIENT_ID")
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
        refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN")
        deployed = any([client_id, client_secret, refresh_token])

        if deployed:
            if not all([client_id, client_secret, refresh_token]):
                raise RuntimeError("Google OAuth 환경변수가 누락되었습니다.")
            creds = _CACHED_CREDENTIALS or Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=client_id,
                client_secret=client_secret,
                scopes=SCOPES
            )
        else:
            if not TOKEN_PATH.exists():
                raise FileNotFoundError("token.json 또는 Google OAuth 환경변수가 필요합니다.")
            creds = _CACHED_CREDENTIALS or Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

        if not creds.valid:
            if not creds.refresh_token:
                raise RuntimeError("Google OAuth 재인증이 필요합니다.")
            request = BoundedRequest()
            try:
                creds.refresh(request)
            finally:
                request.session.close()
            if not deployed:
                TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
                os.chmod(TOKEN_PATH, 0o600)

        _CACHED_CREDENTIALS = creds
        return copy.copy(creds)
    finally:
        _CREDENTIAL_LOCK.release()


def _build_service(name, version):
    # httplib2.Http is not thread-safe: never share it across requests.
    http = AuthorizedHttp(get_credentials(), http=httplib2.Http(timeout=HTTP_TIMEOUT))
    return build(name, version, http=http, cache_discovery=False, static_discovery=True)


def get_sheets():
    return _build_service("sheets", "v4")


def get_gmail():
    return _build_service("gmail", "v1")


def get_calendar():
    return _build_service("calendar", "v3")
