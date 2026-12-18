#!/usr/bin/env python3
"""
BadUSB -- LCD HAT app (launcher item).

Runs Ducky Script files from /home/amarpi/badusb/scripts through the Pi 4
USB-C port as a real USB HID keyboard (BadUSB).

Controls:
  UP/DOWN      Move selection
  OK           Run the selected script
  KEY1         Retry USB gadget setup
  KEY3         Back / stop the running script / exit
"""

import os
import sys
import time
import subprocess

from PIL import Image, ImageDraw, ImageFont

APP_DIR = "/home/amarpi/lcdhat"
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
SCRIPT_DIR = "/home/amarpi/badusb/scripts"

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
SEL_BG = (58, 5, 8)
SEL_TEXT = (182, 255, 176)

PINS = {
    "UP": 6, "DOWN": 19, "LEFT": 5, "RIGHT": 26,
    "OK": 13, "KEY1": 21, "KEY2": 20, "KEY3": 16,
}
MENU_ROWS = 4

_fonts = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
        except Exception:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def list_scripts():
    out = []
    try:
        names = sorted(os.listdir(SCRIPT_DIR))
    except Exception:
        return out
    for n in names:
        low = n.lower()
        if low.endswith(".txt") or low.endswith(".duck"):
            out.append(n)
    return out


def short_name(name, width=16):
    stem = name
    for ext in (".txt", ".duck", ".TXT", ".DUCK"):
        if stem.endswith(ext):
            stem = stem[:-len(ext)]
            break
    return stem[:width]


