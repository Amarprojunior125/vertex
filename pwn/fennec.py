"""Fennec fox visual component for the Pwnagotchi LCD UI.

Replaces the text face with a 1-bit pixel-art fennec fox head. The artwork is
drawn 1:1 on a 64x36 grid (the face area of the 128x128 LCD), so every pixel
is a real LCD pixel: big ears, large eyes, light muzzle, fluff and fur marks.

Each mood (AWAKE, HAPPY, SLEEP, ...) gets its own small animation: ear
twitch, blink, head bob, sparkles, Zzz, tears, hearts, upload arrows and so
on. The original face strings are still used as the state value, so the rest
of Pwnagotchi keeps working unchanged.
"""
import time

from PIL import Image, ImageDraw

from pwnagotchi.ui.components import Widget

# Logical pixel-art grid (1:1 with the LCD face area).
GW, GH = 64, 36
FPS = 6.0

MOODS = (
    'LOOK_R', 'LOOK_L', 'LOOK_R_HAPPY', 'LOOK_L_HAPPY', 'SLEEP', 'SLEEP2',
    'AWAKE', 'BORED', 'INTENSE', 'COOL', 'HAPPY', 'GRATEFUL', 'EXCITED',
    'MOTIVATED', 'DEMOTIVATED', 'SMART', 'LONELY', 'SAD', 'ANGRY', 'FRIEND',
    'BROKEN', 'DEBUG', 'UPLOAD', 'UPLOAD1', 'UPLOAD2',
)


def _face_map():
    """Map current face strings (from pwnagotchi.ui.faces) to mood names."""
    try:
        import pwnagotchi.ui.faces as faces
    except Exception:
        return {}
    mapping = {}
    for name in dir(faces):
        if not name.isupper() or name == 'PNG':
            continue
        val = getattr(faces, name)
        if isinstance(val, (list, tuple)):
            for item in val:
                mapping[str(item)] = name
        else:
            mapping[str(val)] = name
    return mapping


def mood_for_face(value):
    if value is None:
        return 'AWAKE'
    value = str(value)
    mapping = _face_map()
    if value in mapping:
        mood = mapping[value]
        if mood in MOODS:
            return mood
    # Fall back to matching a few legacy constants.
    for mood in MOODS:
        try:
            import pwnagotchi.ui.faces as faces
            val = getattr(faces, mood, None)
            if val == value or (isinstance(val, (list, tuple)) and value in val):
                return mood
        except Exception:
            break
    return 'AWAKE'


# ---------------------------------------------------------------------------
# Small pixel helpers
# ---------------------------------------------------------------------------

def _mirror(pts):
    """Mirror a point list around the vertical centre (x -> 63 - x)."""
    return [(GW - 1 - x, y) for (x, y) in pts]


def _shift(pts, dx=0, dy=0):
    return [(x + dx, y + dy) for (x, y) in pts]


def _draw_heart(d, cx, cy, fill, size=3):
    """Pixel heart centred near (cx, cy)."""
    h = max(2, size)
    d.rectangle([cx - h, cy - 1, cx - 1, cy], fill=fill)
    d.rectangle([cx + 1, cy - 1, cx + h, cy], fill=fill)
    d.rectangle([cx - h + 1, cy + 1, cx + h - 1, cy + 1], fill=fill)
    d.rectangle([cx - h + 2, cy + 2, cx + h - 2, cy + 2], fill=fill)
    d.rectangle([cx - 1, cy + 3, cx + 1, cy + 3], fill=fill)


def _draw_sparkle(d, x, y, color, big=False):
    """Four-point pixel star."""
    d.rectangle([x - 1, y, x + 1, y], fill=color)
    d.rectangle([x, y - 1, x, y + 1], fill=color)
    if big:
        d.point([(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)], fill=color)
        d.point([(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)], fill=color)


def _draw_z(d, x, y, color, big=False):
    """Pixel letter Z. (x, y) is the top-left corner."""
    if big:
        d.line([(x, y), (x + 4, y)], fill=color, width=2)
        d.line([(x + 4, y), (x, y + 4)], fill=color, width=2)
        d.line([(x, y + 4), (x + 4, y + 4)], fill=color, width=2)
    else:
        d.line([(x, y), (x + 2, y)], fill=color)
        d.point([(x + 1, y + 1)], fill=color)
        d.line([(x, y + 2), (x + 2, y + 2)], fill=color)


