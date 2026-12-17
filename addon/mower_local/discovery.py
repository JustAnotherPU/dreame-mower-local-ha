"""Home Assistant MQTT discovery: a lawn_mower entity, sensors, and (only with their options on) command and
settings-write entities.

The client connects to Home Assistant's broker and publishes retained configs and states. It subscribes only when
`commands` or `settings_write` is on, and then only to this add-on's command topics; with both off it never
subscribes, so nothing from that broker can reach the mower. Entities of an option that is off get an empty retained
config, which removes them from Home Assistant. Availability: <base>/bridge (this add-on, with a last will) and
<base>/availability (the mower connected); every entity but `online` needs both.
"""
import asyncio
import json
import logging

from . import entities, settings, tables
from . import mqtt_codec as m

log = logging.getLogger(__name__)

BASE = "mower_local"
COMMAND_TOPIC = f"{BASE}/command"  # JSON commands, e.g. from a dashboard card's mqtt.publish
TICK = 2.0
KEEPALIVE = 60
CONNECT_TIMEOUT = 10.0
BACKOFF_MAX = 30.0

WINDOW = {"pattern": "^[0-2][0-9]:[0-5][0-9]-[0-2][0-9]:[0-5][0-9]$", "min": 11, "max": 11}

# suffix -> (component, name, option that gates it or None, extra config). Unique ids are
# mower_local_<did>_<suffix>_local.
ENTITIES = {
    "mower": ("lawn_mower", None, None, {"activity_state_topic": "~/mower/state"}),
    "battery": ("sensor", "Battery", None, {"device_class": "battery", "unit_of_measurement": "%",
                                            "state_class": "measurement"}),
    "status": ("sensor", "Status", None, {"icon": "mdi:robot-mower"}),
    "error": ("sensor", "Error code", None, {"icon": "mdi:alert-circle-outline"}),
    "problem": ("sensor", "Error", None, {"icon": "mdi:alert-circle"}),
    "notice": ("event", "Device code", None, {"event_types": ["error", "warning", "maintenance", "info", "alert", "cleared",
                                                                             "reply"],
                                              "icon": "mdi:bell-alert"}),
    "charging": ("sensor", "Charging state", None, {"icon": "mdi:battery-charging"}),
    "task": ("sensor", "Task", None, {"icon": "mdi:clipboard-text-outline"}),
    "wifi_signal": ("sensor", "Wi-Fi signal", None, {"device_class": "signal_strength", "unit_of_measurement": "dBm",
                                                     "state_class": "measurement", "entity_category": "diagnostic"}),
    "remaining_minutes": ("sensor", "Remaining time", None, {"device_class": "duration", "unit_of_measurement": "min"}),
    "firmware": ("sensor", "Firmware", None, {"entity_category": "diagnostic", "icon": "mdi:chip"}),
    "online": ("binary_sensor", "Online", None, {"device_class": "connectivity", "entity_category": "diagnostic"}),
    "bluetooth": ("binary_sensor", "Phone on Bluetooth", None, {"device_class": "connectivity",
                                                                "entity_category": "diagnostic", "icon": "mdi:bluetooth"}),
    "position": ("sensor", "Position", None, {"icon": "mdi:map-marker"}),
    "progress": ("sensor", "Task progress", None, {"unit_of_measurement": "%", "icon": "mdi:progress-check"}),
    "mowed_area": ("sensor", "Mowed area", None, {"device_class": "area", "unit_of_measurement": "m²"}),
    "current_zone": ("sensor", "Current zone", None, {"icon": "mdi:texture-box"}),
    "rain_protection": ("binary_sensor", "Rain protection", None, {"icon": "mdi:weather-pouring"}),
    "frost_protection": ("binary_sensor", "Frost protection", None, {"icon": "mdi:snowflake-thermometer"}),
    "do_not_disturb": ("binary_sensor", "Do not disturb", None, {"icon": "mdi:sleep"}),
    "cutting_height": ("sensor", "Cutting height", None, {"device_class": "distance", "unit_of_measurement": "cm"}),
    "mowing_mode": ("sensor", "Mowing mode", None, {"icon": "mdi:speedometer"}),
    "schedules": ("sensor", "Schedules on", None, {"icon": "mdi:calendar-clock"}),
    "direction": ("sensor", "Mowing direction", None, {"icon": "mdi:arrow-decision"}),
    "edge_mowing": ("binary_sensor", "Edge mowing after a task", None, {"icon": "mdi:border-outside"}),
    "obstacle_avoidance": ("binary_sensor", "LiDAR obstacle avoidance", None, {"icon": "mdi:radar"}),
    "turning": ("sensor", "Turning method", None, {"icon": "mdi:rotate-right"}),
    "preference_mode": ("sensor", "Mowing settings", None, {"icon": "mdi:tune"}),
    "blades_life": ("sensor", "Blades life", None, {"unit_of_measurement": "%", "icon": "mdi:saw-blade"}),
    "brush_life": ("sensor", "Station brush life", None, {"unit_of_measurement": "%", "icon": "mdi:brush"}),
    "maintenance_life": ("sensor", "Maintenance life", None, {"unit_of_measurement": "%", "icon": "mdi:wrench"}),
    "maintenance_due": ("binary_sensor", "Maintenance due", None, {"device_class": "problem"}),
    "charge_paused_cold": ("binary_sensor", "Charging paused: battery too cold", None, {"device_class": "problem",
                                                                                       "icon": "mdi:snowflake-alert"}),
    "battery_low": ("binary_sensor", "Battery low", None, {"device_class": "battery"}),
    "battery_dropping": ("binary_sensor", "Battery dropping fast", None, {"device_class": "problem",
                                                                          "icon": "mdi:battery-alert"}),
    "offline_away": ("binary_sensor", "Offline away from the station", None, {"device_class": "problem"}),
    "total_area": ("sensor", "Total mowed area", None, {"device_class": "area", "unit_of_measurement": "m²",
                                                        "state_class": "total_increasing"}),
    "total_time": ("sensor", "Total mowing time", None, {"device_class": "duration", "unit_of_measurement": "h",
                                                         "state_class": "total_increasing"}),
    "total_missions": ("sensor", "Total tasks", None, {"state_class": "total_increasing", "icon": "mdi:counter"}),
    "last_mission": ("sensor", "Last task", None, {"icon": "mdi:history"}),
    "weekly": ("sensor", "Weekly statistics", None, {"icon": "mdi:calendar-week"}),
    "lift_alarm": ("binary_sensor", "Lift alarm", None, {"icon": "mdi:alarm-light"}),
    "child_lock": ("binary_sensor", "Child lock", None, {"icon": "mdi:lock"}),
    "path_avoidance": ("binary_sensor", "Obstacle avoidance on paths", None, {"icon": "mdi:road-variant"}),
    "navigation_path": ("sensor", "Navigation path", None, {"icon": "mdi:map-marker-path"}),
    "auto_recharge": ("binary_sensor", "Back to the station when idle", None, {"icon": "mdi:home-import-outline"}),
    "ai_obstacle_photos": ("binary_sensor", "AI obstacle photos", None, {"icon": "mdi:camera-outline"}),
    "night_low_speed": ("binary_sensor", "Low speed at night", None, {"icon": "mdi:speedometer-slow"}),
    "lights": ("binary_sensor", "Lights", None, {"icon": "mdi:lightbulb"}),
    "volume": ("sensor", "Volume", None, {"unit_of_measurement": "%", "icon": "mdi:volume-high"}),
    "voice_prompts": ("sensor", "Voice prompts on", None, {"icon": "mdi:account-voice"}),
    "language": ("sensor", "Voice language", None, {"icon": "mdi:translate"}),
    "charging_window": ("binary_sensor", "Custom charging window", None, {"icon": "mdi:battery-clock"}),
    "rain_hold": ("binary_sensor", "Rain hold", None, {"icon": "mdi:weather-rainy"}),
    "pin_locked": ("binary_sensor", "PIN locked", None, {"icon": "mdi:lock-alert"}),
    "camera_on": ("binary_sensor", "Camera on", "camera", {"icon": "mdi:cctv"}),  # camera models (REC is in every CFG)
    "relay_last_from_app": ("sensor", "Relay last app command", "relay", {"icon": "mdi:swap-horizontal"}),
    "continue_from_stop": ("binary_sensor", "Continue from the stop point", None, {"icon": "mdi:play-pause"}),
    "map3d_progress": ("sensor", "3D map progress", None, {"unit_of_measurement": "%", "icon": "mdi:cube-scan"}),
    "time_zone": ("sensor", "Time zone", None, {"icon": "mdi:map-clock-outline"}),
    "map_items": ("sensor", "Map items", None, {"icon": "mdi:map-legend"}),
    "wifi_network": ("sensor", "Wi-Fi network", None, {"icon": "mdi:wifi", "entity_category": "diagnostic"}),
    "stop": ("button", "Stop", "commands", {"command_topic": "~/command/stop", "icon": "mdi:stop"}),
    "find": ("button", "Find", "commands", {"command_topic": "~/command/find", "icon": "mdi:bullhorn"}),
    "resume": ("button", "Resume", "commands", {"command_topic": "~/command/resume", "icon": "mdi:play"}),
    "stop_returning": ("button", "Stop returning", "commands", {"command_topic": "~/command/stop_returning",
                                                                "icon": "mdi:home-remove"}),
    "relocate": ("button", "Relocate after moving the station", "commands", {"command_topic": "~/command/relocate",
                                                                              "icon": "mdi:home-search"}),
    "clear_error": ("button", "Clear error", "commands", {"command_topic": "~/command/clear_error",
                                                          "icon": "mdi:alert-remove"}),
    "mow_despite_rain": ("button", "Mow despite rain", "commands", {"command_topic": "~/command/mow_despite_rain",
                                                                    "icon": "mdi:weather-pouring"}),
    "make_3d_map": ("button", "Make 3D map", "commands", {"command_topic": "~/command/make_3d_map",
                                                          "icon": "mdi:cube-scan"}),
    "set_rain": ("switch", "Set rain protection", "settings_write", {"icon": "mdi:weather-pouring"}),
    "set_rain_delay": ("number", "Set rain delay", "settings_write", {"min": 0, "max": 24, "step": 1, "mode": "box",
                                                                      "unit_of_measurement": "h"}),
    "set_frost": ("switch", "Set frost protection", "settings_write", {"icon": "mdi:snowflake-thermometer"}),
    "set_dnd": ("switch", "Set do not disturb", "settings_write", {"icon": "mdi:sleep"}),
    "set_dnd_window": ("text", "Set do not disturb window", "settings_write",
                       WINDOW),
    "set_lift_alarm": ("switch", "Set lift alarm", "settings_write", {"icon": "mdi:alarm-light"}),
    "set_off_map_alarm": ("switch", "Set off-map alarm", "settings_write", {"icon": "mdi:map-marker-alert",
                                                                             "needs": "cap:4g"}),
    "set_location_report": ("switch", "Set real-time location", "settings_write", {"icon": "mdi:crosshairs-gps",
                                                                                    "needs": "cap:4g"}),
    "cellular_signal": ("sensor", "Cellular signal", None, {"icon": "mdi:signal-cellular-2", "unit_of_measurement": "bars",
                                                           "needs": "cap:4g"}),
    "set_rain_sensitivity": ("select", "Set rain sensitivity", "settings_write",
                             {"options": ["low", "medium", "high"], "needs": "cap:rain_sensitivity"}),
    "set_fill_light": ("switch", "Set fill light", "settings_write", {"icon": "mdi:lightbulb-on", "needs": "cap:fill_light"}),
    "set_child_lock": ("switch", "Set child lock", "settings_write", {"icon": "mdi:lock"}),
    "set_path_avoidance": ("switch", "Set obstacle avoidance on paths", "settings_write", {"icon": "mdi:road-variant"}),
    "set_navigation_path": ("select", "Set navigation path", "settings_write", {"options": ["direct", "varied"]}),
    "set_auto_recharge": ("switch", "Set back to the station when idle", "settings_write", {}),
    "set_daylight_saving": ("switch", "Set daylight saving time", "settings_write",
                            {"icon": "mdi:clock-time-four-outline", "needs": "DLS"}),
    "set_weather_forecast": ("switch", "Set weather adaptation", "settings_write",
                             {"icon": "mdi:weather-partly-rainy", "needs": "WRF"}),
    "set_ai_obstacle_photos": ("switch", "Set AI obstacle photos", "settings_write", {"icon": "mdi:camera-outline"}),
    "set_low_speed": ("switch", "Set low speed at night", "settings_write", {"icon": "mdi:speedometer-slow"}),
    "set_low_speed_window": ("text", "Set low speed window", "settings_write", WINDOW),
    "set_lights": ("switch", "Set lights", "settings_write", {"icon": "mdi:lightbulb"}),
    "set_voice_regular": ("switch", "Set regular voice prompts", "settings_write", {"icon": "mdi:account-voice"}),
    "set_voice_work_status": ("switch", "Set work status voice prompts", "settings_write", {"icon": "mdi:account-voice"}),
    "set_voice_special_status": ("switch", "Set special status voice prompts", "settings_write", {"icon": "mdi:account-voice"}),
    "set_voice_errors": ("switch", "Set error voice prompts", "settings_write", {"icon": "mdi:account-voice"}),
    "set_messages_anomaly": ("switch", "Set anomaly messages", "settings_write", {"icon": "mdi:bell-alert"}),
    "set_messages_error": ("switch", "Set error messages", "settings_write", {"icon": "mdi:bell-alert"}),
    "set_messages_task": ("switch", "Set task messages", "settings_write", {"icon": "mdi:bell"}),
    "set_messages_consumables": ("switch", "Set consumables messages", "settings_write", {"icon": "mdi:bell"}),
    "sync_clock": ("button", "Sync clock and time zone", "settings_write", {"icon": "mdi:clock-check-outline"}),
    "set_volume": ("number", "Set volume", "settings_write", {"min": 0, "max": 100, "step": 1,
                                                              "unit_of_measurement": "%"}),
    "set_charging_window": ("switch", "Set custom charging window", "settings_write", {"icon": "mdi:battery-clock"}),
    "set_recharge_at": ("number", "Set return to charge at", "settings_write", {"min": 5, "max": 50, "step": 1,
                                                                                "unit_of_measurement": "%"}),
    "set_resume_at": ("number", "Set resume mowing at", "settings_write", {"min": 50, "max": 100, "step": 1,
                                                                           "unit_of_measurement": "%"}),
    "set_resume_after_charging": ("switch", "Set resume after charging", "settings_write", {}),
    "set_text_language": ("select", "Set text language", "settings_write", {"options": list(settings.LANGUAGES)}),
    "set_voice_language": ("select", "Set voice language", "settings_write", {"options": list(settings.LANGUAGES)}),
    "set_charging_window_time": ("text", "Set charging window", "settings_write", WINDOW),
    "set_continue_from_stop": ("switch", "Set continue from the stop point", "settings_write", {}),
    "set_schedule_1": ("switch", "Set schedule 1", "settings_write", {"icon": "mdi:calendar-clock"}),
    "set_schedule_2": ("switch", "Set schedule 2", "settings_write", {"icon": "mdi:calendar-clock"}),
    "set_cutting_height": ("number", "Set cutting height", "settings_write", {"min": 3, "max": 7, "step": 0.5,
                                                                              "unit_of_measurement": "cm"}),
    "set_mowing_mode": ("select", "Set mowing mode", "settings_write", {"options": ["standard", "efficient"]}),
    "set_direction": ("select", "Set mowing direction", "settings_write",
                      {"options": ["fixed", "criss-cross", "chequerboard"]}),
    "set_direction_angle": ("number", "Set mowing angle", "settings_write", {"min": 0, "max": 179, "step": 1,
                                                                             "unit_of_measurement": "°"}),
    "set_edge_mowing": ("switch", "Set edge mowing after a task", "settings_write", {}),
    "set_obstacle_avoidance": ("switch", "Set LiDAR obstacle avoidance", "settings_write", {}),
    "set_obstacle_height": ("select", "Set lowest obstacle avoided", "settings_write",
                            {"options": ["5", "10", "15", "20"], "icon": "mdi:arrow-collapse-vertical"}),
    "set_obstacle_distance": ("select", "Set obstacle distance", "settings_write", {"options": ["10", "15", "20"]}),
    "set_edge_obstacle_avoidance": ("switch", "Set obstacle avoidance on edges", "settings_write", {}),
    "set_safe_edge": ("switch", "Set safe edge mowing", "settings_write", {}),
    "set_turning": ("select", "Set turning method", "settings_write", {"options": ["efficient", "lawn care"],
                                                                      "needs": "cap:steering"}),
    "set_edgemaster": ("switch", "Set EdgeMaster", "settings_write", {"needs": "cap:edgemaster"}),
    "set_obstacle_sensitivity": ("select", "Set obstacle sensitivity", "settings_write",
                                 {"options": ["off", "low", "medium", "high"], "needs": "cap:obstacle_sensitivity"}),
    "set_trimmer": ("select", "Set trimmer attachment", "settings_write",
                    {"options": ["not installed", "close", "edge"], "needs": "cap:trimmer"}),
    "reset_blades": ("button", "Reset blades", "settings_write", {"icon": "mdi:saw-blade"}),
    "reset_brush": ("button", "Reset station brush", "settings_write", {"icon": "mdi:brush"}),
    "reset_maintenance": ("button", "Reset maintenance", "settings_write", {"icon": "mdi:wrench"}),
}
MOWER_INDEPENDENT = ("online", "notice", "offline_away")  # must work while the mower is gone
ATTRIBUTES = ("relay_last_from_app", "position", "progress", "current_zone", "problem", "rain_protection", "do_not_disturb", "schedules", "map_items",
              "task", "obstacle_avoidance", "direction", "preference_mode", "blades_life", "brush_life",
              "maintenance_life", "total_area", "last_mission", "weekly", "night_low_speed", "lights",
              "voice_prompts", "charging_window", "continue_from_stop", "wifi_signal", "map3d_progress",
              "wifi_network")
