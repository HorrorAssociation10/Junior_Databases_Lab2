// Запрос 1: Устройства в доме homeSqlId, которыми может управлять пользователь userSqlId
Parse.Cloud.define("getAccessibleDevices", async (request) => {
  const userSqlId = Number(request.params.userSqlId ?? 3);
  const homeSqlId = Number(request.params.homeSqlId ?? 1);

  const user = await new Parse.Query("AppUser")
    .equalTo("sqlId", userSqlId)
    .first({ useMasterKey: true });
  const home = await new Parse.Query("Home")
    .equalTo("sqlId", homeSqlId)
    .first({ useMasterKey: true });
  if (!user || !home) return [];

  const membership = await new Parse.Query("HomeMember")
    .equalTo("user", user)
    .equalTo("home", home)
    .include("role")
    .first({ useMasterKey: true });
  if (!membership) return [];

  const userRoleSqlId = membership.get("role").get("sqlId");

  const roomQuery = new Parse.Query("Room").equalTo("home", home);
  const devices = await new Parse.Query("Device")
    .matchesQuery("room", roomQuery)
    .include(["room", "deviceType", "minRole"])
    .limit(1000)
    .find({ useMasterKey: true });

  return devices
    .filter((d) => d.get("minRole").get("sqlId") >= userRoleSqlId)
    .map((d) => ({
      id: d.get("sqlId"),
      device_name: d.get("name"),
      device_type: d.get("deviceType").get("name"),
      room_name: d.get("room").get("name"),
      required_role: d.get("minRole").get("name"),
    }));
});

// Запрос 2: Срабатывания датчиков движения (всего и ночные 18:00-06:00 по UTC+10)
Parse.Cloud.define("getMotionStats", async () => {
  const events = await new Parse.Query("Event")
    .equalTo("eventType", "motion_detected")
    .include(["device", "device.room"])
    .limit(1000)
    .find({ useMasterKey: true });

  const statsMap = new Map();
  for (const ev of events) {
    const dev = ev.get("device");
    const devSqlId = dev.get("sqlId");
    const occurredAt = ev.get("occurredAt");

    // Переводим UTC-время Parse в UTC+10, чтобы интервал совпал с MySQL HOUR()
    const localDate = new Date(occurredAt.getTime() + 10 * 60 * 60 * 1000);
    const localHour = localDate.getUTCHours();
    const isNight = localHour >= 18 || localHour < 6;

    if (!statsMap.has(devSqlId)) {
      statsMap.set(devSqlId, {
        sensor_name: dev.get("name"),
        room_name: dev.get("room").get("name"),
        total_triggers: 0,
        night_triggers: 0,
        last_triggered_at: occurredAt.toISOString(),
      });
    }
    const row = statsMap.get(devSqlId);
    row.total_triggers += 1;
    if (isNight) row.night_triggers += 1;
    if (occurredAt.toISOString() > row.last_triggered_at) {
      row.last_triggered_at = occurredAt.toISOString();
    }
  }

  return Array.from(statsMap.values()).filter((r) => r.total_triggers > 5);
});

// Запрос 3: Активные сценарии автоматизации с триггером, целью и домом
Parse.Cloud.define("getActiveScenarios", async () => {
  const scenarios = await new Parse.Query("Scenario")
    .equalTo("isActive", true)
    .include(["home", "triggerDevice", "targetDevice"])
    .limit(1000)
    .find({ useMasterKey: true });

  return scenarios.map((s) => ({
    scenario_name: s.get("name"),
    home_name: s.get("home").get("name"),
    trigger_device: s.get("triggerDevice").get("name"),
    condition_expr: s.get("conditionExpr"),
    target_device: s.get("targetDevice").get("name"),
    action_cmd: s.get("actionCmd"),
  }));
});

// Запрос 4: Устройства в сети (isOnline = true), по которым не было ни одного события
Parse.Cloud.define("getSilentOnlineDevices", async () => {
  const allEvents = await new Parse.Query("Event")
    .select("device")
    .limit(1000)
    .find({ useMasterKey: true });
  const activeDeviceIds = new Set(allEvents.map((e) => e.get("device").id));

  const onlineDevices = await new Parse.Query("Device")
    .equalTo("isOnline", true)
    .include(["room", "room.home"])
    .limit(1000)
    .find({ useMasterKey: true });

  return onlineDevices
    .filter((d) => !activeDeviceIds.has(d.id))
    .map((d) => ({
      id: d.get("sqlId"),
      name: d.get("name"),
      room_name: d.get("room").get("name"),
      home_name: d.get("room").get("home").get("name"),
    }));
});
