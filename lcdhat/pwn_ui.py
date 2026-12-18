"""Pwnagotchi-style UI demo for the Waveshare 1.44inch LCD HAT (128x128).
Graphics only. All data is fake. No WiFi code here.
"""
import os
import sys
import time
import random
from PIL import Image, ImageDraw, ImageFont

W, H = 128, 128
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# Faces from pwnagotchi/ui/faces.py
LOOK_R = "( ⚆_⚆)"
LOOK_L = "(☉_☉ )"
LOOK_R_HAPPY = "( ◕‿◕)"
LOOK_L_HAPPY = "(◕‿◕ )"
SLEEP = "(⇀‿‿↼)"
SLEEP2 = "(≖‿‿≖)"
AWAKE = "(◕‿‿◕)"
BORED = "(-__-)"
INTENSE = "(°▃▃°)"
COOL = "(⌐■_■)"
HAPPY = "(•‿‿•)"
GRATEFUL = "(^‿‿^)"
EXCITED = "(ᵔ◡◡ᵔ)"
MOTIVATED = "(☼‿‿☼)"
DEMOTIVATED = "(≖__≖)"
SMART = "(✜‿‿✜)"
LONELY = "(ب__ب)"
SAD = "(╥☁╥ )"
ANGRY = "(-_-')"
FRIEND = "(♥‿‿♥)"
BROKEN = "(☓‿‿☓)"
DEBUG = "(#__#)"
UPLOAD = "(1__0)"
UPLOAD1 = "(1__1)"
UPLOAD2 = "(0__1)"

# Scripted fake "moods": (face, status, seconds)
SCENES = [
    (AWAKE, "Hi, I'm Pwnagotchi!\nStarting ...", 3.5),
    (HAPPY, "AI ready.", 2.5),
    (AWAKE, "...", 1.5),
    (LOOK_R_HAPPY, "Looking around ...", 0.8),
    (LOOK_L_HAPPY, "Looking around ...", 0.8),
    (LOOK_R_HAPPY, "Looking around ...", 0.8),
    (LOOK_L_HAPPY, "Looking around ...", 0.8),
    (INTENSE, "Associating to HomeNet", 2.5),
    (COOL, "Deauthenticating\nA4:2B:8C:11:9F:01", 2.5),
    (HAPPY, "Cool, we got 1 new\nhandshake!", 2.5),
    (SMART, "Hey, channel 6 is\nfree!", 2.5),
    (EXCITED, "So many networks!!!", 2.5),
    (MOTIVATED, "This is the best day\nof my life!", 2.5),
    (BORED, "I'm bored ...", 2.5),
    (SLEEP, "ZzzzZZzzzzZzzz", 2.5),
    (LONELY, "Nobody wants to\nplay with me ...", 2.5),
    (GRATEFUL, "Good friends are a\nblessing!", 2.5),
    (FRIEND, "Hello pwnagotchi!\nNice to meet you.", 2.5),
    (SAD, "I'm very sad ...", 2.5),
    (ANGRY, "Leave me alone ...", 2.5),
    (DEMOTIVATED, "Shitty day :/", 2.5),
    (DEBUG, "Reading last session\nlogs ...", 2.5),
    (UPLOAD, "Uploading handshakes\n...", 0.4),
    (UPLOAD1, "Uploading handshakes\n...", 0.4),
    (UPLOAD2, "Uploading handshakes\n...", 0.4),
    (BROKEN, "Oops, something\nwent wrong ...", 1.5),
]

BOLD_CACHE = {}
REG_CACHE = {}


def f_bold(size):
    if size not in BOLD_CACHE:
        BOLD_CACHE[size] = ImageFont.truetype(FONT_BOLD, size)
    return BOLD_CACHE[size]


def f_reg(size):
    if size not in REG_CACHE:
        REG_CACHE[size] = ImageFont.truetype(FONT_REG, size)
    return REG_CACHE[size]


def wrap_text(draw, text, font, max_w):
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            test = w if not cur else cur + " " + w
            if draw.textlength(test, font=font) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines[:3]


def fit_face(draw, face, max_w=120, max_size=32):
    for size in range(max_size, 12, -1):
        f = f_bold(size)
        if draw.textlength(face, font=f) <= max_w:
            return f, size
    return f_bold(12), 12


