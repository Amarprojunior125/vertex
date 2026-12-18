#!/usr/bin/env python3
"""
Vertex Payload -- ESP32-DIV v2 bridge control
================================================
Uses every part of the CiferTech ESP32-DIV v2 from Vertex over USB:
  - CC1101 sub-GHz (VXC1 v2 protocol: all existing SDR/CC1101 payloads work)
  - 3x nRF24L01 2.4 GHz energy scan
  - 2.8" LCD text mirror + status bar on the DIV
  - 5 DIV buttons (UP/DOWN/LEFT/RIGHT/OK) act like the Pi HAT buttons
  - IR receiver / IR LED raw capture + replay
  - 4x NeoPixel LEDs, battery voltage, touch read

Controls:
  UP/DOWN      Move selection (Pi HAT or DIV buttons)
  OK           Open item / confirm
  KEY1         IR replay (in IR screen)
  KEY3 / LEFT  Back or exit
"""

import os
import sys
import time

sys.path.append(os.path.abspath(os.path.join(__file__, "..", "..", "..")))

import RPi.GPIO as GPIO
import LCD_1in44
from PIL import Image, ImageDraw, ImageFont
from payloads._display_helper import ScaledDraw, scaled_font
from payloads._input_helper import get_button
from payloads._esp32div import detect_div

PINS = {
    "UP": 6, "DOWN": 19, "LEFT": 5, "RIGHT": 26,
    "OK": 13, "KEY1": 21, "KEY2": 20, "KEY3": 16,
}
GPIO.setmode(GPIO.BCM)
for _p in PINS.values():
    GPIO.setup(_p, GPIO.IN, pull_up_down=GPIO.PUD_UP)

LCD = LCD_1in44.LCD()
LCD.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
W, H = LCD.width, LCD.height

try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 10)
    FONT_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 8)
    FONT_XS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 7)
except Exception:
    FONT = scaled_font(9)
    FONT_SM = scaled_font(7)
    FONT_XS = scaled_font(6)

ITEMS = [
    ("Status", "status"),
    ("2.4G nRF scan", "nrf"),
    ("Buttons test", "buttons"),
    ("IR capture", "ir"),
    ("LED test", "led"),
    ("Sub-GHz info", "subghz"),
]


def show_pi(title, lines, accent="#00E5FF"):
    img = Image.new("RGB", (W, H), "#000")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 13), fill="#0a1a2a")
    d.text((3, 1), title[:20], font=FONT_SM, fill=accent)
    y = 15
    for item in lines:
        if isinstance(item, tuple):
            text, color = item
        else:
            text, color = item, "#E6EEF5"
        d.text((3, y), str(text)[:21], font=FONT, fill=color)
        y += 11
        if y > H - 9:
            break
    LCD.LCD_ShowImage(img, 0, 0)


def get_any_button(div):
    """Pi HAT button first, then DIV button. DIV LEFT acts as KEY3 (back)."""
    b = get_button(PINS, GPIO)
    if b:
        return b
    if div is not None:
        try:
            db = div.poll_button()
        except Exception:
            db = None
        if db:
            if db == "LEFT":
                return "KEY3"
            return db
    return None


def mirror(div, title, lines):
    if div is None:
        return
    try:
        div.set_screen(title, lines)
    except Exception:
        pass


def screen_status(div):
    lines = []
    try:
        sysd = div.sys_info()
        nrf = div.nrf_status()
        cc = div.info()
        try:
            sd = div.sd_info()
            sd_txt = (f"SD {sd['size_mb']} MB" if sd.get("present") else "SD none")
        except Exception:
            sd_txt = "SD n/a"
        bat = sysd.get("battery_mv", 0)
        lines = [
            (f"FW {sysd['fw'][0]}.{sysd['fw'][1]}  up {sysd['uptime']}s", "#FFFFFF"),
            (f"Battery {bat/1000.0:.2f} V", "#00E5FF"),
            (f"CC1101 ver 0x{cc[0]:02X} part 0x{cc[1]:02X}", "#FFFFFF"),
            (f"nRF24 present {nrf[0]} {nrf[1]} {nrf[2]}", "#FFFFFF"),
            (f"PCF ok  {sd_txt}", "#FFFFFF"),
            ("", "#FFFFFF"),
            ("OK / KEY3 = back", "#8A9BA8"),
        ]
    except Exception as e:
        lines = [("DIV error", "#FF4444"), (str(e)[:34], "#FF4444"), ("KEY3 = back", "#8A9BA8")]
    show_pi("DIV Status", lines)
    mirror(div, "ESP32-DIV Status", [x[0] if isinstance(x, tuple) else x for x in lines[:-1]] + ["OK/LEFT = back"])
    while True:
        b = get_any_button(div)
        if b in ("KEY3", "OK"):
            return
        time.sleep(0.05)


