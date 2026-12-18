"""Bruce firmware style UI demo for the Waveshare 1.44inch LCD HAT (128x128).
Graphics only. All data is fake. No WiFi/BLE/RF code here.
"""
import os
import sys
import time
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 128, 128
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
_FONTS = {}

BG = (0, 0, 0)
FG = (255, 255, 255)
DIM = (150, 150, 150)


def font(size, bold=True):
    key = (size, bold)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _FONTS[key]


# ---------------------------------------------------------------- icons

def icon_wifi(d, cx, cy, s):
    w = max(2, int(s * 0.09))
    by = cy + int(s * 0.30)
    for k in (0.24, 0.42, 0.60):
        r = int(s * k)
        d.arc([cx - r, by - r, cx + r, by + r], 225, 315, fill=FG, width=w)
    rr = max(2, int(s * 0.07))
    d.ellipse([cx - rr, by - rr, cx + rr, by + rr], fill=FG)


def icon_ble(d, cx, cy, s):
    w = max(2, int(s * 0.09))
    dy = int(s * 0.46)
    dx = int(s * 0.30)
    ly = int(s * 0.17)
    d.line([(cx, cy - dy), (cx, cy + dy)], fill=FG, width=w)
    d.line([(cx - dx, cy + ly), (cx + dx, cy - ly), (cx, cy - dy)], fill=FG, width=w, joint="curve")
    d.line([(cx - dx, cy - ly), (cx + dx, cy + ly), (cx, cy + dy)], fill=FG, width=w, joint="curve")


