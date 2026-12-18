#!/usr/bin/env python3
"""
Net Scan -- nmap app for the 128x128 LCD HAT.

Finds live hosts on the Pi's local network with nmap, then scans open
ports on a host you pick.

Controls:
  UP/DOWN   Move / scroll
  OK        Select / scan
  KEY3      Back / stop / exit
"""

import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont

LOOT_DIR = "/home/amarpi/nmap_loot"
NMAP = "/usr/bin/nmap"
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


# ------------------------- backend -------------------------

def local_cidr():
    try:
        out = subprocess.run(["/usr/sbin/ip", "-4", "-o", "addr", "show"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=5, text=True).stdout
    except Exception:
        return None
    best = None
    for line in out.splitlines():
        m = re.search(r"^\d+:\s+(\S+)\s+inet\s+(\d+\.\d+\.\d+\.\d+)/(\d+)", line)
        if not m:
            continue
        dev, ip, prefix = m.group(1), m.group(2), int(m.group(3))
        if dev == "lo" or dev.startswith("docker"):
            continue
        if ip.startswith("172.17.") or ip.startswith("169.254."):
            continue
        if dev == "wlan0":
            best = (ip, prefix, dev)
            break
        if best is None:
            best = (ip, prefix, dev)
    if not best:
        return None
    ip, prefix, dev = best
    try:
        n = ip.split(".")
        net = ((int(n[0]) << 24) | (int(n[1]) << 16) | (int(n[2]) << 8) | int(n[3]))
        mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
        base = net & mask
        cidr = "%d.%d.%d.%d/%d" % ((base >> 24) & 255, (base >> 16) & 255,
                                   (base >> 8) & 255, base & 255, prefix)
    except Exception:
        cidr = ip + "/24"
    return {"cidr": cidr, "ip": ip, "prefix": prefix, "dev": dev}


def kill_proc(p):
    if p is None:
        return
    try:
        if p.poll() is None:
            p.kill()
            try:
                p.wait(timeout=3)
            except Exception:
                pass
    except Exception:
        pass


def ping_scan(cidr, log_path, tick=None, stop_check=None):
    os.makedirs(LOOT_DIR, exist_ok=True)
    hosts = []
    try:
        f = open(log_path, "w")
    except Exception:
        return hosts
    proc = subprocess.Popen(
        [NMAP, "-sn", "-T4", cidr],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        errors="replace")
    t0 = time.time()
    try:
        while True:
            if stop_check and stop_check():
                break
            line = proc.stdout.readline()
            if not line:
                if proc.poll() is not None:
                    break
                time.sleep(0.05)
                continue
            f.write(line)
            f.flush()
            m = re.search(r"Nmap scan report for (.+?)(?:\s+\((\d+\.\d+\.\d+\.\d+)\))?\s*$",
                          line.rstrip())
            if m:
                name = m.group(1).strip()
                ip = m.group(2)
                if ip is None:
                    ip = name
                    name = ""
                if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
                    hosts.append({"ip": ip, "name": name})
                    if tick:
                        tick(len(hosts), ip)
    finally:
        kill_proc(proc)
        try:
            f.close()
        except Exception:
            pass
    return hosts


def port_scan(ip, log_path):
    os.makedirs(LOOT_DIR, exist_ok=True)
    ports = []
    try:
        f = open(log_path, "w")
    except Exception:
        return ports
    try:
        res = subprocess.run([NMAP, "-F", "-T4", "--open", ip],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             timeout=45, text=True, errors="replace")
        out = res.stdout or ""
        f.write(out)
    except Exception as e:
        out = str(e)
    finally:
        try:
            f.close()
        except Exception:
            pass
    for line in out.splitlines():
        m = re.match(r"^\s*(\d+)/(tcp|udp)\s+open\s*(\S*)", line)
        if m:
            ports.append("%s/%s %s" % (m.group(1), m.group(2), m.group(3)))
    return ports


# ------------------------- LCD -------------------------

def base_img(title, accent=ACCENT):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=EDGE)
    d.text((W // 2, 10), title, font=font(10), fill=accent, anchor="mm")
    d.line([(8, 19), (W - 9, 19)], fill=EDGE)
    return img, d


def draw_list(title, items, sel, footer, accent=ACCENT):
    img, d = base_img(title, accent)
    n = len(items)
    rows = min(MENU_ROWS, n) if n else 0
    top = 0
    if sel >= rows and rows:
        top = sel - rows + 1
    if top > n - rows:
        top = max(0, n - rows)
    y0 = 23
    row_h = 22
    for r in range(rows):
        i = top + r
        y = y0 + r * (row_h + 2)
        box = [4, y, W - 5, y + row_h - 1]
        mid = y + row_h // 2
        label = str(items[i])[:18]
        if i == sel:
            d.rounded_rectangle(box, radius=5, fill=SEL_BG, outline=EDGE)
            d.text((W // 2, mid), label, font=font(9), fill=SEL_TEXT, anchor="mm")
        else:
            d.rounded_rectangle(box, radius=5, fill=PANEL, outline=EDGE)
            d.text((W // 2, mid), label, font=font(9), fill=TEXT, anchor="mm")
    if not n:
        d.text((W // 2, 64), "Nothing found", font=font(9), fill=WARN, anchor="mm")
    d.text((W // 2, 121), footer[:22], font=font(7, bold=False), fill=DIM, anchor="mm")
    return img


def draw_msg(title, lines, color=WARN):
    img, d = base_img(title, color)
    y = 31
    for text in lines[:6]:
        d.text((W // 2, y), str(text)[:22], font=font(8, bold=False),
               fill=TEXT, anchor="mm")
        y += 13
    return img


def draw_busy(title, line1, line2):
    img, d = base_img(title, WARN)
    d.text((W // 2, 40), str(line1)[:20], font=font(9), fill=TEXT, anchor="mm")
    d.text((W // 2, 60), str(line2)[:20], font=font(8, bold=False),
           fill=DIM, anchor="mm")
    d.text((W // 2, 100), "KEY3 = stop", font=font(7, bold=False),
           fill=DIM, anchor="mm")
    return img


def main():
    import RPi.GPIO as GPIO
    import LCD_1in44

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

    def show(img):
        lcd.LCD_ShowImage(img, 0, 0)

    print("nmap_ui start", flush=True)
    hosts = []
    ports = []
    host_sel = 0
    state = "menu"
    dirty = True
    info = local_cidr()
    cidr = info["cidr"] if info else None
    dev = info["dev"] if info else "?"
    scan_saved = ""
    port_saved = ""

    try:
        while True:
            if state == "menu":
                if dirty:
                    items = [
                        "Scan %s" % (cidr or "no net"),
                        "Scan ports",
                        "Exit",
                    ]
                    show(draw_list("NET SCAN", items, 0,
                                   "dev %s OK=go" % dev[:8], ACCENT))
                    dirty = False
                b = read_btn()
                if b == "KEY3":
                    break
                if b == "OK":
                    if not cidr:
                        show(draw_msg("NO NETWORK", ["No IPv4 address", "KEY3 = back"]))
                        while read_btn() != "KEY3":
                            time.sleep(0.05)
                        dirty = True
                    else:
                        state = "pingscan"
                        dirty = True
                time.sleep(0.04)

            elif state == "pingscan":
                show(draw_busy("PING SCAN", cidr, "nmap -sn -T4"))
                ts = int(time.time())
                scan_saved = os.path.join(LOOT_DIR, "hosts_%d.txt" % ts)
                last_ui = [0.0]

                def tick(n, ip):
                    now = time.time()
                    if now - last_ui[0] > 0.5:
                        last_ui[0] = now
                        show(draw_busy("PING SCAN", "%d hosts" % n, ip))

                hosts = ping_scan(cidr, scan_saved, tick=tick,
                                  stop_check=key3_down)
                while key3_down():
                    time.sleep(0.05)
                host_sel = 0
                state = "hosts"
                dirty = True

            elif state == "hosts":
                if dirty:
                    items = []
                    for h in hosts:
                        label = h["name"] or h["ip"]
                        items.append(label[:18])
                    show(draw_list("HOSTS %d" % len(hosts), items, host_sel,
                                   "OK=scan K3=menu", ACCENT))
                    dirty = False
                b = read_btn()
                if b == "KEY3":
                    state = "menu"
                    dirty = True
                elif b == "UP" and hosts:
                    host_sel = (host_sel - 1) % len(hosts)
                    dirty = True
                elif b == "DOWN" and hosts:
                    host_sel = (host_sel + 1) % len(hosts)
                    dirty = True
                elif b == "OK" and hosts:
                    state = "portscan"
                    dirty = True
                time.sleep(0.04)

            elif state == "portscan":
                h = hosts[host_sel]
                show(draw_busy("PORT SCAN", h["ip"], "nmap -F --open"))
                ts = int(time.time())
                port_saved = os.path.join(LOOT_DIR, "ports_%s_%d.txt" % (
                    h["ip"].replace(".", "_"), ts))
                ports = port_scan(h["ip"], port_saved)
                state = "ports"
                dirty = True
                port_sel = 0

            elif state == "ports":
                h = hosts[host_sel]
                if dirty:
                    items = ports if ports else ["No open ports"]
                    show(draw_list("%s" % h["ip"], items, 0,
                                   "%d ports OK=back" % len(ports), ACCENT))
                    dirty = False
                b = read_btn()
                if b == "KEY3" or b == "OK":
                    state = "hosts"
                    dirty = True
                time.sleep(0.04)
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
        print("nmap_ui exited", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
