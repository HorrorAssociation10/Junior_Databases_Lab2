import json
import random
from datetime import datetime, timedelta
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "1magine@passw0rd",
    "database": "smart_house_db",
    "charset": "utf8mb4",
}

def seed_database():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Очищаем таблицы перед свежей генерацией
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    tables = [
        "events", "scenarios", "device_parameters", "devices",
        "device_types", "rooms", "home_members", "homes", "users", "roles"
    ]
    for tbl in tables:
        cursor.execute(f"TRUNCATE TABLE {tbl};")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    # Структура для сохранения эталонного датасета в JSON (пригодится для Back4app!)
    dataset = {
        "roles": [
            {"id": 1, "name": "Владелец"},
            {"id": 2, "name": "Резидент"},
            {"id": 3, "name": "Гость"},
        ],
        "users": [
            {"id": 1, "username": "alex_owner", "email": "alex@smarthome.ru"},
            {"id": 2, "username": "maria_res", "email": "maria@smarthome.ru"},
            {"id": 3, "username": "ivan_guest", "email": "ivan@smarthome.ru"},
            {"id": 4, "username": "dmitry_host", "email": "dmitry@smarthome.ru"},
        ],
        "homes": [
            {"id": 1, "name": "Городская квартира", "address": "ул. Ленина, д. 15, кв. 42"},
            {"id": 2, "name": "Загородный коттедж", "address": "пос. Сосновый Бор, уч. 7"},
        ],
        "home_members": [
            {"user_id": 1, "home_id": 1, "role_id": 1},  # Алекс - Владелец квартиры
            {"user_id": 2, "home_id": 1, "role_id": 2},  # Мария - Резидент квартиры
            {"user_id": 3, "home_id": 1, "role_id": 3},  # Иван - Гость в квартире
            {"user_id": 4, "home_id": 2, "role_id": 1},  # Дмитрий - Владелец коттеджа
            {"user_id": 1, "home_id": 2, "role_id": 3},  # Алекс - Гость в коттедже
        ],
        "rooms": [
            {"id": 1, "home_id": 1, "name": "Прихожая"},
            {"id": 2, "home_id": 1, "name": "Гостиная"},
            {"id": 3, "home_id": 1, "name": "Спальня"},
            {"id": 4, "home_id": 1, "name": "Кухня"},
            {"id": 5, "home_id": 2, "name": "Терраса"},
            {"id": 6, "home_id": 2, "name": "Котельная"},
        ],
        "device_types": [
            {"id": 1, "name": "Умная лампа"},
            {"id": 2, "name": "Датчик движения"},
            {"id": 3, "name": "Датчик климата"},
            {"id": 4, "name": "Умная розетка"},
            {"id": 5, "name": "Умный замок"},
        ],
        "devices": [
            # Квартира (home_id=1)
            {"id": 1, "room_id": 1, "type_id": 5, "min_role_id": 1, "name": "Входной замок Aqara", "is_online": True},
            {"id": 2, "room_id": 1, "type_id": 2, "min_role_id": 2, "name": "Датчик движения Прихожая", "is_online": True},
            {"id": 3, "room_id": 1, "type_id": 1, "min_role_id": 3, "name": "Свет в прихожей", "is_online": True},
            {"id": 4, "room_id": 2, "type_id": 1, "min_role_id": 3, "name": "Люстра Гостиная", "is_online": True},
            {"id": 5, "room_id": 2, "type_id": 3, "min_role_id": 3, "name": "Термометр Гостиная", "is_online": True},
            {"id": 6, "room_id": 3, "type_id": 1, "min_role_id": 2, "name": "Ночник Спальня", "is_online": True},
            {"id": 7, "room_id": 4, "type_id": 4, "min_role_id": 2, "name": "Розетка Кофемашина", "is_online": True},
            {"id": 8, "room_id": 4, "type_id": 3, "min_role_id": 3, "name": "Датчик влажности Кухня", "is_online": False},
            # Коттедж (home_id=2)
            {"id": 9, "room_id": 5, "type_id": 1, "min_role_id": 3, "name": "Гирлянда Терраса", "is_online": True},
            {"id": 10, "room_id": 6, "type_id": 3, "min_role_id": 1, "name": "Датчик температуры Котёл", "is_online": True},
            {"id": 11, "room_id": 6, "type_id": 4, "min_role_id": 1, "name": "Насос отопления", "is_online": True},
        ],
        "device_parameters": [
            {"id": 1, "device_id": 1, "param_name": "lock_state", "param_value": "locked"},
            {"id": 2, "device_id": 3, "param_name": "power", "param_value": "off"},
            {"id": 3, "device_id": 3, "param_name": "brightness", "param_value": "80"},
            {"id": 4, "device_id": 4, "param_name": "power", "param_value": "on"},
            {"id": 5, "device_id": 4, "param_name": "color_temp", "param_value": "4000K"},
            {"id": 6, "device_id": 5, "param_name": "temperature", "param_value": "23.4"},
            {"id": 7, "device_id": 5, "param_name": "humidity", "param_value": "45"},
            {"id": 8, "device_id": 7, "param_name": "power", "param_value": "on"},
            {"id": 9, "device_id": 7, "param_name": "voltage", "param_value": "224"},
            {"id": 10, "device_id": 10, "param_name": "temperature", "param_value": "58.2"},
        ],
        "scenarios": [
            {
                "id": 1, "home_id": 1, "name": "Ночной свет в прихожей",
                "trigger_device_id": 2, "condition_expr": "motion == 1 AND time BETWEEN 18:00 AND 06:00",
                "target_device_id": 3, "action_cmd": "turn_on_2min", "is_active": True
            },
            {
                "id": 2, "home_id": 1, "name": "Утренний кофе",
                "trigger_device_id": 2, "condition_expr": "motion == 1 AND time BETWEEN 07:00 AND 09:00",
                "target_device_id": 7, "action_cmd": "turn_on", "is_active": True
            },
            {
                "id": 3, "home_id": 2, "name": "Защита котла от перегрева",
                "trigger_device_id": 10, "condition_expr": "temperature > 75.0",
                "target_device_id": 11, "action_cmd": "turn_off_emergency", "is_active": True
            },
        ],
        "events": []
    }

    # Генерируем 200 реалистичных событий и показаний датчиков за последние 7 дней
    base_time = datetime.now() - timedelta(days=7)
    event_templates = [
        (2, "motion_detected", lambda: "1"),
        (3, "state_changed", lambda: random.choice(["on", "off"])),
        (4, "state_changed", lambda: random.choice(["on", "off"])),
        (5, "temperature_reading", lambda: f"{round(random.uniform(20.5, 26.0), 1)}"),
        (5, "humidity_reading", lambda: f"{random.randint(35, 60)}"),
        (7, "power_consumption_w", lambda: f"{random.randint(5, 1100)}"),
        (10, "temperature_reading", lambda: f"{round(random.uniform(45.0, 78.0), 1)}"),
    ]

    for ev_id in range(1, 201):
        dev_id, ev_type, val_fn = random.choice(event_templates)
        ev_time = base_time + timedelta(minutes=ev_id * 45 + random.randint(0, 20))
        dataset["events"].append({
            "id": ev_id,
            "device_id": dev_id,
            "event_type": ev_type,
            "event_value": val_fn(),
            "created_at": ev_time.strftime("%Y-%m-%d %H:%M:%S")
        })

    # Заливаем всё в MySQL
    for r in dataset["roles"]:
        cursor.execute("INSERT INTO roles (id, name) VALUES (%s, %s)", (r["id"], r["name"]))

    for u in dataset["users"]:
        cursor.execute("INSERT INTO users (id, username, email) VALUES (%s, %s, %s)", (u["id"], u["username"], u["email"]))

    for h in dataset["homes"]:
        cursor.execute("INSERT INTO homes (id, name, address) VALUES (%s, %s, %s)", (h["id"], h["name"], h["address"]))

    for hm in dataset["home_members"]:
        cursor.execute("INSERT INTO home_members (user_id, home_id, role_id) VALUES (%s, %s, %s)", (hm["user_id"], hm["home_id"], hm["role_id"]))

    for rm in dataset["rooms"]:
        cursor.execute("INSERT INTO rooms (id, home_id, name) VALUES (%s, %s, %s)", (rm["id"], rm["home_id"], rm["name"]))

    for dt in dataset["device_types"]:
        cursor.execute("INSERT INTO device_types (id, name) VALUES (%s, %s)", (dt["id"], dt["name"]))

    for d in dataset["devices"]:
        cursor.execute(
            "INSERT INTO devices (id, room_id, type_id, min_role_id, name, is_online) VALUES (%s, %s, %s, %s, %s, %s)",
            (d["id"], d["room_id"], d["type_id"], d["min_role_id"], d["name"], d["is_online"])
        )

    for dp in dataset["device_parameters"]:
        cursor.execute(
            "INSERT INTO device_parameters (id, device_id, param_name, param_value) VALUES (%s, %s, %s, %s)",
            (dp["id"], dp["device_id"], dp["param_name"], dp["param_value"])
        )

    for sc in dataset["scenarios"]:
        cursor.execute(
            """INSERT INTO scenarios 
               (id, home_id, name, trigger_device_id, condition_expr, target_device_id, action_cmd, is_active) 
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (sc["id"], sc["home_id"], sc["name"], sc["trigger_device_id"], sc["condition_expr"], sc["target_device_id"], sc["action_cmd"], sc["is_active"])
        )

    for ev in dataset["events"]:
        cursor.execute(
            "INSERT INTO events (id, device_id, event_type, event_value, created_at) VALUES (%s, %s, %s, %s, %s)",
            (ev["id"], ev["device_id"], ev["event_type"], ev["event_value"], ev["created_at"])
        )

    conn.commit()
    cursor.close()
    conn.close()

    # Сохраняем JSON-слепок для переноса в Back4app
    with open("seed_data.json", "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=4)

    print("База smart_house_db успешно наполнена! Сгенерировано 200 событий и сохранён seed_data.json.")

if __name__ == "__main__":
    seed_database()
