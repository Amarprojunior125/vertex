"""Ducky Script parser and HID keyboard report generator (US layout).

run_script(text, emit, sleep=, should_stop=)
  emit(mod, key) is called for each key press. The caller sends the
  8-byte HID report and then a release report.
"""

import time

MOD_CTRL = 0x01
MOD_SHIFT = 0x02
MOD_ALT = 0x04
MOD_GUI = 0x08

MOD_NAMES = {
    "CTRL": MOD_CTRL, "CONTROL": MOD_CTRL,
    "SHIFT": MOD_SHIFT,
    "ALT": MOD_ALT,
    "GUI": MOD_GUI, "WINDOWS": MOD_GUI, "WIN": MOD_GUI,
    "COMMAND": MOD_GUI, "META": MOD_GUI,
}

KEY_NAMES = {
    "ENTER": 0x28, "RETURN": 0x28,
    "ESC": 0x29, "ESCAPE": 0x29,
    "BACKSPACE": 0x2A,
    "TAB": 0x2B,
    "SPACE": 0x2C,
    "CAPSLOCK": 0x39,
    "F1": 0x3A, "F2": 0x3B, "F3": 0x3C, "F4": 0x3D,
    "F5": 0x3E, "F6": 0x3F, "F7": 0x40, "F8": 0x41,
    "F9": 0x42, "F10": 0x43, "F11": 0x44, "F12": 0x45,
    "PRINTSCREEN": 0x46, "SCROLLLOCK": 0x47, "PAUSE": 0x48,
    "INSERT": 0x49, "HOME": 0x4A, "PAGEUP": 0x4B,
    "DELETE": 0x4C, "END": 0x4D, "PAGEDOWN": 0x4E,
    "RIGHT": 0x4F, "RIGHTARROW": 0x4F,
    "LEFT": 0x50, "LEFTARROW": 0x50,
    "DOWN": 0x51, "DOWNARROW": 0x51,
    "UP": 0x52, "UPARROW": 0x52,
    "NUMLOCK": 0x53, "MENU": 0x65, "APP": 0x65,
}

CHAR_PLAIN = {}
for _i, _c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    CHAR_PLAIN[_c] = (0, 0x04 + _i)
for _i, _c in enumerate("1234567890"):
    CHAR_PLAIN[_c] = (0, 0x1E + _i)
CHAR_PLAIN.update({
    " ": (0, 0x2C), "-": (0, 0x2D), "=": (0, 0x2E),
    "[": (0, 0x2F), "]": (0, 0x30), "\\": (0, 0x31),
    ";": (0, 0x33), "'": (0, 0x34), "`": (0, 0x35),
    ",": (0, 0x36), ".": (0, 0x37), "/": (0, 0x38),
})
CHAR_SHIFT = {
    "!": 0x1E, "@": 0x1F, "#": 0x20, "$": 0x21, "%": 0x22,
    "^": 0x23, "&": 0x24, "*": 0x25, "(": 0x26, ")": 0x27,
    "_": 0x2D, "+": 0x2E, "{": 0x2F, "}": 0x30, "|": 0x31,
    ":": 0x33, '"': 0x34, "~": 0x35, "<": 0x36, ">": 0x37,
    "?": 0x38,
}


class StopScript(Exception):
    pass


def char_report(ch):
    """Return (mod, key) for one character, or None if not supported."""
    if ch in CHAR_PLAIN:
        return CHAR_PLAIN[ch]
    if "A" <= ch <= "Z":
        return (MOD_SHIFT, 0x04 + (ord(ch) - ord("A")))
    if ch in CHAR_SHIFT:
        return (MOD_SHIFT, CHAR_SHIFT[ch])
    return None


def key_report(token):
    """Return (mod, key) for a key name or single character."""
    t = token.strip().upper()
    if t in KEY_NAMES:
        return (0, KEY_NAMES[t])
    if len(token.strip()) == 1:
        return char_report(token.strip())
    return None


def type_text(text, emit, default_delay, sleep, should_stop):
    for ch in text:
        if should_stop and should_stop():
            raise StopScript()
        rep = char_report(ch)
        if rep is None:
            continue
        emit(rep[0], rep[1])
        if default_delay:
            sleep(default_delay / 1000.0)


def parse_line(line):
    """Return (cmd, arg) for one Ducky line."""
    s = line.strip()
    if not s:
        return ("", "")
    parts = s.split(None, 1)
    cmd = parts[0].upper()
    arg = parts[1] if len(parts) > 1 else ""
    return (cmd, arg)


def run_script(text, emit, sleep=time.sleep, should_stop=None,
               progress=None, start_delay=0):
    """Execute Ducky Script text. Raises StopScript if should_stop() is true."""
    lines = text.splitlines()
    total = len(lines)
    default_delay = 0
    last_action = None
    if start_delay:
        sleep(start_delay / 1000.0)
    i = 0
    while i < total:
        if should_stop and should_stop():
            raise StopScript()
        raw = lines[i]
        cmd, arg = parse_line(raw)
        if progress:
            progress(i + 1, total, raw)
        i += 1

        if not cmd or cmd == "REM":
            continue
        if cmd == "DEFAULT_DELAY":
            try:
                default_delay = max(0, int(arg.strip()))
            except ValueError:
                pass
            continue
        if cmd == "DELAY":
            try:
                ms = max(0, int(arg.strip()))
            except ValueError:
                ms = 0
            if ms:
                sleep(ms / 1000.0)
            continue
        if cmd in ("STRING", "STRINGLN"):
            # Keep the raw text after the command, preserving spaces.
            s = raw.strip()[len(cmd):].lstrip()
            type_text(s, emit, default_delay, sleep, should_stop)
            if cmd == "STRINGLN":
                emit(0, KEY_NAMES["ENTER"])
                if default_delay:
                    sleep(default_delay / 1000.0)
            last_action = (cmd, arg)
            continue
        if cmd == "REPEAT":
            try:
                n = max(0, int(arg.strip()))
            except ValueError:
                n = 0
            if last_action and n:
                # Re-run the previous line n more times.
                extra = "\n".join([last_action[0] + " " + last_action[1]] * n)
                run_script(extra, emit, sleep=sleep, should_stop=should_stop,
                           start_delay=default_delay)
            continue

        # Modifier combo and single key commands.
        tokens = raw.split()
        mods = 0
        keys = []
        for tok in tokens:
            up = tok.upper()
            if up in MOD_NAMES:
                mods |= MOD_NAMES[up]
            else:
                rep = key_report(tok)
                if rep:
                    mods |= rep[0]
                    keys.append(rep[1])
        if not keys and mods:
            # Modifier alone: tap a harmless key? Ducky presses the modifier
            # until the next key. For safety, skip on its own.
            keys = [0x00]
        for k in keys:
            if k == 0x00:
                continue
            emit(mods, k)
            if default_delay:
                sleep(default_delay / 1000.0)
        last_action = (cmd, arg)
