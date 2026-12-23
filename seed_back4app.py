import json
import os
from datetime import datetime, timedelta, timezone
import requests
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


APP_ID = os.environ["B4A_APP_ID"]
REST_KEY = os.environ["B4A_REST_KEY"]
BASE_URL = "https://" + "parseapi." + "back4app.com"

HEADERS = {
    "X-Parse-Application-Id": APP_ID,
    "X-Parse-REST-API-Key": REST_KEY,
    "X-Parse-Master-Key": os.environ["B4A_MASTER_KEY"],
    "Content-Type": "application/json",
}

session = requests.Session()
retry = Retry(
    total=5,
    backoff_factor=1.0,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["POST", "GET"],
)
session.mount("https://", HTTPAdapter(max_retries=retry))

# Локальное время Владивостока (UTC+10), чтобы ночные часы 18:00-06:00 совпали с MySQL
LOCAL_TZ = timezone(timedelta(hours=10))


def ptr(class_name: str, object_id: str) -> dict:
    return {"__type": "Pointer", "className": class_name, "objectId": object_id}


def to_parse_date(dt_str: str) -> dict:
    dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=LOCAL_TZ)
    utc_iso = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return {"__type": "Date", "iso": utc_iso}


def create_object(class_name: str, payload: dict) -> str:
    url = f"{BASE_URL}/classes/{class_name}"
    for attempt in range(5):
        try:
            resp = session.post(url, headers=HEADERS, json=payload, timeout=25)
            if resp.status_code not in (200, 201):
                raise RuntimeError(
                    f"Ошибка создания {class_name}: {resp.status_code} {resp.text}"
                )
            return resp.json()["objectId"]
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(1.5 * (attempt + 1))


# def create_object(class_name: str, payload: dict) -> str:
#     resp = requests.post(
#         f"{BASE_URL}/classes/{class_name}",
#         headers=HEADERS,
#         json=payload,
#         timeout=20,
#     )
#     if resp.status_code not in (200, 201):
#         raise RuntimeError(f"Ошибка создания {class_name}: {resp.status_code} {resp.text}")
#     return resp.json()["objectId"]


def send_batch(requests_list: list) -> None:
    url = f"{BASE_URL}/batch"
    
    normalized = [
        {**req, "path": req["path"].removeprefix("/parse")}
        for req in requests_list
    ]
    for i in range(0, len(normalized), 50):
        chunk = normalized[i : i + 50]
        for attempt in range(5):
            try:
                resp = session.post(
                    url,
                    headers=HEADERS,
                    json={"requests": chunk},
                    timeout=30,
                )
                if resp.status_code not in (200, 201):
                    raise RuntimeError(
                        f"Ошибка batch-вставки (с {i}): {resp.status_code} {resp.text}"
                    )
                for item in resp.json():
                    if "error" in item:
                        raise RuntimeError(f"Ошибка элемента batch: {item['error']}")
                break
            except requests.RequestException:
                if attempt == 4:
                    raise
                time.sleep(1.5 * (attempt + 1))



def main():
    with open("seed_data.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    role_ids = {
        r["id"]: create_object("RoleItem", {"sqlId": r["id"], "name": r["name"]})
        for r in data["roles"]
    }
    user_ids = {
        u["id"]: create_object(
            "AppUser",
            {"sqlId": u["id"], "username": u["username"], "email": u["email"]},
        )
        for u in data["users"]
    }
    home_ids = {
        h["id"]: create_object(
            "Home",
            {"sqlId": h["id"], "name": h["name"], "address": h["address"]},
        )
        for h in data["homes"]
    }
    for hm in data["home_members"]:
        create_object(
            "HomeMember",
            {
                "user": ptr("AppUser", user_ids[hm["user_id"]]),
                "home": ptr("Home", home_ids[hm["home_id"]]),
                "role": ptr("RoleItem", role_ids[hm["role_id"]]),
            },
        )
    room_ids = {
        rm["id"]: create_object(
            "Room",
            {
                "sqlId": rm["id"],
                "home": ptr("Home", home_ids[rm["home_id"]]),
                "name": rm["name"],
            },
        )
        for rm in data["rooms"]
    }
    type_ids = {
        dt["id"]: create_object("DeviceType", {"sqlId": dt["id"], "name": dt["name"]})
        for dt in data["device_types"]
    }
    device_ids = {
        d["id"]: create_object(
            "Device",
            {
                "sqlId": d["id"],
                "room": ptr("Room", room_ids[d["room_id"]]),
                "deviceType": ptr("DeviceType", type_ids[d["type_id"]]),
                "minRole": ptr("RoleItem", role_ids[d["min_role_id"]]),
                "name": d["name"],
                "isOnline": bool(d["is_online"]),
            },
        )
        for d in data["devices"]
    }
    for dp in data["device_parameters"]:
        create_object(
            "DeviceParameter",
            {
                "sqlId": dp["id"],
                "device": ptr("Device", device_ids[dp["device_id"]]),
                "paramName": dp["param_name"],
                "paramValue": str(dp["param_value"]),
            },
        )
    for sc in data["scenarios"]:
        create_object(
            "Scenario",
            {
                "sqlId": sc["id"],
                "home": ptr("Home", home_ids[sc["home_id"]]),
                "name": sc["name"],
                "triggerDevice": ptr("Device", device_ids[sc["trigger_device_id"]]),
                "conditionExpr": sc["condition_expr"],
                "targetDevice": ptr("Device", device_ids[sc["target_device_id"]]),
                "actionCmd": sc["action_cmd"],
                "isActive": bool(sc["is_active"]),
            },
        )

    event_batch = [
        {
            "method": "POST",
            "path": "/parse/classes/Event",
            "body": {
                "sqlId": ev["id"],
                "device": ptr("Device", device_ids[ev["device_id"]]),
                "eventType": ev["event_type"],
                "eventValue": str(ev["event_value"]),
                "occurredAt": to_parse_date(ev["created_at"]),
            },
        }
        for ev in data["events"]
    ]
    send_batch(event_batch)
    print(f"Готово! Загружены все справочники, устройства и {len(event_batch)} событий.")


if __name__ == "__main__":
    main()
