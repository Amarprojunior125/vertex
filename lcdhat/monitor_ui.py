#!/usr/bin/env python3
"""
Pi Monitor -- LCD HAT app (launcher item).

Shows live status of the Pi on the 128x128 LCD:
  Page 1: system (hostname, uptime, CPU temp, load, RAM, disk)
  Page 2: network (WiFi IPs, interface state)
  Page 3: services (states of the LCD apps)

Controls:
  UP/LEFT      Previous page
  DOWN/RIGHT   Next page
  KEY3         Exit to launcher
"""

import os
import socket
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont

W = H = 128
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

BG = (3, 5, 3)
PANEL = (10, 18, 10)
EDGE = (225, 29, 46)
ACCENT = (57, 255, 20)
TEXT = (57, 255, 20)
DIM = (31, 143, 26)
WARN = (255, 90, 102)
BAD = (225, 29, 46)

PINS = {
    "UP": 6, "DOWN": 19, "LEFT": 5, "RIGHT": 26,
    "OK": 13, "KEY1": 21, "KEY2": 20, "KEY3": 16,
}

SERVICES = [
    ("launcher", "lcd-launcher"),
    ("monitor", "pi-monitor"),
    ("vertex", "vertex"),
    ("pwnagotchi", "pwnagotchi-manual"),
    ("bettercap", "bettercap"),
]

PAGES = ("System", "Network", "Services")

_fonts = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
        except Exception:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def run_out(cmd, timeout=2.0):
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=timeout)
        return res.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def read_file(path, default=""):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return default


def fmt_uptime():
    raw = read_file("/proc/uptime", "0 0").split()[0]
    try:
        sec = int(float(raw))
    except ValueError:
        sec = 0
    days, sec = divmod(sec, 86400)
    hours, sec = divmod(sec, 3600)
    mins = sec // 60
    if days:
        return "%dd %02dh %02dm" % (days, hours, mins)
    return "%02dh %02dm" % (hours, mins)


def cpu_temp():
    raw = read_file("/sys/class/thermal/thermal_zone0/temp", "")
    try:
        return int(raw) / 1000.0
    except ValueError:
        return None


def mem_used_mb():
    info = {}
    for line in read_file("/proc/meminfo").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            try:
                info[parts[0][:-1]] = int(parts[1])
            except ValueError:
                pass
    total = info.get("MemTotal", 0)
    avail = info.get("MemAvailable", info.get("MemFree", 0))
    used = max(0, total - avail) // 1024
    return used, total // 1024


def disk_info():
    try:
        st = os.statvfs("/")
        total = st.f_blocks * st.f_frsize
        free = st.f_bavail * st.f_frsize
        used = total - free
        pct = int(used * 100 / total) if total else 0
        return pct, free // (1024 ** 3)
    except Exception:
        return 0, 0


def ip_addrs():
    out = run_out(["/usr/bin/hostname", "-I"])
    if not out:
        out = run_out(["/bin/hostname", "-I"])
    return out.split()


def iface_up(name):
    state = read_file("/sys/class/net/%s/operstate" % name, "missing")
    return state


def service_states():
    # One systemctl call for all units (still one subprocess).
    names = [u for _, u in SERVICES]
    out = run_out(["/usr/bin/systemctl", "is-active"] + names, timeout=3.0)
    lines = out.splitlines()
    if len(lines) < len(names):
        lines += ["unknown"] * (len(names) - len(lines))
    return list(zip(SERVICES, [l.strip() for l in lines[:len(names)]]))