def screen_nrf(div):
    last_top = None
    while True:
        b = get_any_button(div)
        if b == "KEY3":
            return
        try:
            data = div.nrf_scan(rounds=4)
        except Exception as e:
            show_pi("2.4G nRF", [("scan failed", "#FF4444"), (str(e)[:34], "#FF4444"), ("KEY3 = back", "#8A9BA8")])
            time.sleep(0.4)
            continue

        top = sorted(range(126), key=lambda i: data[i], reverse=True)[:5]
        peak = max(data) if data else 0
        img = Image.new("RGB", (W, H), "#000")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 13), fill="#0a1a2a")
        d.text((3, 1), "nRF24 2.4GHz", font=FONT_SM, fill="#00E5FF")
        base = H - 22
        for ch, v in enumerate(data[:126]):
            h = int((v / max(1, peak)) * (base - 16))
            if h > 0:
                col = "#00E5FF" if v < peak * 0.7 else ("#FFD700" if v < peak * 0.9 else "#FF4444")
                d.rectangle((ch, base - h, ch, base - 1), fill=col)
        d.line((0, base, W, base), fill="#334455")
        d.text((3, H - 10), f"peak ch{top[0]} {peak}", font=FONT_XS, fill="#8A9BA8")
        LCD.LCD_ShowImage(img, 0, 0)

        mirror_lines = [
            "2.4 GHz nRF24 scan (0-125)",
            "Peak channel: %d (%d hits)" % (top[0], peak),
            "Top: " + " ".join("ch%d:%d" % (c, data[c]) for c in top[:4]),
            "radios: %d of 3" % (sum(1 for x in div.nrf_status() if x)),
            "KEY3 / LEFT = back",
        ]
        key = tuple(mirror_lines)
        if key != last_top:
            mirror(div, "ESP32-DIV 2.4G SCAN", mirror_lines)
            last_top = key
        time.sleep(0.1)


def screen_buttons(div):
    while True:
        b = get_any_button(div)
        if b == "KEY3":
            return
        try:
            m = div.buttons()
        except Exception:
            m = 0
        names = []
        for bit, name in ((1, "UP"), (2, "DOWN"), (4, "LEFT"), (8, "RIGHT"), (16, "OK")):
            if m & bit:
                names.append(name)
        show_pi("DIV Buttons", [
            (f"Raw mask: 0x{m:02X}", "#FFFFFF"),
            (("DIV: " + " ".join(names)) if names else "Press DIV buttons", "#00E5FF"),
            ("", "#FFFFFF"),
            ("UP/DN/L/R/OK on DIV", "#8A9BA8"),
            ("KEY3 / LEFT = back", "#8A9BA8"),
        ])
        mirror(div, "ESP32-DIV BUTTONS", [
            "Raw mask: 0x%02X" % m,
            "Pressed: " + (" ".join(names) if names else "(none)"),
            "", "Press a DIV button", "Look at Pi LCD", "KEY3 / LEFT = back",
        ])
        time.sleep(0.08)


def screen_ir(div):
    last = []
    while True:
        show_pi("IR Capture", [("Listening 2.5s...", "#00E5FF"), (f"last: {len(last)} edges", "#8A9BA8"), ("KEY3 = back", "#8A9BA8")])
        try:
            durs = div.ir_rx(2500, 20)
            if len(durs) > 4:
                last = durs
        except Exception:
            pass
        lines = [
            (f"Edges: {len(last)}", "#FFFFFF"),
            ((" ".join(str(x) for x in last[:4])[:21] + "...") if last else "No IR seen", "#00E5FF"),
            ("OK/KEY1 = replay", "#8A9BA8"),
            ("KEY3 = back", "#8A9BA8"),
        ]
        show_pi("IR Capture", lines)
        mirror(div, "ESP32-DIV IR", [
            "Edges captured: %d" % len(last),
            ("Raw: " + " ".join(str(x) for x in last[:6])) if last else "No IR signal seen",
            "", "Point remote at DIV IR", "OK on DIV/Pi = replay", "KEY3 / LEFT = back",
        ])
        deadline = time.time() + 2.0
        while time.time() < deadline:
            b = get_any_button(div)
            if b == "KEY3":
                return
            if b in ("OK", "KEY1") and last:
                try:
                    div.ir_tx(last)
                    show_pi("IR Capture", [(f"Replayed {len(last)}", "#00FF88"), ("edges", "#00FF88")])
                except Exception as e:
                    show_pi("IR Capture", [("Replay failed", "#FF4444"), (str(e)[:34], "#FF4444")])
                time.sleep(0.3)
                break
            if b:
                break
            time.sleep(0.05)