def icon_rf(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    base = cy + int(s * 0.44)
    topy = cy - int(s * 0.04)
    lx = int(s * 0.22)
    d.line([(cx, base), (cx, topy)], fill=FG, width=w)
    d.line([(cx - lx, base), (cx, topy + 4), (cx + lx, base)], fill=FG, width=w)
    yb = cy + int(s * 0.28)
    frac = (yb - (topy + 4)) / float(base - (topy + 4))
    hw = int(lx * frac) - 2
    if hw > 2:
        d.line([(cx - hw, yb), (cx + hw, yb)], fill=FG, width=w)
    for k in (0.20, 0.34):
        r = int(s * k)
        d.arc([cx - r, topy - r, cx + r, topy + r], 215, 325, fill=FG, width=w)


def icon_nrf(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    x0, y0 = cx - int(s * 0.36), cy - int(s * 0.10)
    x1, y1 = cx + int(s * 0.08), cy + int(s * 0.34)
    d.rectangle([x0, y0, x1, y1], outline=FG, width=w)
    for i in range(4):
        yy = y0 + 4 + i * (y1 - y0 - 8) // 3
        d.line([(x0 - 6, yy), (x0 - 1, yy)], fill=FG, width=w)
        d.line([(x1 + 1, yy), (x1 + 6, yy)], fill=FG, width=w)
    d.rectangle([x0 + 4, y0 + 4, x0 + 9, y0 + 9], fill=FG)
    ax0, ay0 = x1 + 2, y0 - 4
    tx, ty = ax0 + int(s * 0.18), ay0 - int(s * 0.26)
    d.line([(ax0, ay0), (tx, ty)], fill=FG, width=w)
    for k in (0.10, 0.19):
        r = int(s * k)
        d.arc([tx - r, ty - r, tx + r, ty + r], 280, 360, fill=FG, width=w)


def icon_fm(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    rx0, ry0 = cx - int(s * 0.42), cy - int(s * 0.04)
    rx1, ry1 = cx + int(s * 0.34), cy + int(s * 0.38)
    d.rounded_rectangle([rx0, ry0, rx1, ry1], radius=3, outline=FG, width=w)
    dx, dy, dr = rx0 + int(s * 0.16), ry0 + int((ry1 - ry0) * 0.55), max(3, int(s * 0.09))
    d.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], outline=FG, width=w)
    d.ellipse([dx - 2, dy - 2, dx + 2, dy + 2], fill=FG)
    sx = rx0 + int(s * 0.34)
    d.line([(sx, ry0 + 7), (rx1 - 5, ry0 + 7)], fill=FG, width=w)
    d.line([(sx, ry0 + 13), (rx1 - 5, ry0 + 13)], fill=FG, width=w)
    d.line([(rx1 - 4, ry0), (rx1 + int(s * 0.04), ry0 - int(s * 0.30))], fill=FG, width=w)


def icon_ir(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    x0, y0 = cx - int(s * 0.40), cy - int(s * 0.42)
    x1, y1 = cx - int(s * 0.14), cy + int(s * 0.42)
    d.rounded_rectangle([x0, y0, x1, y1], radius=3, outline=FG, width=w)
    for i in range(2):
        yy = y0 + 7 + i * 9
        d.rectangle([x0 + 4, yy, x1 - 4, yy + 4], fill=FG)
    bx, by = cx - int(s * 0.02), cy - int(s * 0.02)
    for k in (0.22, 0.36, 0.50):
        r = int(s * k)
        d.arc([bx - r, by - r, bx + r, by + r], -42, 42, fill=FG, width=w)


def icon_rfid(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    x0, y0 = cx - int(s * 0.44), cy - int(s * 0.24)
    x1, y1 = cx - int(s * 0.04), cy + int(s * 0.30)
    d.rounded_rectangle([x0, y0, x1, y1], radius=3, outline=FG, width=w)
    d.rectangle([x0 + 5, y0 + 6, x0 + 11, y0 + 12], outline=FG, width=2)
    d.line([(x0 + 5, y1 - 9), (x1 - 6, y1 - 9)], fill=FG, width=w)
    bx, by = x1 + 2, (y0 + y1) // 2
    for k in (0.16, 0.30, 0.44):
        r = int(s * k)
        d.arc([bx - r, by - r, bx + r, by + r], -42, 42, fill=FG, width=w)


def icon_files(d, cx, cy, s):
    w = max(2, int(s * 0.08))
    x0, y0 = cx - int(s * 0.42), cy - int(s * 0.26)
    x1, y1 = cx + int(s * 0.42), cy + int(s * 0.32)
    d.rounded_rectangle([x0, y0, x1, y1], radius=3, outline=FG, width=w)
    d.rectangle([x0 + 3, y0 - 7, x0 + int((x1 - x0) * 0.44), y0 + 1], fill=FG)


def icon_gps(d, cx, cy, s):
    w = max(2, int(s * 0.09))
    r = int(s * 0.28)
    cyy = cy - int(s * 0.10)
    d.ellipse([cx - r, cyy - r, cx + r, cyy + r], outline=FG, width=w)
    d.ellipse([cx - 4, cyy - 4, cx + 4, cyy + 4], fill=FG)
    ang = math.radians(50)
    px = int(r * math.cos(ang))
    py = int(r * math.sin(ang))
    d.line([(cx - px, cyy + py), (cx, cy + int(s * 0.44)), (cx + px, cyy + py)], fill=FG, width=w)


def icon_clock(d, cx, cy, s):
    w = max(2, int(s * 0.09))
    r = int(s * 0.42)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=FG, width=w)
    d.line([(cx, cy), (cx, cy - int(r * 0.62))], fill=FG, width=w)
    d.line([(cx, cy), (cx + int(r * 0.46), cy + int(r * 0.22))], fill=FG, width=w)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=FG)
    for a in (0, 90, 180, 270):
        ra = math.radians(a)
        d.line([(cx + int(math.cos(ra) * r * 0.80), cy + int(math.sin(ra) * r * 0.80)),
                (cx + int(math.cos(ra) * r * 0.96), cy + int(math.sin(ra) * r * 0.96))], fill=FG, width=2)


def icon_config(d, cx, cy, s):
    w = max(3, int(s * 0.10))
    r_in = int(s * 0.24)
    r_teeth = int(s * 0.42)
    for i in range(8):
        a = math.radians(i * 45)
        d.line([(cx + int(math.cos(a) * r_in), cy + int(math.sin(a) * r_in)),
                (cx + int(math.cos(a) * r_teeth), cy + int(math.sin(a) * r_teeth))], fill=FG, width=w)
    d.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=FG, width=w)
    r_h = max(3, int(s * 0.08))
    d.ellipse([cx - r_h, cy - r_h, cx + r_h, cy + r_h], outline=FG, width=2)