def draw_menu(scripts, sel, gadget_ok, msg):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 10), "BADUSB", font=font(11), fill=ACCENT, anchor="mm")
    d.line([(8, 19), (W - 9, 19)], fill=EDGE)
    if not gadget_ok:
        d.text((W // 2, 27), "OTG off - OK to setup", font=font(8, bold=False),
               fill=WARN, anchor="mm")
        y0 = 36
        rows = 3
    else:
        y0 = 23
        rows = MENU_ROWS

    n = len(scripts)
    if n == 0:
        d.text((W // 2, 64), "No scripts", font=font(10), fill=WARN, anchor="mm")
        d.text((W // 2, 80), "/home/amarpi/badusb/scripts",
               font=font(7, bold=False), fill=DIM, anchor="mm")
    else:
        rows = min(rows, n)
        top = 0
        if sel >= rows:
            top = sel - rows + 1
        if top > n - rows:
            top = max(0, n - rows)
        row_h = 22 if gadget_ok else 23
        for r in range(rows):
            i = top + r
            y = y0 + r * (row_h + 2)
            box = [4, y, W - 5, y + row_h - 1]
            mid = y + row_h // 2
            label = short_name(scripts[i], 17)
            if i == sel:
                d.rounded_rectangle(box, radius=5, fill=SEL_BG, outline=EDGE)
                d.text((W // 2, mid), label, font=font(10),
                       fill=SEL_TEXT, anchor="mm")
            else:
                d.rounded_rectangle(box, radius=5, fill=PANEL, outline=EDGE)
                d.text((W // 2, mid), label, font=font(10), fill=TEXT, anchor="mm")

    if n > 0:
        d.text((W // 2, 121), "%d/%d OK=run K3=exit" % (sel + 1, n),
               font=font(7, bold=False), fill=DIM, anchor="mm")
    else:
        d.text((W // 2, 121), "KEY3 = exit", font=font(8, bold=False),
               fill=DIM, anchor="mm")
    return img


def draw_run(name, line, total, text, status):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 10), "BADUSB RUN", font=font(10), fill=ACCENT, anchor="mm")
    d.line([(8, 19), (W - 9, 19)], fill=EDGE)
    color = ACCENT if status == "typing" else (BAD if status == "error" else WARN)
    d.text((W // 2, 32), short_name(name, 18), font=font(10), fill=TEXT, anchor="mm")
    if total:
        d.text((W // 2, 50), "line %d/%d" % (line, total), font=font(9, bold=False),
               fill=color, anchor="mm")
    else:
        d.text((W // 2, 50), status, font=font(9, bold=False), fill=color, anchor="mm")
    d.text((W // 2, 68), (text or "")[:20], font=font(8, bold=False),
           fill=DIM, anchor="mm")
    d.text((W // 2, 100), "KEY3 = stop" if status == "typing" else "",
           font=font(8, bold=False), fill=DIM, anchor="mm")
    return img


def draw_msg(title, lines, color=WARN):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 12), title, font=font(11), fill=color, anchor="mm")
    d.line([(8, 22), (W - 9, 22)], fill=EDGE)
    y = 34
    for text in lines[:6]:
        d.text((W // 2, y), str(text)[:22], font=font(8, bold=False),
               fill=TEXT, anchor="mm")
        y += 13
    return img


OTG_LINE = "dtoverlay=dwc2,dr_mode=peripheral"
BOOT_CFGS = ("/boot/firmware/config.txt", "/boot/config.txt")


def _boot_cfg():
    """Return the active boot config path, or None."""
    for path in BOOT_CFGS:
        try:
            with open(path, "r", errors="replace") as f:
                text = f.read()
            if "arm_boost" in text or "dtparam" in text or "dtoverlay" in text:
                return path
        except OSError:
            continue
    return None


def otg_enabled():
    path = _boot_cfg()
    if not path:
        return False
    try:
        with open(path, "r", errors="replace") as f:
            return any(line.strip() == OTG_LINE for line in f)
    except OSError:
        return False


def enable_otg():
    """Add the dwc2 peripheral overlay to the boot config. Returns (ok, msg)."""
    path = _boot_cfg()
    if not path:
        return False, "No boot config.txt"
    if otg_enabled():
        return True, "Already enabled"
    try:
        backup = "%s.bak-badusb-%s" % (path, time.strftime("%Y%m%d-%H%M%S"))
        with open(path, "rb") as src, open(backup, "wb") as dst:
            dst.write(src.read())
        with open(path, "a") as f:
            f.write("\n[all]\n%s\n" % OTG_LINE)
        print("otg enabled in %s (backup %s)" % (path, backup), flush=True)
        return True, "Enabled"
    except Exception as e:
        print("otg enable failed: %s" % e, flush=True)
        return False, "Enable failed"


def reboot_pi():
    print("badusb: rebooting for OTG mode", flush=True)
    try:
        subprocess.Popen(["/usr/bin/systemd-run", "--quiet", "--collect",
                          "--on-active=1", "/usr/bin/systemctl", "reboot"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except Exception as e:
        print("reboot schedule failed: %s" % e, flush=True)


def show(lcd, img):
    lcd.LCD_ShowImage(img, 0, 0)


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


def preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    frames = [
        draw_menu(["01_notepad_hello.txt", "02_lock_workstation.txt",
                   "03_open_url_run.txt", "04_cmd_echo.txt", "05_alt_tab_twice.txt"],
                  0, True, ""),
        draw_menu(["01_notepad_hello.txt", "02_lock_workstation.txt",
                   "03_open_url_run.txt", "04_cmd_echo.txt", "05_alt_tab_twice.txt"],
                  4, True, ""),
        draw_menu(["01_notepad_hello.txt", "02_lock_workstation.txt"],
                  0, False, "OTG device mode is off"),
        draw_run("01_notepad_hello.txt", 7, 12, "STRING Hello from Pi BadUSB", "typing"),
        draw_msg("OTG ENABLED", [
            "Reboot needed",
            "Power Pi via 5V GPIO",
            "OK = reboot now",
            "KEY3 = back",
        ]),
    ]
    gap = 4
    sheet = Image.new("RGB", (len(frames) * W + (len(frames) - 1) * gap, H),
                      (80, 80, 80))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * (W + gap), 0))
    path = os.path.join(out_dir, "badusb_preview.png")
    sheet.save(path)
    print("preview saved:", path, flush=True)


def main():
    import RPi.GPIO as GPIO
    import LCD_1in44
    import badusb_gadget as gadget
    import ducky

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in PINS.values():
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    lcd = LCD_1in44.LCD()
    lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
    lcd.LCD_Clear()

    last_btn_name = None
    last_btn_time = 0.0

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

    def key3_down():
        return GPIO.input(PINS["KEY3"]) == 0

    gadget_ok, gadget_msg = gadget.gadget_up()
    print("gadget:", gadget_ok, gadget_msg, flush=True)

    scripts = list_scripts()
    sel = 0
    dirty = True
    running = False

    def draw_current():
        if gadget_ok:
            show(lcd, draw_menu(scripts, sel, True, gadget_msg))
        else:
            show(lcd, draw_menu(scripts, sel, False, gadget_msg))

    try:
        while True:
            if dirty:
                draw_current()
                dirty = False
            b = read_btn()
            if b == "KEY3":
                break
            if b == "UP" and scripts:
                sel = (sel - 1) % len(scripts)
                dirty = True
            elif b == "DOWN" and scripts:
                sel = (sel + 1) % len(scripts)
                dirty = True
            elif b == "KEY1":
                gadget_ok, gadget_msg = gadget.gadget_up()
                print("gadget retry:", gadget_ok, gadget_msg, flush=True)
                dirty = True
            elif b == "OK" and scripts and not running:
                if not gadget_ok:
                    if not otg_enabled():
                        ok, msg = enable_otg()
                        print("otg auto-enable:", ok, msg, flush=True)
                    if otg_enabled():
                        show(lcd, draw_msg("OTG ENABLED", [
                            "Reboot needed",
                            "Power Pi via 5V GPIO",
                            "OK = reboot now",
                            "KEY3 = back",
                        ]))
                        time.sleep(0.2)
                        while True:
                            nb = read_btn()
                            if nb == "OK":
                                reboot_pi()
                                while True:
                                    time.sleep(0.2)
                            if nb == "KEY3":
                                break
                            time.sleep(0.05)
                        dirty = True
                        continue
                    show(lcd, draw_msg("OTG ERROR", [
                        gadget_msg[:22],
                        "Power via GPIO 5V",
                        "KEY3 = back",
                    ]))
                    time.sleep(0.2)
                    while read_btn() != "KEY3":
                        time.sleep(0.05)
                    dirty = True
                    continue
                name = scripts[sel]
                path = os.path.join(SCRIPT_DIR, name)
                try:
                    with open(path, "r", errors="replace") as f:
                        text = f.read()
                except Exception as e:
                    show(lcd, draw_msg("READ ERROR", [str(e)[:22], "KEY3 = back"]))
                    time.sleep(0.2)
                    while read_btn() != "KEY3":
                        time.sleep(0.05)
                    dirty = True
                    continue

                running = True
                state = {"line": 0, "total": 0, "last_draw": 0.0}

                def emit(mod, key):
                    if key:
                        gadget.send_report(fd, mod, key)

                def progress(line, total, raw):
                    state["line"] = line
                    state["total"] = total
                    now = time.time()
                    if now - state["last_draw"] >= 0.08:
                        state["last_draw"] = now
                        show(lcd, draw_run(name, line, total, raw, "typing"))

                status = "done"
                err = None
                fd = None
                try:
                    fd = gadget.open_hid()
                    show(lcd, draw_run(name, 0, 0, "starting", "typing"))
                    ducky.run_script(
                        text, emit,
                        sleep=lambda s: (time.sleep(s), ),
                        should_stop=key3_down,
                        progress=progress,
                    )
                except ducky.StopScript:
                    status = "stopped"
                except Exception as e:
                    status = "error"
                    err = str(e)
                finally:
                    if fd is not None:
                        try:
                            os.write(fd, bytes(8))
                            os.close(fd)
                        except Exception:
                            pass
                running = False
                print("script %s: %s %s" % (name, status, err or ""), flush=True)
                if status == "done":
                    show(lcd, draw_run(name, state["line"], state["total"],
                                       "finished", "done"))
                elif status == "stopped":
                    show(lcd, draw_run(name, state["line"], state["total"],
                                       "stopped", "stopped"))
                else:
                    show(lcd, draw_msg("SCRIPT ERROR", [
                        (err or "failed")[:22], "KEY3 = back"]))
                time.sleep(0.8)
                dirty = True
                # Wait for KEY3 release if it was used to stop.
                while key3_down():
                    time.sleep(0.05)
            time.sleep(0.04)
    finally:
        try:
            gadget.gadget_down()
        except Exception:
            pass
        try:
            lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
            lcd.LCD_Clear()
        except Exception:
            pass
        try:
            GPIO.cleanup()
        except Exception:
            pass
        print("badusb exited", flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
        sys.exit(0)
    rc = 1
    try:
        rc = main()
    finally:
        return_to_launcher()
    sys.exit(rc)