def page_lines(page):
    """Return list of (text, color) rows for a page (max 5 rows)."""
    if page == 0:
        temp = cpu_temp()
        load = read_file("/proc/loadavg", "0 0 0").split()[0]
        used, total = mem_used_mb()
        pct, free_gb = disk_info()
        lines = [
            ("Host: %s" % socket.gethostname()[:16], TEXT),
            ("Up: %s  Load: %s" % (fmt_uptime(), load), TEXT),
            ("CPU: %s" % ("--" if temp is None else "%.1f C" % temp),
             ACCENT if temp is not None and temp < 65 else WARN),
            ("RAM: %d/%d MB" % (used, total), TEXT),
            ("Disk: %d%% used %dG free" % (pct, free_gb),
             ACCENT if pct < 85 else WARN),
        ]
        return lines

    if page == 1:
        ips = ip_addrs()
        lines = []
        if ips:
            lines.append(("IP: %s" % ips[0], ACCENT))
        else:
            lines.append(("IP: no address", WARN))
        if len(ips) > 1:
            lines.append(("IP2: %s" % ips[1], ACCENT))
        else:
            lines.append(("IP2: --", DIM))
        for name in ("wlan0", "wlan1"):
            st = iface_up(name)
            color = ACCENT if st == "up" else DIM
            lines.append(("%s: %s" % (name, st), color))
        return lines

    # Services page
    lines = []
    for (label, _unit), state in service_states():
        if state == "active":
            color = ACCENT
        elif state in ("inactive", "unknown"):
            color = DIM
        elif state in ("activating", "deactivating"):
            color = WARN
        else:
            color = BAD
        lines.append(("%s: %s" % (label, state), color))
    return lines[:6]


def draw_page(page, lines):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    title = "PI MONITOR"
    d.text((W // 2, 11), title, font=font(11), fill=ACCENT, anchor="mm")
    d.line([(8, 21), (W - 9, 21)], fill=EDGE)
    d.text((W // 2, 32), PAGES[page], font=font(10), fill=TEXT, anchor="mm")

    y = 47
    for text, color in lines:
        d.text((7, y), str(text)[:22], font=font(9, bold=False), fill=color)
        y += 13

    if len(PAGES) > 1:
        d.text((W // 2, 120), "%d/%d  DN/KEY3" % (page + 1, len(PAGES)),
               font=font(8, bold=False), fill=DIM, anchor="mm")
    return img


def return_to_launcher():
    try:
        subprocess.Popen(
            ["/usr/bin/systemd-run", "--quiet", "--collect", "--on-active=1",
             "/usr/bin/systemctl", "start", "lcd-launcher.service"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except Exception as e:
        print("launcher reschedule failed: %s" % e, flush=True)


def main():
    print("pi-monitor running", flush=True)
    import RPi.GPIO as GPIO
    import LCD_1in44

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in PINS.values():
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    lcd = LCD_1in44.LCD()
    lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
    lcd.LCD_Clear()

    page = 0
    last_btn_name = None
    last_btn_time = 0.0
    last_refresh = 0.0
    dirty = True
    lines = []

    def read_btn():
        nonlocal last_btn_name, last_btn_time
        for name, pin in PINS.items():
            if GPIO.input(pin) == 0:
                now = time.time()
                if name == last_btn_name and (now - last_btn_time) < 0.15:
                    return None
                last_btn_time = now
                last_btn_name = name
                return name
        last_btn_name = None
        return None

    try:
        while True:
            b = read_btn()
            if b == "KEY3":
                break
            if b in ("UP", "LEFT"):
                page = (page - 1) % len(PAGES)
                dirty = True
            elif b in ("DOWN", "RIGHT"):
                page = (page + 1) % len(PAGES)
                dirty = True

            now = time.time()
            if now - last_refresh >= 1.5:
                last_refresh = now
                lines = page_lines(page)
                dirty = True

            if dirty:
                lcd.LCD_ShowImage(draw_page(page, lines), 0, 0)
                dirty = False
            time.sleep(0.05)
    finally:
        try:
            lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
            lcd.LCD_Clear()
        except Exception:
            pass
        try:
            GPIO.cleanup()
        except Exception:
            pass
        print("pi-monitor exited", flush=True)
    return 0


if __name__ == "__main__":
    rc = 1
    try:
        rc = main()
    finally:
        return_to_launcher()
    sys.exit(rc)
