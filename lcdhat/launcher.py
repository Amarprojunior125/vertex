#!/usr/bin/env python3
"""Simple LCD launcher for the Waveshare 1.44inch LCD HAT (128x128).

Choose Vertex, Fennec (Pwnagotchi) and other tools.
Fennec shows a mode screen first: Manual (default, no attacks) or AI mode
(auto mode with Wi-Fi attacks and adaptive channel strategy).
Controls: up/down/left/right move, press or KEY1 opens, KEY3 goes back.
"""
import os
import sys
import time
import subprocess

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
SEL_BG = (58, 5, 8)
SEL_TEXT = (182, 255, 176)

FENNEC_MODES = [
    {"name": "Manual", "note": "no attacks", "unit": "pwnagotchi-manual.service"},
    {"name": "AI mode", "note": "Wi-Fi attacks", "unit": "pwnagotchi.service"},
]

APPS = [
    {"name": "Vertex", "unit": "vertex.service"},
    {"name": "Fennec", "modes": FENNEC_MODES},
    {"name": "BadUSB", "unit": "badusb.service"},
    {"name": "Ethernet", "unit": "ethernet.service"},
    {"name": "Pentest", "unit": "pentest.service"},
    {"name": "Pi Monitor", "unit": "pi-monitor.service"},
]
STOP_UNITS = (
    "pwnagotchi-manual.service",
    "pwnagotchi.service",
    "bettercap.service",
    "badusb.service",
    "ethernet.service",
    "pentest.service",
    "pi-monitor.service",
    "vertex.service",
)
MENU_ROWS = 3

# Waveshare 1.44inch LCD HAT buttons (BCM numbers, active low)
BTN = {
    "up": 6,
    "down": 19,
    "left": 5,
    "right": 26,
    "press": 13,
    "key1": 21,
    "key2": 20,
    "key3": 16,
}