def icon_others(d, cx, cy, s):
    q = int(s * 0.15)
    off = int(s * 0.21)
    for ox in (-off, off):
        for oy in (-off, off):
            d.rounded_rectangle([cx + ox - q, cy + oy - q, cx + ox + q, cy + oy + q],
                                radius=2, outline=FG, width=3)


# ---------------------------------------------------------------- data (fake)

MENUS = [
    ("WiFi", icon_wifi, [("Scanner", "list"), ("Beacon Spam", "counter"), ("Deauth", "counter"),
                          ("Evil Portal", "info"), ("Packet Mon", "counter"), ("Connect", "info")]),
    ("BLE", icon_ble, [("Scanner", "list"), ("Spam", "counter"), ("Beacon Flood", "counter"),
                        ("GATT Scan", "list"), ("iBeacon", "info")]),
    ("RF", icon_rf, [("Bruteforce", "counter"), ("Frequency", "info"), ("Replay", "counter"), ("Jammer", "counter")]),
    ("NRF24", icon_nrf, [("Scanner", "list"), ("Sniffer", "counter"), ("MouseJack", "counter"), ("Jammer", "counter")]),
    ("FM", icon_fm, [("Scanner", "list"), ("Play", "info"), ("Record", "counter")]),
    ("IR", icon_ir, [("Learn", "counter"), ("Send", "counter"), ("TV-B-Gone", "counter")]),
    ("RFID", icon_rfid, [("Read", "list"), ("Clone", "counter"), ("Brute Force", "counter")]),
    ("Files", icon_files, [("SD Card", "info"), ("LittleFS", "info"), ("New File", "info")]),
    ("GPS", icon_gps, [("Position", "info"), ("Satellites", "list"), ("Track", "counter")]),
    ("Clock", icon_clock, [("Clock", "info"), ("Alarm", "info"), ("Timer", "counter"), ("Stopwatch", "counter")]),
    ("Others", icon_others, [("Games", "info"), ("LoRa", "info"), ("Ethernet", "info"), ("WebUI", "info")]),
    ("Config", icon_config, [("Brightness", "counter"), ("UI Color", "info"), ("Theme", "list"), ("About", "info")]),
]

SCAN_POOL = {
    "WiFi": ["HomeNet_2G    -71", "VM1234567     -64", "BT-4A2B       -80", "SKY9F1C       -75",
             "TP-Link_A2    -68", "EE-Hub6       -83"],
    "BLE": ["AA:BB:CC:01:2F", "4C:11:AE:9D:03", "F0:9F:C2:44:B1", "12:34:56:78:90", "D8:3A:DD:07:1C"],
    "NRF24": ["ch 02   -58 dBm", "ch 06   -41 dBm", "ch 11   -77 dBm", "ch 19   -63 dBm", "ch 40   -88 dBm"],
    "FM": ["88.6 MHz  weak", "93.2 MHz  ok", "98.8 MHz  good", "101.1 MHz ok", "105.4 MHz  weak"],
    "RFID": ["UID 04:A2:1C:9F", "UID 7B:33:0E:52", "UID E1:9D:44:10", "UID 22:8C:F0:A6"],
    "GPS": ["PRN 01  elev 42", "PRN 03  elev 65", "PRN 08  elev 23", "PRN 14  elev 51", "PRN 22  elev 17"],
    "Theme": ["default", "Sharky", "Pirata_BW", "Hacker", "Matrix"],
}

COUNTER_TITLE = {
    ("WiFi", "Beacon Spam"): "Beacon spam",
    ("WiFi", "Deauth"): "Deauth attack",
    ("WiFi", "Packet Mon"): "Packet monitor",
    ("BLE", "Spam"): "BLE spam",
    ("BLE", "Beacon Flood"): "Beacon flood",
    ("RF", "Bruteforce"): "RF bruteforce",
    ("RF", "Replay"): "RF replay",
    ("RF", "Jammer"): "RF jammer",
    ("NRF24", "Sniffer"): "NRF sniffer",
    ("NRF24", "MouseJack"): "MouseJack",
    ("NRF24", "Jammer"): "NRF jammer",
    ("FM", "Record"): "FM record",
    ("IR", "Learn"): "IR learn",
    ("IR", "Send"): "IR send",
    ("IR", "TV-B-Gone"): "TV-B-Gone",
    ("RFID", "Clone"): "RFID clone",
    ("RFID", "Brute Force"): "RFID bruteforce",
    ("GPS", "Track"): "GPS track",
    ("Clock", "Timer"): "Timer",
    ("Clock", "Stopwatch"): "Stopwatch",
    ("Config", "Brightness"): "Brightness",
}

