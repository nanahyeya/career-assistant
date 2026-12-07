import os
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/calendar.events"
]

# 1. Google OAuth 인증
flow = InstalledAppFlow.from_client_secrets_file(
    str(CREDENTIALS_PATH),
    SCOPES
)

creds = flow.run_local_server(
    port=0,
    access_type="offline",
    prompt="consent"
)

# 2. 인증 토큰 저장
TOKEN_PATH.write_text(
    creds.to_json(),
    encoding="utf-8"
)

os.chmod(TOKEN_PATH, 0o600)

print("\n[Google OAuth 인증 완료]")
print("Access Token 발급:", bool(creds.token))
print("Refresh Token 발급:", bool(creds.refresh_token))

# 3. Gmail API 연결 테스트
gmail = build("gmail", "v1", credentials=creds)
gmail.users().getProfile(userId="me").execute()

print("Gmail API 연결 성공")

# 4. Calendar API 연결 테스트
calendar = build("calendar", "v3", credentials=creds)
calendar.events().list(
    calendarId="primary",
    maxResults=1
).execute()

print("Calendar API 연결 성공")

# 5. Google Sheets API 클라이언트 초기화
sheets = build("sheets", "v4", credentials=creds)

print("Google Sheets API 초기화 성공")
print("\n인증 토큰 저장 완료: token.json")