_fonts = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
        except Exception:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def draw_menu(sel):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 11), "SELECT TOOL", font=font(11), fill=ACCENT, anchor="mm")
    d.line([(8, 21), (W - 9, 21)], fill=EDGE)

    n = len(APPS)
    rows = min(n, MENU_ROWS)
    top = 0
    if sel >= MENU_ROWS:
        top = sel - MENU_ROWS + 1
    if top > n - rows:
        top = max(0, n - rows)

    y0 = 25
    row_h = 27
    gap = 3
    for r in range(rows):
        i = top + r
        app = APPS[i]
        y = y0 + r * (row_h + gap)
        box = [4, y, W - 5, y + row_h - 1]
        mid = y + row_h // 2
        if i == sel:
            d.rounded_rectangle(box, radius=6, fill=SEL_BG, outline=EDGE)
            d.text((W // 2, mid), app["name"], font=font(13), fill=SEL_TEXT, anchor="mm")
            d.polygon([(10, mid - 5), (16, mid), (10, mid + 5)], fill=ACCENT)
            d.polygon([(W - 11, mid - 5), (W - 17, mid), (W - 11, mid + 5)], fill=ACCENT)
        else:
            d.rounded_rectangle(box, radius=6, fill=PANEL, outline=EDGE)
            d.text((W // 2, mid), app["name"], font=font(13), fill=TEXT, anchor="mm")

    if n > MENU_ROWS:
        d.text((W // 2, 121), "%d/%d  UP/DN  PRESS" % (sel + 1, n), font=font(8, bold=False), fill=DIM, anchor="mm")
    else:
        d.text((W // 2, 120), "UP/DN  PRESS=OPEN", font=font(9, bold=False), fill=DIM, anchor="mm")
    return img


def draw_opening(name):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 46), "Opening", font=font(13), fill=DIM, anchor="mm")
    d.text((W // 2, 72), name, font=font(14), fill=ACCENT, anchor="mm")
    d.text((W // 2, 98), "please wait ...", font=font(9, bold=False), fill=DIM, anchor="mm")
    return img


def draw_fennec_mode(sel):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 11), "FENNEC MODE", font=font(11), fill=ACCENT, anchor="mm")
    d.line([(8, 21), (W - 9, 21)], fill=EDGE)

    row_h = 36
    gap = 6
    y0 = 28
    for r, mode in enumerate(FENNEC_MODES):
        y = y0 + r * (row_h + gap)
        box = [4, y, W - 5, y + row_h - 1]
        if r == sel:
            d.rounded_rectangle(box, radius=6, fill=SEL_BG, outline=EDGE)
            d.text((W // 2, y + 12), mode["name"], font=font(13), fill=SEL_TEXT, anchor="mm")
            d.text((W // 2, y + 27), mode["note"], font=font(8, bold=False), fill=SEL_TEXT, anchor="mm")
        else:
            d.rounded_rectangle(box, radius=6, fill=PANEL, outline=EDGE)
            d.text((W // 2, y + 12), mode["name"], font=font(13), fill=TEXT, anchor="mm")
            d.text((W // 2, y + 27), mode["note"], font=font(8, bold=False), fill=DIM, anchor="mm")

    d.text((W // 2, 116), "PRESS=GO  KEY3=BACK", font=font(8, bold=False), fill=DIM, anchor="mm")
    return img


def show(lcd, img):
    lcd.LCD_ShowImage(img, 0, 0)


def run_systemctl(*args):
    cmd = ["/usr/bin/systemctl"] + list(args)
    print("+ " + " ".join(cmd), flush=True)
    try:
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    except Exception as e:
        print("systemctl error: %s" % e, flush=True)
        return 1


def stop_other_lcd_apps():
    for unit in STOP_UNITS:
        run_systemctl("stop", unit)


def release_gpio():
    try:
        import RPi.GPIO as GPIO
        GPIO.cleanup()
    except Exception:
        pass


def open_app(lcd, idx, unit=None, label=None):
    app = APPS[idx]
    target = unit or app["unit"]
    show(lcd, draw_opening(label or app["name"]))
    time.sleep(0.35)
    release_gpio()
    for u in STOP_UNITS:
        run_systemctl("stop", u)
    rc = run_systemctl("start", target)
    print("started %s rc=%s" % (target, rc), flush=True)
    sys.exit(0 if rc == 0 else 1)


def preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    frames = [draw_menu(i) for i in range(len(APPS))]
    frames += [draw_fennec_mode(i) for i in range(len(FENNEC_MODES))]
    frames += [draw_opening(a["name"]) for a in APPS]
    gap = 4
    sheet = Image.new("RGB", (len(frames) * W + (len(frames) - 1) * gap, H), (80, 80, 80))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * (W + gap), 0))
    path = os.path.join(out_dir, "preview.png")
    sheet.save(path)
    print("preview saved:", path, flush=True)


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
        return

    import RPi.GPIO as GPIO
    import LCD_1in44

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in BTN.values():
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    # Free the LCD from any other program before we draw.
    stop_other_lcd_apps()
    time.sleep(0.2)

    lcd = LCD_1in44.LCD()
    lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
    lcd.LCD_Clear()

    # Vertex boot splash
    try:
        splash = Image.open("/home/amarpi/lcdhat/vertex_splash.bmp").convert("RGB")
        if splash.size != (W, H):
            splash = splash.resize((W, H))
        show(lcd, splash)
        time.sleep(6.0)
    except Exception as e:
        print("splash skipped: %s" % e, flush=True)

    sel = 0
    mode_sel = 0
    screen = "menu"
    show(lcd, draw_menu(sel))
    print("launcher running", flush=True)

    prev = {k: 1 for k in BTN}
    last_repeat = 0.0

    try:
        while True:
            time.sleep(0.03)
            now = {k: GPIO.input(p) for k, p in BTN.items()}
            events = [k for k in BTN if prev[k] == 1 and now[k] == 0]

            held = now["up"] == 0 or now["down"] == 0 or now["left"] == 0 or now["right"] == 0
            if held:
                t = time.time()
                if t - last_repeat > 0.35:
                    if not any(e in ("up", "down", "left", "right") for e in events):
                        for k in ("up", "down", "left", "right"):
                            if now[k] == 0:
                                events.append(k)
                                break
                    last_repeat = t
            else:
                last_repeat = 0.0
            prev = now

            dirty = False
            for ev in events:
                if screen == "fennec":
                    if ev in ("up", "left"):
                        new = (mode_sel - 1) % len(FENNEC_MODES)
                        if new != mode_sel:
                            mode_sel = new
                            dirty = True
                    elif ev in ("down", "right"):
                        new = (mode_sel + 1) % len(FENNEC_MODES)
                        if new != mode_sel:
                            mode_sel = new
                            dirty = True
                    elif ev == "key3":
                        screen = "menu"
                        dirty = True
                    elif ev in ("press", "key1"):
                        mode = FENNEC_MODES[mode_sel]
                        open_app(lcd, sel, unit=mode["unit"], label=mode["name"])
                    continue
                if ev in ("up", "left"):
                    new = (sel - 1) % len(APPS)
                    if new != sel:
                        sel = new
                        dirty = True
                elif ev in ("down", "right"):
                    new = (sel + 1) % len(APPS)
                    if new != sel:
                        sel = new
                        dirty = True
                elif ev in ("press", "key1"):
                    if "modes" in APPS[sel]:
                        screen = "fennec"
                        mode_sel = 0  # always start on Manual
                        dirty = True
                    else:
                        open_app(lcd, sel)
            if dirty:
                if screen == "fennec":
                    show(lcd, draw_fennec_mode(mode_sel))
                else:
                    show(lcd, draw_menu(sel))
    finally:
        release_gpio()


if __name__ == "__main__":
    main()