INFO = {
    ("WiFi", "Evil Portal"): ["AP     : Free_WiFi", "IP     : 192.168.4.1", "Page   : login.html", "Clients: 2"],
    ("WiFi", "Connect"): ["SSID: HomeNet_2G", "Signal: -62 dBm", "IP  : 192.168.0.42", "GW  : 192.168.0.1"],
    ("BLE", "iBeacon"): ["UUID: 1234-5678", "Major: 1  Minor: 2", "TX: -59 dBm", "Status: idle"],
    ("RF", "Frequency"): ["433.92 MHz", "315.00 MHz", "868.30 MHz", "915.00 MHz"],
    ("FM", "Play"): ["Station: 98.8 MHz", "Volume : 70 %", "Mono   : off"],
    ("Files", "SD Card"): ["SD card: mounted", "Size : 59.4 GB", "Free : 52.1 GB", "Files: 128"],
    ("Files", "LittleFS"): ["LittleFS: mounted", "Size : 1.5 MB", "Free : 1.1 MB", "Files: 37"],
    ("Files", "New File"): ["Path : /new.txt", "Write: ready", "Size : 0 B"],
    ("GPS", "Position"): ["Lat: 51.5074 N", "Lon: 0.1278 W", "Alt: 35 m", "Sats: 7  fix: ok"],
    ("Clock", "Clock"): ["Format: 24h", "Zone  : UTC+0", "NTP   : ok"],
    ("Clock", "Alarm"): ["Alarm  : 07:30", "Enabled: yes", "Next in: 12:44"],
    ("Others", "Games"): ["Pac-Man", "Tetris", "Tron", "Labyrinth"],
    ("Others", "LoRa"): ["Band  : 868 MHz", "SF    : 12", "BW    : 125 kHz", "Status: idle"],
    ("Others", "Ethernet"): ["Link : down", "MAC  : b8:27:eb:00", "Speed: ---"],
    ("Others", "WebUI"): ["WebUI: active", "URL  : 192.168.4.1", "Port : 80"],
    ("Config", "UI Color"): ["Primary: white", "Second : grey", "Bg     : black"],
    ("Config", "About"): ["Bruce UI demo", "LCD : 128x128", "Host: Pi 4 Linux", "No radio hardware", "Graphics only"],
}


# ---------------------------------------------------------------- screens

def base_canvas():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    return img, d


def draw_status(d):
    f = font(9)
    d.text((4, 2), time.strftime("%H:%M"), font=f, fill=FG)
    pct = 87
    bs = "%d%%" % pct
    bw = d.textlength(bs, font=f)
    d.text((98 - bw, 2), bs, font=f, fill=FG)
    x0, y0, x1, y1 = 103, 3, 121, 11
    d.rectangle([x0, y0, x1, y1], outline=FG, width=1)
    d.rectangle([x1 + 1, y0 + 2, x1 + 2, y1 - 2], fill=FG)
    inner_w = int((x1 - x0 - 3) * pct / 100.0)
    if inner_w > 0:
        d.rectangle([x0 + 2, y0 + 2, x0 + 1 + inner_w, y1 - 2], fill=FG)
    d.line([(0, 14), (W - 1, 14)], fill=FG)


def draw_border(d):
    d.rectangle([2, 16, W - 3, H - 3], outline=FG, width=1)