# ---------------------------------------------------------------------------
# Fox drawing
# ---------------------------------------------------------------------------

def _ear_polys(side, tw, droop, lift):
    """Outer and inner ear polygons for the left ('L') or right ('R') side."""
    up = -lift * 2
    dx = tw - droop
    tip = (max(1, 4 + dx), max(0, droop * 2 + up))
    outer = [tip,
             (max(0, 1 - droop), 10 + up),
             (max(0, 2 - droop), 21),
             (11, 22),
             (23, 15 + up),
             (19, 10 + up),
             (12, 5 + up)]
    ix = tw - droop // 2
    inner = [(6 + ix, max(1, 5 + droop + up)),
             (max(2, 4 - droop + ix), 12 + up // 2),
             (max(3, 5 - droop + ix), 18),
             (11, 18),
             (19, 13 + up // 2),
             (16, 10 + up),
             (11, 7 + up)]
    if side == 'R':
        return _mirror(outer), _mirror(inner)
    return outer, inner


def _draw_eye(d, kind, ex, ey, ink, bg, look=0, blinking=False):
    """Draw one eye centred at (ex, ey) on the dark head."""
    if kind in ('open', 'wide'):
        if blinking:
            d.line([(ex - 4, ey + 1), (ex - 2, ey + 2), (ex + 2, ey + 2), (ex + 4, ey + 1)],
                   fill=bg, width=2)
            return
        if kind == 'wide':
            d.ellipse([ex - 5, ey - 5, ex + 4, ey + 4], fill=bg)
            d.ellipse([ex - 2 + look * 2, ey - 2, ex + 1 + look * 2, ey + 1], fill=ink)
        else:
            d.ellipse([ex - 4, ey - 4, ex + 3, ey + 3], fill=bg)
            d.ellipse([ex - 2 + look * 2, ey - 2, ex + 1 + look * 2, ey + 1], fill=ink)
        # catch-light
        d.rectangle([ex - 2 + look * 2, ey - 2, ex - 2 + look * 2, ey - 2], fill=bg)
        # brow mark
        d.rectangle([ex - 2, ey - 8, ex, ey - 8], fill=bg)
    elif kind == 'closed':
        d.line([(ex - 4, ey), (ex - 2, ey + 2), (ex + 2, ey + 2), (ex + 4, ey)],
               fill=bg, width=2)
        d.point([(ex - 5, ey + 2), (ex + 5, ey + 2)], fill=bg)
    elif kind == 'happy':
        d.line([(ex - 4, ey + 2), (ex - 2, ey), (ex, ey - 1), (ex + 2, ey), (ex + 4, ey + 2)],
               fill=bg, width=2)
    elif kind == 'closed_sad':
        d.line([(ex - 4, ey - 1), (ex - 2, ey + 2), (ex + 2, ey + 2), (ex + 4, ey - 1)],
               fill=bg, width=2)
    elif kind == 'half':
        d.ellipse([ex - 4, ey - 3, ex + 3, ey + 3], fill=bg)
        # heavy upper eyelid
        d.pieslice([ex - 4, ey - 3, ex + 3, ey + 3], 180, 360, fill=ink)
        d.rectangle([ex - 2 + look, ey, ex - 1 + look, ey + 2], fill=ink)
    elif kind == 'narrow':
        # intense / scanning slit eye
        d.polygon([(ex - 5, ey), (ex - 2, ey - 2), (ex + 2, ey - 2), (ex + 5, ey),
                   (ex + 2, ey + 2), (ex - 2, ey + 2)], fill=bg)
        d.rectangle([ex - 1 + look * 2, ey - 1, ex + 1 + look * 2, ey + 1], fill=ink)
    elif kind == 'angry':
        d.ellipse([ex - 4, ey - 2, ex + 3, ey + 3], fill=bg)
        d.rectangle([ex - 2, ey, ex + 1, ey + 1], fill=ink)
        # dark furrowed brow wedge over the inner-upper corner
        if ex < GW // 2:
            d.polygon([(ex - 5, ey - 5), (ex + 4, ey - 5), (ex + 4, ey - 2), (ex - 5, ey - 1)],
                      fill=ink)
        else:
            d.polygon([(ex + 4, ey - 5), (ex - 5, ey - 5), (ex - 5, ey - 2), (ex + 4, ey - 1)],
                      fill=ink)
    elif kind == 'shades':
        # light lenses with dark reflection slashes and a light bridge
        d.rounded_rectangle([ex - 6, ey - 4, ex + 5, ey + 3], radius=2, fill=bg)
        d.line([(ex - 2, ey - 2), (ex - 4, ey + 1)], fill=ink, width=2)
        d.line([(ex + 1, ey - 2), (ex - 1, ey + 1)], fill=ink)
        d.rectangle([ex - 5, ey - 4, ex + 4, ey - 3], fill=ink)
    elif kind == 'x':
        d.line([(ex - 4, ey - 4), (ex + 3, ey + 3)], fill=bg, width=2)
        d.line([(ex + 3, ey - 4), (ex - 4, ey + 3)], fill=bg, width=2)
    elif kind == 'heart':
        _draw_heart(d, ex, ey - 1, bg, size=4)
    elif kind == 'sad':
        d.ellipse([ex - 4, ey - 3, ex + 3, ey + 3], fill=bg)
        d.ellipse([ex - 1, ey, ex + 1, ey + 2], fill=ink)
        # droopy upper lids and raised inner brows
        if ex < GW // 2:
            d.line([(ex + 6, ey - 7), (ex - 1, ey - 9)], fill=bg, width=2)
            d.polygon([(ex - 5, ey - 4), (ex + 4, ey - 4), (ex - 5, ey - 1)], fill=ink)
        else:
            d.line([(ex - 6, ey - 7), (ex + 1, ey - 9)], fill=bg, width=2)
            d.polygon([(ex + 4, ey - 4), (ex - 5, ey - 4), (ex + 4, ey - 1)], fill=ink)
    else:
        _draw_eye(d, 'open', ex, ey, ink, bg, look, blinking)


def _draw_fox(d, ink, bg, p):
    """Draw the fox head and its effects on the 64x36 canvas."""
    droop = p.get('ear_droop', 0)
    lift = p.get('ear_lift', 0)
    tw = p.get('ear_twitch', 0)
    bob = p.get('bob', 0)
    eye = p.get('eye', 'open')
    look = p.get('look', 0)
    extra = p.get('extra')
    effect = p.get('effect')
    phase = p.get('phase', 0)
    blinking = p.get('blinking', False)

    # --- ears (large fennec ears) ---
    for side in ('L', 'R'):
        outer, inner = _ear_polys(side, tw, droop, lift)
        outer = _shift(outer, 0, bob)
        inner = _shift(inner, 0, bob)
        d.polygon(outer, fill=ink)
        d.polygon(inner, fill=bg)
        # inner ear fur tufts
        tuft = [(8, 18), (9, 14), (11, 18)] if side == 'L' else [(55, 18), (54, 14), (52, 18)]
        tuft2 = [(12, 17), (14, 13), (16, 16)] if side == 'L' else [(51, 17), (49, 13), (47, 16)]
        d.polygon(_shift(tuft, 0, bob), fill=ink)
        d.polygon(_shift(tuft2, 0, bob), fill=ink)
        # inner ear shading line
        shade = [(6, 12), (9, 7)] if side == 'L' else [(57, 12), (54, 7)]
        d.line(_shift(shade, 0, bob), fill=ink)

    # --- head silhouette with cheek ruffs ---
    head = [(14, 15), (18, 12), (24, 10), (32, 9), (40, 10), (46, 12), (50, 15),
            (52, 20), (57, 23), (51, 25), (55, 29), (46, 28), (43, 31),
            (38, 33), (32, 34), (26, 33), (21, 31), (18, 28),
            (9, 29), (13, 25), (7, 23), (12, 20)]
    d.polygon(_shift(head, 0, bob), fill=ink)

    # --- light muzzle / cheek mask ---
    mask = [(23, 25), (27, 23), (32, 22), (37, 23), (41, 25), (42, 28),
            (39, 31), (35, 33), (29, 33), (25, 31), (22, 28)]
    d.polygon(_shift(mask, 0, bob), fill=bg)

    # --- eyes ---
    ey = 18 + bob
    _draw_eye(d, eye, 23, ey, ink, bg, look, blinking)
    _draw_eye(d, eye, 41, ey, ink, bg, look, blinking)

    # --- nose and mouth ---
    ny = bob
    if eye not in ('angry',):
        nose = [(32, 24 + ny), (35, 26 + ny), (32, 28 + ny), (29, 26 + ny)]
        d.polygon(nose, fill=ink)
        d.line([(32, 28 + ny), (32, 30 + ny)], fill=ink)
        d.line([(32, 30 + ny), (29, 31 + ny), (28, 30 + ny)], fill=ink)
        d.line([(32, 30 + ny), (35, 31 + ny), (36, 30 + ny)], fill=ink)
    else:
        # snarling mouth
        d.line([(32, 28 + ny), (32, 30 + ny)], fill=ink)
        d.line([(32, 30 + ny), (27, 29 + ny)], fill=ink)
        d.line([(32, 30 + ny), (37, 29 + ny)], fill=ink)

    if extra == 'fangs':
        # ink fangs on the light muzzle, pointing down from the snarl
        d.polygon([(28, 30 + ny), (30, 30 + ny), (29, 33 + ny)], fill=ink)
        d.polygon([(34, 30 + ny), (36, 30 + ny), (35, 33 + ny)], fill=ink)

    if extra == 'glasses':
        # round light spectacles over the eyes
        d.ellipse([17, ey - 6, 29, ey + 6], outline=bg, width=2)
        d.ellipse([35, ey - 6, 47, ey + 6], outline=bg, width=2)
        d.line([(29, ey - 1), (35, ey - 1)], fill=bg, width=2)
        d.line([(17, ey - 2), (13, ey - 3)], fill=bg, width=2)
        d.line([(47, ey - 2), (51, ey - 3)], fill=bg, width=2)
    elif extra == 'monocle':
        d.ellipse([35, ey - 6, 47, ey + 6], outline=bg, width=2)
        d.line([(45, ey + 5), (47, ey + 8), (46, ey + 10)], fill=bg)

    if eye == 'shades':
        d.line([(17, ey - 1), (35, ey - 1)], fill=bg, width=2)
        d.line([(47, ey - 1), (51, ey - 2)], fill=bg, width=2)

    # --- effects (top-centre gap between the ears, plus cheeks) ---
    if effect == 'zzz':
        z1 = phase % 4
        _draw_z(d, 30, max(0, 6 - z1), bg, big=True)
        if z1 < 3:
            _draw_z(d, 37, max(0, 2 - z1), bg)
        _draw_z(d, 24, max(0, 3 - (phase + 2) % 4), bg)
    elif effect == 'sparkle':
        sx = 38 + (phase % 2)
        sy = 2 + ((phase // 2) % 3)
        _draw_sparkle(d, sx, sy, bg, big=(phase % 2 == 0))
        _draw_sparkle(d, 23, 3 + (phase % 2), bg)
    elif effect == 'sparkle2':
        _draw_sparkle(d, 38, 1 + (phase % 4), bg, big=True)
        _draw_sparkle(d, 24, 4 - (phase % 3), bg)
        _draw_sparkle(d, 42, 9 - (phase % 3), bg)
        _draw_sparkle(d, 20, 9 - (phase % 2), bg)
    elif effect == 'heart':
        hy = (phase % 4)
        _draw_heart(d, 38, 1 + (3 - hy), bg, size=2)
        _draw_heart(d, 24, 2 + (hy % 3), bg, size=2)
    elif effect == 'tear':
        ty = ey + 4 + (phase % 4)
        d.rectangle([45, ty, 45, ty + 1], fill=bg)
        d.point([(45, ty + 2)], fill=bg)
        d.rectangle([19, ty, 19, ty], fill=bg)
    elif effect == 'dots':
        for i in range(3):
            on = ((phase // 2) % 4) > i
            if on:
                d.rectangle([30 + i * 4, 3, 31 + i * 4, 4], fill=bg)
    elif effect == 'scan':
        sx = 25 + ((phase // 2) % 7) * 2
        sy = 2 + ((phase * 2) % 5)
        d.line([(sx, sy), (sx + 5, sy)], fill=bg, width=2)
        d.point([(sx + 6, sy - 1), (sx + 6, sy + 1)], fill=bg)
    elif effect == 'upload':
        ay = 1 + ((phase * 2) % 5)
        d.line([(38, ay + 4), (38, ay)], fill=bg, width=2)
        d.line([(35, ay + 2), (38, ay)], fill=bg, width=2)
        d.line([(41, ay + 2), (38, ay)], fill=bg, width=2)
        d.point([(25, 6 - (phase % 3)), (28, 4 - (phase % 2))], fill=bg)
    elif effect == 'anger':
        ax, ay = 38, 2
        d.line([(ax, ay), (ax + 4, ay)], fill=bg)
        d.line([(ax + 2, ay - 2), (ax + 2, ay + 2)], fill=bg)
        d.line([(ax + 1, ay - 1), (ax + 3, ay + 1)], fill=bg)
        d.line([(ax + 3, ay - 1), (ax + 1, ay + 1)], fill=bg)
    elif effect == 'puff':
        py = 3 - (phase % 3)
        d.ellipse([37, max(0, py), 41, max(3, py + 3)], outline=bg)


def _mood_params(mood, phase):
    """Animation parameters for one mood at a frame number."""
    p = {'phase': phase, 'eye': 'open', 'look': 0, 'effect': None}

    if mood == 'AWAKE':
        p['bob'] = 1 if (phase % 12) in (6, 7) else 0
        p['ear_twitch'] = 1 if (phase % 18) in (3,) else 0
        p['blinking'] = (phase % 24) in (10, 11)
    elif mood == 'LOOK_R':
        p['look'] = 1
        p['ear_twitch'] = -1
        p['blinking'] = (phase % 24) in (12, 13)
    elif mood == 'LOOK_L':
        p['look'] = -1
        p['ear_twitch'] = 1
        p['blinking'] = (phase % 24) in (12, 13)
    elif mood == 'LOOK_R_HAPPY':
        p['look'] = 1
        p['ear_lift'] = 1
        p['ear_twitch'] = phase % 2
    elif mood == 'LOOK_L_HAPPY':
        p['look'] = -1
        p['ear_lift'] = 1
        p['ear_twitch'] = -(phase % 2)
    elif mood in ('SLEEP', 'SLEEP2'):
        p['eye'] = 'closed'
        p['ear_droop'] = 2
        p['bob'] = 1 if (phase % 12) >= 6 else 0
        p['effect'] = 'zzz'
    elif mood == 'BORED':
        p['eye'] = 'half'
        p['ear_droop'] = 1
        p['bob'] = 1 if (phase % 16) >= 8 else 0
        p['effect'] = 'dots'
    elif mood == 'INTENSE':
        p['eye'] = 'narrow'
        p['look'] = 1 if (phase % 4) < 2 else -1
        p['ear_lift'] = 1
        p['effect'] = 'scan'
    elif mood == 'COOL':
        p['eye'] = 'shades'
        p['ear_twitch'] = 1 if (phase % 8) < 4 else -1
        p['effect'] = 'sparkle'
    elif mood == 'HAPPY':
        p['eye'] = 'happy'
        p['ear_lift'] = 1
        p['ear_twitch'] = 1 if (phase % 4) < 2 else 0
        p['bob'] = 1 if (phase % 4) >= 2 else 0
        p['effect'] = 'sparkle'
    elif mood == 'GRATEFUL':
        p['eye'] = 'happy'
        p['ear_lift'] = 1
        p['bob'] = 1 if (phase % 10) >= 5 else 0
        p['effect'] = 'heart'
    elif mood == 'EXCITED':
        p['eye'] = 'wide'
        p['ear_lift'] = 1
        p['ear_twitch'] = 1 if (phase % 2) == 0 else -1
        p['bob'] = 1 if (phase % 4) >= 2 else 0
        p['effect'] = 'sparkle2'
    elif mood == 'MOTIVATED':
        p['ear_lift'] = 1
        p['look'] = 0
        p['ear_twitch'] = 1 if (phase % 10) < 2 else 0
        p['effect'] = 'sparkle'
    elif mood == 'DEMOTIVATED':
        p['eye'] = 'half'
        p['ear_droop'] = 3
        p['bob'] = 1
        p['effect'] = 'puff'
    elif mood == 'SMART':
        p['extra'] = 'glasses'
        p['ear_lift'] = 1
        p['ear_twitch'] = 1 if (phase % 12) in (2, 3) else 0
        p['effect'] = 'sparkle'
    elif mood == 'LONELY':
        p['eye'] = 'sad'
        p['ear_droop'] = 3
        p['bob'] = 1
        p['effect'] = 'tear'
    elif mood == 'SAD':
        p['eye'] = 'closed_sad'
        p['ear_droop'] = 3
        p['bob'] = 1
        p['effect'] = 'tear'
    elif mood == 'ANGRY':
        p['eye'] = 'angry'
        p['extra'] = 'fangs'
        p['ear_lift'] = 1
        p['ear_twitch'] = 1 if (phase % 4) < 2 else -1
        p['effect'] = 'anger'
    elif mood == 'FRIEND':
        p['eye'] = 'heart'
        p['ear_lift'] = 1
        p['bob'] = 1 if (phase % 8) >= 4 else 0
        p['effect'] = 'heart'
    elif mood == 'BROKEN':
        p['eye'] = 'x'
        p['ear_droop'] = 2
        p['ear_twitch'] = 1
        p['effect'] = 'dots'
    elif mood == 'DEBUG':
        p['extra'] = 'monocle'
        p['look'] = 1 if (phase % 6) < 3 else -1
        p['effect'] = 'scan'
    elif mood in ('UPLOAD', 'UPLOAD1', 'UPLOAD2'):
        p['eye'] = 'open'
        p['ear_lift'] = 1
        p['ear_twitch'] = 1 if (phase % 4) < 2 else 0
        p['blinking'] = (phase % 6) in (3,)
        p['effect'] = 'upload'
    else:
        return _mood_params('AWAKE', phase)
    return p


def render_fennec(mood, phase, ink=0, bg=255):
    """Return a 64x36 '1' image of the fennec fox in the given mood."""
    img = Image.new('1', (GW, GH), bg)
    d = ImageDraw.Draw(img)
    p = _mood_params(mood, phase)
    _draw_fox(d, ink, bg, p)
    return img


def render_fox_image(mood, phase, ink=0, bg=255, width=64, height=36):
    img = render_fennec(mood, phase, ink, bg)
    if (width, height) != (GW, GH):
        img = img.resize((width, height), Image.NEAREST)
    return img


class FennecFace(Widget):
    """Animated fennec fox face widget."""

    ANIMATED = True

    def __init__(self, value, position=(0, 0), color=0, width=64, height=36, fps=FPS):
        super(FennecFace, self).__init__(position, color)
        self.value = value
        self.width = width
        self.height = height
        self.fps = fps
        self._start = time.time()
        self._mood = 'AWAKE'

    def mood(self):
        return mood_for_face(self.value)

    def frame(self):
        return int((time.time() - self._start) * self.fps)

    def draw(self, canvas, drawer):
        mood = self.mood()
        ink = self.color
        bg = 0xFF if ink == 0x00 else 0x00
        frame = self.frame()
        # Blink and twitch need a per-state cycle length; using a long common
        # cycle is fine because the mood parameters take phase modulo values.
        phase = frame % 240
        img = render_fox_image(mood, phase, ink=ink, bg=bg,
                               width=self.width, height=self.height)
        canvas.paste(img, self.xy)


class FennecMini(Widget):
    """Small animated fennec fox face used for the closest peer icon."""

    ANIMATED = True

    def __init__(self, value=None, position=(0, 0), color=0, width=18, height=12, fps=4.0):
        super(FennecMini, self).__init__(position, color)
        self.value = value
        self.width = width
        self.height = height
        self.fps = fps
        self._start = time.time()

    def draw(self, canvas, drawer):
        if self.value is None:
            return
        ink = self.color
        bg = 0xFF if ink == 0x00 else 0x00
        mood = mood_for_face(self.value)
        phase = int((time.time() - self._start) * self.fps) % 240
        big = render_fennec(mood, phase, ink=ink, bg=bg).convert('L')
        small = big.resize((self.width, self.height), Image.BOX)
        img = small.point(lambda v: bg if v >= 128 else ink).convert('1')
        canvas.paste(img, self.xy)
