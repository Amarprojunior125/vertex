import time
import RPi.GPIO as GPIO
import LCD_1in44
import LCD_Config
from PIL import Image, ImageDraw, ImageFont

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

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

MENU = [
    ("Scan Networks", "scanning 0 APs ..."),
    ("Deauth Attack", "target: none"),
    ("Beacon Flood", "sending beacons ..."),
    ("Probe Sniff", "capturing probes ..."),
    ("Settings", "demo settings"),
]

BG = (8, 12, 24)
BAR = (0, 180, 90)
SEL = (0, 120, 170)
TXT = (230, 235, 240)
DIM = (120, 130, 150)
YEL = (255, 255, 0)
RED = (255, 80, 80)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


class UI:
    def __init__(self, lcd):
        self.lcd = lcd
        self.sel = 0
        self.page = "menu"
        self.f_title = font(FONT_BOLD, 15)
        self.f_item = font(FONT_BOLD, 12)
        self.f_small = font(FONT_REG, 10)
        self.f_big = font(FONT_BOLD, 20)

    def draw_menu(self):
        img = Image.new("RGB", (128, 128), BG)
        d = ImageDraw.Draw(img)
        # title bar
        d.rectangle([(0, 0), (127, 19)], fill=BAR)
        d.text((4, 2), "DEAUTHER", fill=(0, 0, 0), font=self.f_title)
        d.text((98, 5), "DEMO", fill=(0, 0, 0), font=self.f_small)
        # items
        y = 23
        for i, (name, _) in enumerate(MENU):
            if i == self.sel:
                d.rectangle([(0, y - 1), (127, y + 19)], fill=SEL)
                d.polygon([(4, y + 4), (10, y + 9), (4, y + 14)], fill=YEL)
                d.text((15, y + 2), name, fill=YEL, font=self.f_item)
            else:
                d.text((15, y + 2), name, fill=TXT, font=self.f_item)
            y += 21
        # footer
        d.rectangle([(0, 116), (127, 127)], fill=(20, 26, 40))
        d.text((3, 117), "UP/DN  SEL  BACK", fill=DIM, font=self.f_small)
        self.lcd.LCD_ShowImage(img, 0, 0)

    def draw_page(self):
        name, sub = MENU[self.sel]
        img = Image.new("RGB", (128, 128), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([(0, 0), (127, 19)], fill=BAR)
        d.text((4, 2), name[:17], fill=(0, 0, 0), font=self.f_title)
        d.text((10, 40), sub, fill=TXT, font=self.f_item)
        d.text((10, 62), "DEMO ONLY", fill=YEL, font=self.f_big)
        d.text((10, 90), "no function runs", fill=RED, font=self.f_small)
        d.rectangle([(0, 116), (127, 127)], fill=(20, 26, 40))
        d.text((3, 117), "PRESS ANY KEY = BACK", fill=DIM, font=self.f_small)
        self.lcd.LCD_ShowImage(img, 0, 0)


def main():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for p in BTN.values():
        GPIO.setup(p, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    lcd = LCD_1in44.LCD()
    lcd.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
    lcd.LCD_Clear()

    ui = UI(lcd)
    ui.draw_menu()

    prev = {k: 1 for k in BTN}
    last_repeat = 0
    print("menu running", flush=True)

    while True:
        time.sleep(0.03)
        now = {k: GPIO.input(p) for k, p in BTN.items()}
        events = []
        for k in BTN:
            if prev[k] == 1 and now[k] == 0:
                events.append(k)
        # hold up/down for repeat
        if now["up"] == 0 or now["down"] == 0:
            if time.time() - last_repeat > 0.35:
                if not events:
                    events.append("up" if now["up"] == 0 else "down")
                last_repeat = time.time()
        else:
            last_repeat = 0
        prev = now

        for ev in events:
            if ui.page == "menu":
                if ev == "up":
                    ui.sel = (ui.sel - 1) % len(MENU)
                    ui.draw_menu()
                elif ev == "down":
                    ui.sel = (ui.sel + 1) % len(MENU)
                    ui.draw_menu()
                elif ev in ("key1", "press", "right"):
                    ui.page = "page"
                    ui.draw_page()
            else:
                ui.page = "menu"
                ui.draw_menu()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.cleanup()