def draw_boot(progress):
    img, d = base_canvas()
    f = font(36)
    txt = "Bruce"
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((W - tw) / 2 - bb[0], 45 - th // 2 - bb[1]), txt, font=f, fill=FG)
    f2 = font(9)
    sub = "graphics demo"
    sw = d.textlength(sub, font=f2)
    d.text(((W - sw) / 2, 78), sub, font=f2, fill=DIM)
    x0, y0, x1, y1 = 24, 96, W - 25, 104
    d.rectangle([x0, y0, x1, y1], outline=FG)
    fw = int((x1 - x0 - 3) * progress)
    if fw > 0:
        d.rectangle([x0 + 2, y0 + 2, x0 + 2 + fw, y1 - 2], fill=FG)
    return img


def draw_menu(sel, t=0.0):
    img, d = base_canvas()
    draw_status(d)
    draw_border(d)
    sel %= len(MENUS)
    name, icon, items = MENUS[sel]
    ay = 56
    d.polygon([(7, ay), (14, ay - 5), (14, ay + 5)], fill=FG)
    rx = W - 8
    d.polygon([(rx, ay), (rx - 7, ay - 5), (rx - 7, ay + 5)], fill=FG)
    icon(d, W // 2, 56, 46)
    f = font(13)
    tw = d.textlength(name, font=f)
    d.text(((W - tw) / 2, 85), name, font=f, fill=FG)
    f2 = font(8)
    idx = "%d / %d" % (sel + 1, len(MENUS))
    iw = d.textlength(idx, font=f2)
    d.text(((W - iw) / 2, 106), idx, font=f2, fill=DIM)
    return img


def draw_sub(menu_idx, sel, scroll=0, t=0.0):
    img, d = base_canvas()
    draw_status(d)
    draw_border(d)
    name, icon, items = MENUS[menu_idx]
    sel %= len(items)
    VIS = 6
    if sel < scroll:
        scroll = sel
    if sel >= scroll + VIS:
        scroll = sel - VIS + 1
    scroll = max(0, min(scroll, max(0, len(items) - VIS)))
    f = font(10)
    tw = d.textlength(name, font=f)
    d.text(((W - tw) / 2, 18), name, font=f, fill=FG)
    d.line([(4, 31), (W - 5, 31)], fill=FG)
    fr = font(9)
    y = 35
    for i in range(scroll, min(len(items), scroll + VIS)):
        label = items[i][0]
        if i == sel:
            d.rectangle([4, y - 1, W - 5, y + 12], fill=FG)
            d.text((9, y), label, font=fr, fill=BG)
        else:
            d.text((9, y), label, font=fr, fill=FG)
        y += 14
    if len(items) > VIS:
        if scroll > 0:
            d.polygon([(W - 7, 38), (W - 11, 43), (W - 3, 43)], fill=DIM)
        if scroll + VIS < len(items):
            d.polygon([(W - 7, 112), (W - 11, 107), (W - 3, 107)], fill=DIM)
    return img


def draw_demo(menu_idx, item_idx, t):
    img, d = base_canvas()
    draw_status(d)
    draw_border(d)
    mname, icon, items = MENUS[menu_idx]
    iname, kind = items[item_idx]
    f = font(10)
    d.text((6, 18), iname[:16], font=f, fill=FG)
    d.line([(4, 31), (W - 5, 31)], fill=FG)
    fb = font(8)
    lines = []
    show_bar = False
    prog = 0.0
    if kind == "list":
        pool = SCAN_POOL.get(mname, ["item %d" % i for i in range(1, 6)])
        n = min(len(pool), 1 + int(t * 1.5))
        head = "Scanning... %d found" % len(pool) if n >= len(pool) else "Scanning..."
        lines.append(head)
        lines.extend(pool[:n])
        show_bar = True
        prog = (t * 0.45) % 1.0
    elif kind == "counter":
        cnt = 12 + int(t * 37)
        rate = 28 + (int(t * 3) % 18)
        title = COUNTER_TITLE.get((mname, iname), iname + " demo")
        lines = [title, "count: %d" % cnt, "rate : %d/s" % rate, "state: running"]
        show_bar = True
        prog = (t * 0.42) % 1.0
    else:
        lines = INFO.get((mname, iname), [iname, "Status : ready", "Mode   : demo"])
    y = 35
    for ln in lines[:6]:
        d.text((8, y), ln, font=fb, fill=FG)
        y += 11
    if show_bar:
        x0, y0, x1, y1 = 8, 104, W - 9, 110
        d.rectangle([x0, y0, x1, y1], outline=FG)
        fw = int((x1 - x0 - 3) * prog)
        if fw > 0:
            d.rectangle([x0 + 2, y0 + 2, x0 + 2 + fw, y1 - 2], fill=FG)
    ff = font(8)
    msg = "DEMO ONLY"
    mw = d.textlength(msg, font=ff)
    d.text(((W - mw) / 2, 114), msg, font=ff, fill=DIM)
    return img


# ---------------------------------------------------------------- preview

def preview(outdir):
    os.makedirs(outdir, exist_ok=True)
    frames = [
        draw_boot(0.62),
        draw_menu(0),
        draw_menu(1),
        draw_menu(11),
        draw_sub(0, 0),
        draw_demo(0, 0, 4.6),
        draw_demo(0, 2, 3.0),
        draw_demo(11, 3, 0.0),
    ]
    scale = 2
    cw, ch = W * scale, H * scale
    sheet = Image.new("RGB", (cw * 4 + 6 * 5, ch * 2 + 6 * 3), (60, 60, 60))
    for n, img in enumerate(frames):
        img.save(os.path.join(outdir, "frame_%d.png" % n))
        big = img.resize((cw, ch), Image.NEAREST)
        x = 6 + (n % 4) * (cw + 6)
        y = 6 + (n // 4) * (ch + 6)
        sheet.paste(big, (x, y))
    sheet.save(os.path.join(outdir, "preview.png"))
    print("preview saved to", outdir, flush=True)


# ---------------------------------------------------------------- main

def main():
    import RPi.GPIO as GPIO
    import LCD_1in44

    BTN = {
        "up": 6, "down": 19, "left": 5, "right": 26,
        "press": 13, "key1": 21, "key2": 20, "key3": 16,
    }
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for p in BTN.values():
        GPIO.setup(p, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    lcd = LCD_1in44.LCD()
    lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
    lcd.LCD_Clear()

    mode = "boot"
    t0 = time.time()
    boot_dur = 2.4
    sel = 0
    sub_sel = 0
    page_t0 = t0
    prev = {k: 1 for k in BTN}
    last_draw = 0.0
    dirty = True
    print("bruce ui demo running", flush=True)

    while True:
        time.sleep(0.03)
        t = time.time()
        now = {k: GPIO.input(p) for k, p in BTN.items()}
        events = [k for k in BTN if prev[k] == 1 and now[k] == 0]
        prev = now

        if mode == "boot" and t >= t0 + boot_dur:
            mode = "menu"
            dirty = True

        for ev in events:
            if mode == "boot":
                if ev == "press":
                    mode = "menu"
                    dirty = True
            elif mode == "menu":
                if ev in ("left", "up"):
                    sel = (sel - 1) % len(MENUS)
                    dirty = True
                elif ev in ("right", "down"):
                    sel = (sel + 1) % len(MENUS)
                    dirty = True
                elif ev == "press":
                    mode = "sub"
                    sub_sel = 0
                    dirty = True
            elif mode == "sub":
                items = MENUS[sel][2]
                if ev in ("up", "left"):
                    sub_sel = (sub_sel - 1) % len(items)
                    dirty = True
                elif ev in ("down", "right"):
                    sub_sel = (sub_sel + 1) % len(items)
                    dirty = True
                elif ev == "press":
                    mode = "demo"
                    page_t0 = t
                    dirty = True
                elif ev == "key3":
                    mode = "menu"
                    dirty = True
            elif mode == "demo":
                if ev in ("key3", "left", "press"):
                    mode = "sub"
                    dirty = True

        interval = 0.12 if mode in ("boot", "demo") else 0.25
        if dirty or (t - last_draw) >= interval:
            if mode == "boot":
                img = draw_boot(min(1.0, (t - t0) / boot_dur))
            elif mode == "menu":
                img = draw_menu(sel, t)
            elif mode == "sub":
                img = draw_sub(sel, sub_sel, 0, t)
            else:
                img = draw_demo(sel, sub_sel, t - page_t0)
            lcd.LCD_ShowImage(img, 0, 0)
            last_draw = t
            dirty = False


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview":
        preview(sys.argv[2])
    else:
        try:
            main()
        except KeyboardInterrupt:
            pass
        finally:
            try:
                import RPi.GPIO as GPIO
                GPIO.cleanup()
            except Exception:
                pass
