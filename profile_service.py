import json

from sheets_service import (
    read_rows,
    upsert_row,
    now_kst
)


def save_user_profile(
    profile: dict,
    user_id: str = "default_user"
):
    record = {
        "user_id": user_id,
        "profile_json": json.dumps(
            profile,
            ensure_ascii=False
        ),
        "updated_at": now_kst()
    }

    result = upsert_row(
        "UserProfile",
        "user_id",
        record
    )

    return {
        **result,
        "user_id": user_id
    }


def get_user_profile(
    user_id: str = "default_user"
):
    rows = read_rows("UserProfile")

    for row in rows:
        if row["user_id"] == user_id:
            return {
                "status": "success",
                "user_id": user_id,
                "profile": json.loads(
                    row["profile_json"]
                ),
                "updated_at": row["updated_at"]
            }

    return {
        "status": "not_found",
        "user_id": user_id
    }
