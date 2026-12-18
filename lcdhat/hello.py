import os
import time
import LCD_1in44
import LCD_Config
from PIL import Image, ImageDraw, ImageFont

LCD = LCD_1in44.LCD()
LCD.LCD_Init(LCD_1in44.SCAN_DIR_DFT)
LCD.LCD_Clear()

img = Image.new("RGB", (LCD.width, LCD.height), (0, 0, 32))
draw = ImageDraw.Draw(img)

text = "Hello"
font = None
for p in (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
):
    if os.path.exists(p):
        font = ImageFont.truetype(p, 36)
        break
if font is None:
    font = ImageFont.load_default()

bbox = draw.textbbox((0, 0), text, font=font)
tw = bbox[2] - bbox[0]
th = bbox[3] - bbox[1]
draw.text(((LCD.width - tw) // 2 - bbox[0], (LCD.height - th) // 2 - bbox[1]), text, fill=(255, 255, 0), font=font)
LCD.LCD_ShowImage(img, 0, 0)
print("HELLO SHOWN on %dx%d, font=%s" % (LCD.width, LCD.height, getattr(font, "path", "default")))
time.sleep(1)