def screen_led(div):
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 180, 0)]
    i = 0
    while True:
        b = get_any_button(div)
        if b == "KEY3":
            try:
                for k in range(4):
                    div.neopixel(k, 0, 0, 0)
            except Exception:
                pass
            return
        try:
            for k in range(4):
                div.neopixel(k, *((colors[i][0], colors[i][1], colors[i][2]) if k == (i % 4) else (0, 0, 0)))
        except Exception:
            pass
        show_pi("NeoPixel", [(f"LED {i % 4} colour", "#FFFFFF"), ("KEY3 = back", "#8A9BA8")])
        mirror(div, "ESP32-DIV LED", ["NeoPixel 4 LEDs", "Testing one by one", "KEY3 / LEFT = back"])
        i += 1
        time.sleep(0.5)


def screen_subghz(div):
    try:
        cc = div.info()
        lines = [
            (f"VERSION 0x{cc[0]:02X}", "#FFFFFF"),
            (f"PARTNUM 0x{cc[1]:02X}", "#FFFFFF"),
            (f"GDO0 {cc[2]}  GDO2 {cc[3]}", "#FFFFFF"),
            ("", "#FFFFFF"),
            ("CC1101 is USB VXC1 v2", "#00FF88"),
            ("Use SDR menu payloads", "#8A9BA8"),
            ("OK / KEY3 = back", "#8A9BA8"),
        ]
    except Exception as e:
        lines = [("CC1101 error", "#FF4444"), (str(e)[:34], "#FF4444"), ("KEY3 = back", "#8A9BA8")]
    show_pi("Sub-GHz", lines)
    mirror(div, "ESP32-DIV CC1101", [x[0] if isinstance(x, tuple) else x for x in lines[:-1]] + ["OK/LEFT = back"])
    while True:
        b = get_any_button(div)
        if b in ("KEY3", "OK"):
            return
        time.sleep(0.05)


def main():
    show_pi("ESP32-DIV", [("Connecting...", "#00E5FF"), ("/dev/ttyACM0", "#8A9BA8")])
    div = detect_div()
    if div is None:
        show_pi("ESP32-DIV", [
            ("Not found", "#FF4444"),
            ("Check USB-C port", "#FFFFFF"),
            ("and bridge firmware", "#FFFFFF"),
            ("KEY3 = exit", "#8A9BA8"),
        ])
        while get_button(PINS, GPIO) != "KEY3":
            time.sleep(0.05)
        LCD.LCD_Clear()
        GPIO.cleanup()
        return 1

    sel = 0
    shown_sel = -1
    try:
        while True:
            if sel != shown_sel:
                show_pi("ESP32-DIV", [(("> " if i == sel else "  ") + name, "#00E5FF" if i == sel else "#E6EEF5") for i, (name, _) in enumerate(ITEMS)] + [("KEY3 = exit", "#8A9BA8")])
                mirror_lines = ["Select tool:"]
                mirror_lines += [("> " if i == sel else "  ") + name for i, (name, _) in enumerate(ITEMS)]
                mirror_lines += ["", "DIV: UP/DN OK", "LEFT = exit"]
                mirror(div, "ESP32-DIV BRIDGE", mirror_lines)
                shown_sel = sel
            b = get_any_button(div)
            if b == "KEY3":
                break
            if b in ("UP",):
                sel = (sel - 1) % len(ITEMS)
            elif b in ("DOWN",):
                sel = (sel + 1) % len(ITEMS)
            elif b in ("OK",):
                action = ITEMS[sel][1]
                if action == "status":
                    screen_status(div)
                elif action == "nrf":
                    screen_nrf(div)
                elif action == "buttons":
                    screen_buttons(div)
                elif action == "ir":
                    screen_ir(div)
                elif action == "led":
                    screen_led(div)
                elif action == "subghz":
                    screen_subghz(div)
                shown_sel = -1
            time.sleep(0.04)
    finally:
        try:
            div.lcd_clear()
            div.close()
        except Exception:
            pass
        LCD.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
        LCD.LCD_Clear()
        GPIO.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
