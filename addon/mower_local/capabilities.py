"""What a model has, after the vendor plugin's model gates (docs/PROTOCOL.md, "Model gates"). The flags join the CFG
key names that discovery's "needs" checks, so an entity a model lacks is never offered."""

CAMERA = frozenset({"g2408", "g2420", "g2529", "g2538", "g2568", "g2566", "g2541", "q2501"})
TWO_EYE = frozenset({"g2420", "g2566"})
FOUR_WD = frozenset({"q2501", "g2541"})
ONBOARD_4G = frozenset({"g2568", "g2541", "q2501"})  # built-in 4G; other models with the Link Module report it
OBSTACLE_SENSITIVITY = frozenset({"g2541", "g2566", "q2501"})
# flag -> {model: firmware build it must exceed}
BUILDS = {
    "rain_sensitivity": {"q2501": 261, "g2541": 407, "g2422": 568, "p2255": 1770},
    "steering": {"g2422": 600, "g2540": 600, "p2255": 1801, "g2408": 604, "g2568": 604},
}
NO_LTE = 127  # heartbeat byte 18 without a 4G module


def short(model):
    """'dreame.mower.g2540d' -> 'g2540', as the plugin keys its gates."""
    parts = model.split(".") if isinstance(model, str) else []
    return parts[2][:5] if len(parts) > 2 else ""


def build(firmware):
    """'4.3.6_0623' -> 623 (the number after the first '_'), or None."""
    tail = firmware.split("_", 1)[1] if isinstance(firmware, str) and "_" in firmware else ""
    digits = tail[:len(tail) - len(tail.lstrip("0123456789"))]
    return int(digits) if digits else None


def flags(model, firmware=None, lte=False):
    """frozenset of "cap:..." names for this model and firmware; lte: the heartbeat reports a 4G module."""
    m, b = short(model), build(firmware)
    out = {name for name, ok in (
        ("camera", m in CAMERA),
        ("edgemaster", m in CAMERA and m not in TWO_EYE),
        ("ai_obstacles", m in CAMERA),
        ("four_wd", m in FOUR_WD),
        ("obstacle_sensitivity", m in OBSTACLE_SENSITIVITY),
        ("trimmer", m == "q2501"),
        ("fill_light", m == "g2541"),
        ("4g", m in ONBOARD_4G or lte),
    ) if ok}
    out |= {name for name, gates in BUILDS.items() if m in gates and b is not None and b > gates[m]}
    return frozenset(f"cap:{n}" for n in out)


def has_module(lte):
    """Heartbeat byte 18 says a 4G module is fitted: a signal (below 0) or present but not usable (126)."""
    return type(lte) is int and (-128 <= lte < 0 or lte == 126)


def bars(lte):
    """Signal bars 0..4 from heartbeat byte 18 as the app draws them, or None without a module."""
    if not has_module(lte):
        return None
    if lte == 126:
        return 0  # module present, not usable
    return 1 + (lte >= -60) + (lte >= -53) + (lte >= -45)