LAWN_COMMANDS = {"start_mowing_command_topic": "~/mower/start", "pause_command_topic": "~/mower/pause",
                 "dock_command_topic": "~/mower/dock"}


def base_topic(did):
    return f"{BASE}/{did}"


def configs(cfg, did, firmware=None, keys=None):
    """{config topic: payload dict, or None for an entity whose option is off (published empty: removed)}.

    An entity whose extra names "needs" (a CFG key) is offered only once the mower's CFG is known to hold that key
    (keys, a set of names): other models have settings the A1 Pro lacks, and a dead entity helps nobody."""
    base = base_topic(did)
    device = {"identifiers": [f"{BASE}_{did}"], "name": cfg.device_name, "manufacturer": cfg.manufacturer,
              "model": cfg.device_model}
    if firmware:
        device["sw_version"] = firmware
    out = {}
    for suffix, (component, name, option, extra) in ENTITIES.items():
        uid = f"{BASE}_{did}_{suffix}_local"
        topic = f"{cfg.discovery_prefix}/{component}/{uid}/config"
        extra = dict(extra)
        needs = extra.pop("needs", None)
        if option is not None and getattr(cfg, option) is not True or needs is not None and needs not in (keys or ()):
            out[topic] = None
            continue
        payload = {"~": base, "name": name, "unique_id": uid, "device": device,
                   "availability": [{"topic": "~/bridge"}] + ([] if suffix in MOWER_INDEPENDENT else
                                                              [{"topic": "~/availability"}]),
                   "availability_mode": "all", **extra}
        if suffix == "mow_despite_rain":  # offered only while rain holds the mower
            payload["availability"].append({"topic": "~/rain_hold/state", "payload_available": "ON",
                                            "payload_not_available": "OFF"})
        if component == "lawn_mower" and cfg.commands is True:
            payload.update(LAWN_COMMANDS)
        if component not in ("lawn_mower", "button"):
            payload["state_topic"] = f"~/{suffix}/state"
        if option == "settings_write":
            payload["command_topic"] = f"~/set/{suffix}"
        if suffix in ATTRIBUTES:
            payload["json_attributes_topic"] = f"~/{suffix}/attr"
        out[topic] = payload
    return out


