import os
import statistics
import time
import mysql.connector
import requests

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.environ["MYSQL_PASSWORD"],
    "database": "smart_house_db",
    "charset": "utf8mb4",
}

B4A_URL = "https://" + "parseapi." + "back4app.com"
B4A_HEADERS = {
    "X-Parse-Application-Id": os.environ["B4A_APP_ID"],
    "X-Parse-REST-API-Key": os.environ["B4A_REST_KEY"],
    "Content-Type": "application/json",
}

OPERATIONS = [
    {
        "title": "1. Устройства, доступные пользователю (дом 1, пользователь 3)",
        "sql": """
            SELECT dev.id, dev.name AS device_name, devtypes.name AS device_type, r.name AS room_name, rl.name AS required_role
            FROM devices dev
            JOIN rooms r ON dev.room_id = r.id
            JOIN device_types devtypes ON dev.type_id = devtypes.id
            JOIN roles rl ON dev.min_role_id = rl.id
            JOIN home_members hm ON hm.home_id = r.home_id
            WHERE hm.user_id = %s
            	AND r.home_id = %s
                AND dev.min_role_id >= hm.role_id
        """,
        "sql_params": (3, 1),
        "cloud_fn": "getAccessibleDevices",
        "cloud_params": {"userSqlId": 3, "homeSqlId": 1},
    },
    {
        "title": "2. Статистика датчиков движения (всего и ночные 18:00-06:00)",
        "sql": """
            SELECT
            	dev.name AS device_name,
                r.name AS room_name,
                COUNT(evs.id) AS total_triggers,
                SUM(CASE WHEN HOUR(evs.created_at) >= 18 OR HOUR(evs.created_at) <6 THEN 1 ELSE 0 END) as night_triggers,
                MAX(evs.created_at) as last_triggered_at
            FROM events evs
            JOIN devices dev ON evs.device_id = dev.id
            JOIN rooms r ON dev.room_id = r.id
            WHERE (evs.event_type = 'motion_detected')
            GROUP BY dev.id, dev.name, r.name
            HAVING total_triggers > 5
        """,
        "sql_params": (),
        "cloud_fn": "getMotionStats",
        "cloud_params": {},
    },
    {
        "title": "3. Активные сценарии автоматизации",
        "sql": """
            SELECT sc.name AS scenario_name, h.name AS home_name, 
                   dev_trig.name AS trigger_device, sc.condition_expr, 
                   dev_targ.name AS target_device, sc.action_cmd
            FROM scenarios sc
            JOIN homes h ON sc.home_id = h.id
            JOIN devices dev_trig ON sc.trigger_device_id = dev_trig.id
            JOIN devices dev_targ ON sc.target_device_id = dev_targ.id
            WHERE sc.is_active = TRUE
        """,
        "sql_params": (),
        "cloud_fn": "getActiveScenarios",
        "cloud_params": {},
    },
    {
        "title": "4. Устройства в сети без единого события",
        "sql": """
            SELECT dev.id, dev.name, r.name AS room_name, h.name AS home_name
            FROM devices dev
            JOIN rooms r ON dev.room_id = r.id
            JOIN homes h ON r.home_id = h.id
            WHERE dev.is_online = TRUE 
              AND dev.id NOT IN (SELECT DISTINCT device_id FROM events)
        """,
        "sql_params": (),
        "cloud_fn": "getSilentOnlineDevices",
        "cloud_params": {},
    },
]

def run_sql_op(conn, op):
    with conn.cursor(dictionary=True) as cursor:
        cursor.execute(op["sql"], op["sql_params"])
        return cursor.fetchall()

def run_b4a_op(session, op):
    resp = session.post(
        f"{B4A_URL}/functions/{op['cloud_fn']}",
        headers=B4A_HEADERS,
        json=op["cloud_params"],
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"{op['cloud_fn']} -> {resp.status_code}: {resp.text}")
    return resp.json()["result"]

def measure(fn, runs=5):
    # Один прогревочный вызов вне статистики
    last_rows = fn()
    timings = []
    for _ in range(runs):
        t0 = time.perf_counter()
        last_rows = fn()
        timings.append((time.perf_counter() - t0) * 1000)
    return statistics.mean(timings), min(timings), max(timings), last_rows

def main():
    conn = mysql.connector.connect(**DB_CONFIG)
    session = requests.Session()

    try:
        print(f"{'Операция':<62} | {'MySQL (мс)':>12} | {'Back4app (мс)':>13} | {'Строки':>9}")
        print("-" * 106)

        for op in OPERATIONS:
            sql_avg, _, _, sql_rows = measure(lambda o=op: run_sql_op(conn, o))
            b4a_avg, _, _, b4a_rows = measure(lambda o=op: run_b4a_op(session, o))
            counts = f"{len(sql_rows)} / {len(b4a_rows)}"
            print(f"{op['title']:<62} | {sql_avg:>12.2f} | {b4a_avg:>13.2f} | {counts:>9}")
    finally:
        session.close()
        conn.close()

if __name__ == "__main__":
    main()