def draw_frame(state, t):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)

    ft = f_bold(8)
    # top bar: CH / APS / UP (compact so they fit on 128 px)
    ch_s = "CH%02d" % state["channel"]
    up_s = "UP%s" % state["uptime"]
    aps_s = "APS%d(%d)" % (state["aps"], state["aps_ok"])
    d.text((2, 1), ch_s, fill=(255, 255, 255), font=ft)
    uw = d.textlength(up_s, font=ft)
    ux = W - uw - 2
    d.text((ux, 1), up_s, fill=(255, 255, 255), font=ft)
    ch_end = 2 + d.textlength(ch_s, font=ft)
    aw = d.textlength(aps_s, font=ft)
    ax = ch_end + 2 + max(0, int((ux - 2 - ch_end - 2 - aw) // 2))
    d.text((ax, 1), aps_s, fill=(255, 255, 255), font=ft)

    d.line([(0, 11), (W - 1, 11)], fill=(255, 255, 255))

    # name + blinking cursor
    fn = f_bold(10)
    name = "pwnagotchi"
    d.text((4, 14), name, fill=(255, 255, 255), font=fn)
    nw = d.textlength(name, font=fn)
    if int(t * 2) % 2 == 0:
        d.rectangle([(4 + int(nw), 15), (4 + int(nw) + 5, 24)], fill=(255, 255, 255))

    # big face, centered in box y=29..72
    face = state["face"]
    ff, fsize = fit_face(d, face)
    fb = d.textbbox((0, 0), face, font=ff)
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    fx = (W - fw) // 2 - fb[0]
    fy = 30 + (42 - fh) // 2 - fb[1]
    d.text((fx, fy), face, fill=(255, 255, 255), font=ff)

    # status text (wrapped, centered)
    fs = f_reg(10)
    lines = wrap_text(d, state["status"], fs, 112)
    y = 74
    for ln in lines:
        lw = d.textlength(ln, font=fs)
        d.text(((W - lw) // 2, y), ln, fill=(255, 255, 255), font=fs)
        y += 11

    # bottom bar: PWND / mode
    d.line([(0, 113), (W - 1, 113)], fill=(255, 255, 255))
    fb2 = f_bold(9)
    d.text((3, 115), "PWND %d(%d)" % (state["pwnd"], state["pwnd_ok"]), fill=(255, 255, 255), font=fb2)
    mode = "PAUSED" if state["paused"] else state["mode"]
    mw = d.textlength(mode, font=fb2)
    d.text((W - mw - 3, 115), mode, fill=(255, 255, 255), font=fb2)

    return img


def new_state():
    return {
        "face": SCENES[0][0],
        "status": SCENES[0][1],
        "scene": 0,
        "channel": 6,
        "aps": 12,
        "aps_ok": 3,
        "uptime": "00:00:00",
        "pwnd": 12,
        "pwnd_ok": 3,
        "mode": "AUTO",
        "paused": False,
    }


def fmt_uptime(sec):
    sec = int(sec)
    return "%02d:%02d:%02d" % (sec // 3600, (sec % 3600) // 60, sec % 60)


def apply_scene(state, idx):
    state["scene"] = idx % len(SCENES)
    state["face"], state["status"], _ = SCENES[state["scene"]]
    # fake counters move a little on some scenes
    if state["face"] == HAPPY and "handshake" in state["status"]:
        state["pwnd"] += 1
        state["pwnd_ok"] += 1
    if state["face"] == SMART:
        state["channel"] = random.choice([1, 3, 6, 11, 36, 44])
        state["aps"] += random.randint(0, 2)
    if state["face"] == INTENSE:
        state["aps_ok"] = min(state["aps"], state["aps_ok"] + 1)


def preview(outdir):
    os.makedirs(outdir, exist_ok=True)
    st = new_state()
    t0 = time.time()
    frames = []
    picks = [0, 7, 8, 9, 11, 14, 16, 22]
    for i in picks:
        apply_scene(st, i)
        st["uptime"] = fmt_uptime(134 + i * 37)
        img = draw_frame(st, t0 + (0 if i % 2 == 0 else 0.3))
        frames.append((i, img.copy()))
        img.save(os.path.join(outdir, "frame_%02d.png" % i))
    # contact sheet 4x2, scaled 2x
    scale = 2
    cw, ch = W * scale, H * scale
    sheet = Image.new("RGB", (cw * 4 + 5 * 6, ch * 2 + 3 * 6), (60, 60, 60))
    for n, (i, img) in enumerate(frames):
        big = img.resize((cw, ch), Image.NEAREST)
        x = 6 + (n % 4) * (cw + 6)
        y = 6 + (n // 4) * (ch + 6)
        sheet.paste(big, (x, y))
    sheet.save(os.path.join(outdir, "preview.png"))
    print("preview saved to", outdir, flush=True)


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

    state = new_state()
    prev = {k: 1 for k in BTN}
    start = time.time()
    scene_start = time.time()
    scene_dur = SCENES[0][2]
    last_draw = 0.0
    dirty = True
    print("pwnagotchi demo running", flush=True)

    while True:
        time.sleep(0.03)
        t = time.time()
        now = {k: GPIO.input(p) for k, p in BTN.items()}
        events = [k for k in BTN if prev[k] == 1 and now[k] == 0]
        prev = now

        for ev in events:
            dirty = True
            if ev in ("key1", "press", "right"):
                apply_scene(state, state["scene"] + 1)
                scene_start = t
                scene_dur = SCENES[state["scene"]][2]
            elif ev == "left":
                apply_scene(state, state["scene"] - 1)
                scene_start = t
                scene_dur = SCENES[state["scene"]][2]
            elif ev == "up":
                state["channel"] = state["channel"] % 165 + 1
                state["face"], state["status"] = SMART, "Channel %d ..." % state["channel"]
                scene_start = t
                scene_dur = 2.0
            elif ev == "down":
                state["aps"] = max(0, state["aps"] - 1)
            elif ev == "key2":
                state["paused"] = not state["paused"]
            elif ev == "key3":
                modes = ["AUTO", "AI", "MANU"]
                state["mode"] = modes[(modes.index(state["mode"]) + 1) % 3]

        if not state["paused"] and (t - scene_start) >= scene_dur:
            apply_scene(state, state["scene"] + 1)
            scene_start = t
            scene_dur = SCENES[state["scene"]][2]
            dirty = True

        state["uptime"] = fmt_uptime(t - start)
        if dirty or (t - last_draw) >= 0.2:
            lcd.LCD_ShowImage(draw_frame(state, t), 0, 0)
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
