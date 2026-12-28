"""Génère icon.png et icon.ico (étiquette + lecture, dégradé violet Nomia)."""
from PIL import Image, ImageDraw, ImageFilter

S = 1024


def gradient(size, c1, c2):
    g = Image.new("RGB", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2 * size)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))
    return g


# fond : carré arrondi, dégradé violet → bleu
bg = gradient(S, (150, 125, 255), (84, 70, 214))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=230, fill=255)
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
img.paste(bg, (0, 0), mask)

# ombre portée de l'étiquette
tag = [(150, 330), (610, 330), (860, 512), (610, 694), (150, 694)]
tag = [(150, 300), (640, 300), (890, 512), (640, 724), (150, 724)]
tag = [(130, 300), (650, 300), (900, 512), (650, 724), (130, 724)]
sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(sh)
d.rounded_rectangle((130, 316, 770, 740), radius=70, fill=(20, 10, 80, 120))
d.polygon([(650, 316), (900, 528), (650, 740)], fill=(20, 10, 80, 120))
sh = sh.filter(ImageFilter.GaussianBlur(22))
img = Image.alpha_composite(img, sh)

# étiquette blanche (rectangle arrondi + pointe)
lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(lay)
d.rounded_rectangle((130, 300, 770, 724), radius=70, fill=(255, 255, 255, 255))
d.polygon([(640, 300), (905, 512), (640, 724)], fill=(255, 255, 255, 255))
# trou de l'étiquette
d.ellipse((770, 470, 854, 554), fill=(0, 0, 0, 0))
# bande « film » perforée à gauche
for i in range(4):
    y = 352 + i * 90
    d.rounded_rectangle((165, y, 215, y + 54), radius=14, fill=(124, 108, 240, 255))
# triangle lecture
d.polygon([(330, 400), (330, 624), (555, 512)], fill=(124, 108, 240, 255))
img = Image.alpha_composite(img, lay)

# petite pastille verte « ✔ » en bas à droite
d = ImageDraw.Draw(img)
cx, cy, r = 800, 800, 130
d.ellipse((cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14), fill=(84, 70, 214, 255))
d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(74, 222, 128, 255))
d.line([(cx - 62, cy + 2), (cx - 18, cy + 50), (cx + 66, cy - 52)], fill=(255, 255, 255, 255), width=40, joint="curve")
for x, y in ((cx - 62, cy + 2), (cx - 18, cy + 50), (cx + 66, cy - 52)):
    d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=(255, 255, 255, 255))

img.resize((512, 512), Image.LANCZOS).save("icon.png")
img.save("icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
print("ok")
