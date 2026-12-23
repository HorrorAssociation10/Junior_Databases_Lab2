-- Запросы для шага 4 этапа 1
-- 1. Выбрать все устройства в Городской квартире, которыми имеет право управлять пользователь ivan_guest
SELECT dev.id, dev.name AS device_name, devtypes.name AS device_type, r.name AS room_name, rl.name AS required_role
FROM devices dev
JOIN rooms r ON dev.room_id = r.id
JOIN device_types devtypes ON dev.type_id = devtypes.id
JOIN roles rl ON dev.min_role_id = rl.id
JOIN home_members hm ON hm.home_id = r.home_id
WHERE hm.user_id = 3
	AND r.home_id = 1
    AND dev.min_role_id >= hm.role_id;

-- 2. Посчитать общее число срабатываний датчиков движения и отдельно ночные срабатывания (между 6 вечера и 6 утра)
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
HAVING total_triggers > 5;

-- 3. Вывести имеющиеся сценарии с названиями датчиков, целевых устройств и комнат
SELECT sc.name AS scenario_name, h.name AS home_name, 
       dev_trig.name AS trigger_device, sc.condition_expr, 
       dev_targ.name AS target_device, sc.action_cmd
FROM scenarios sc
JOIN homes h ON sc.home_id = h.id
JOIN devices dev_trig ON sc.trigger_device_id = dev_trig.id
JOIN devices dev_targ ON sc.target_device_id = dev_targ.id
WHERE sc.is_active = TRUE;

-- 4. Найти все незарегистрировавшие ни одного события устройства, находящиеся в онлайн-режиме
SELECT dev.id, dev.name, r.name AS room_name, h.name AS home_name
FROM devices dev
JOIN rooms r ON dev.room_id = r.id
JOIN homes h ON r.home_id = h.id
WHERE dev.is_online = TRUE 
  AND dev.id NOT IN (SELECT DISTINCT device_id FROM events);

