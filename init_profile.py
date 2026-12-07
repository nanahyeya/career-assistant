import json
from pathlib import Path

from profile_service import (
    save_user_profile,
    get_user_profile
)

BASE_DIR = Path(__file__).resolve().parent

profile = json.loads(
    (BASE_DIR / "profile.json").read_text(
        encoding="utf-8"
    )
)

print("[프로필 저장 테스트]")

result = save_user_profile(profile)
print(result)

print("\n[프로필 조회 테스트]")

result = get_user_profile()

assert result["status"] == "success"
assert result["profile"] == profile

print("프로필 조회 성공")
print("원본 데이터와 조회 데이터 일치")

print("\n[중복 등록 방지 테스트]")

result = save_user_profile(profile)

assert result["status"] == "updated"

print(result)
print("기존 프로필 업데이트 성공")