def subscriptions(cfg, did):
    """The exact topics the session subscribes to (no wildcards: our own state topics must not come back); empty
    with both options off."""
    base = base_topic(did)
    out = []
    if cfg.commands is True:
        out += [t.replace("~", base) for t in LAWN_COMMANDS.values()]
        out += [e[3]["command_topic"].replace("~", base) for e in ENTITIES.values() if e[2] == "commands"]
    if cfg.settings_write is True:
        out += [f"{base}/set/{k}" for k, e in ENTITIES.items() if e[2] == "settings_write"]
    if any(getattr(cfg, o) is True for o in ("commands", "settings_write", "map_edit", "ble") + tables.FAMILIES):
        out.append(COMMAND_TOPIC)
    return out


def states(did, robot):
    """{state topic: payload bytes}, attributes and availability included."""
    base = base_topic(did)
    out = {f"{base}/{k}/state": v.encode() for k, v in entities.states(robot).items()}
    out.update({f"{base}/{k}/attr": json.dumps(v, separators=(",", ":")).encode()
                for k, v in entities.attributes(robot).items()})
    out[f"{base}/availability"] = b"online" if robot.online else b"offline"
    return out


class Discovery:
    def __init__(self, cfg, broker, robot, on_command=None):
        self.cfg, self.broker, self.robot = cfg, broker, robot
        self.on_command = on_command  # (topic, payload) of a non-retained publish on a subscribed topic
        self._task = None
        self.connected = False

    def start(self):
        self._task = asyncio.get_running_loop().create_task(self._run())

    async def stop(self):
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    async def _run(self):
        delay = 1.0
        while True:
            did = self.broker.did
            if did is None:  # the DID is learned at the mower's first CONNECT; nothing to name entities by yet
                await asyncio.sleep(TICK)
                continue
            try:
                await self._session(did)
            except (OSError, EOFError, ValueError, TimeoutError) as e:  # ProtocolError is a ValueError
                log.warning("HA MQTT connection failed (%s); retry in %.0f s", type(e).__name__, delay)
            except Exception as e:  # never let anything end discovery for good
                log.warning("discovery session ended by %s; retry in %.0f s", type(e).__name__, delay)
            delay = 1.0 if self.connected else min(delay * 2, BACKOFF_MAX)
            self.connected = False
            await asyncio.sleep(delay)

    async def _session(self, did):
        c = self.cfg
        r, w = await asyncio.wait_for(asyncio.open_connection(c.mqtt_host, c.mqtt_port), CONNECT_TIMEOUT)
        try:
            base = base_topic(did)
            w.write(m.build_connect(f"{BASE}_{did}", c.mqtt_username or None, c.mqtt_password or None, KEEPALIVE,
                                    will_topic=f"{base}/bridge", will_message=b"offline", will_retain=True))
            buf, ack = b"", []
            while not ack:
                data = await asyncio.wait_for(r.read(4096), CONNECT_TIMEOUT)
                if not data:
                    raise EOFError("HA MQTT broker closed the connection")
                ack, buf = m.parse(buf + data)
            if not isinstance(ack[0], m.Connack) or ack[0].return_code != 0:
                raise ConnectionError("HA MQTT broker refused the connection")  # never log the credentials
            self.connected = True
            log.info("connected to Home Assistant's MQTT broker")
            filters = subscriptions(c, did)
            if filters and self.on_command is not None:
                w.write(m.build_subscribe(1, [(f, 0) for f in filters]))
                log.info("listening for commands on %d topic filters", len(filters))
            sent, shown = {}, object()
            loop = asyncio.get_running_loop()
            last_out = loop.time()
            while True:
                if shown != (self.robot.firmware, self.robot.keys()):  # the device block carries the firmware;
                    shown = (self.robot.firmware, self.robot.keys())        # some entities need a key or a capability
                    for topic, payload in configs(c, did, *shown).items():
                        body = b"" if payload is None else json.dumps(payload, separators=(",", ":")).encode()
                        w.write(m.build_publish(topic, body, 0, None, retain=True))
                    w.write(m.build_publish(f"{base}/bridge", b"online", 0, None, retain=True))
                    last_out = loop.time()
                for topic, payload in states(did, self.robot).items():
                    if sent.get(topic) != payload:
                        w.write(m.build_publish(topic, payload, 0, None, retain=True))
                        sent[topic] = payload
                        last_out = loop.time()
                while self.robot.notices:  # device code changes: one event each, not retained
                    notice = self.robot.notices.popleft()
                    w.write(m.build_publish(f"{base}/notice/state", json.dumps(notice, separators=(",", ":")).encode(),
                                            0, None, retain=False))
                    last_out = loop.time()
                if loop.time() - last_out > KEEPALIVE / 2:
                    w.write(m.build_pingreq())
                    last_out = loop.time()
                await w.drain()
                try:
                    data = await asyncio.wait_for(r.read(4096), TICK)
                except TimeoutError:
                    continue
                if not data:
                    raise EOFError("HA MQTT broker closed the connection")
                packets, buf = m.parse(buf + data)
                for p in packets:
                    if isinstance(p, m.Publish) and self.on_command is not None:
                        if p.retain:  # a retained command would replay at every reconnect
                            log.warning("dropped a retained message on a command topic")
                        else:
                            self.on_command(p.topic, p.payload)
        finally:
            w.close()
