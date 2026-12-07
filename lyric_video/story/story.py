#!/usr/bin/env python3
"""Storytime animé : "J'ai failli me faire arnaquer" (script original).

  python3 story.py --lyrics story.json --audio mix.m4a --duration 54.4 --hero dark --night --out video.mp4
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFilter
import cartoon2 as C
import love as L
import rap3 as R
from cartoon2 import W, H, INK, ACC, LW, ease, eob, clamp, shade, glow, default_pose, big_text, burst, bubble, paste, bill_img, font

MOM = dict(skin=(214, 164, 124), skin_d=(186, 132, 96), jacket=(150, 90, 170), jacket_d=(120, 66, 140),
           sleeve=(150, 90, 170), sleeve_d=(120, 66, 140), cuff=(240, 230, 245), pants=(60, 60, 90),
           shoe=(120, 80, 60), sole=(200, 190, 180), shoe_acc=(120, 80, 60), hat="bun", hat_col=(90, 70, 60),
           hair=(110, 86, 74), chain=False, patch=False, tee=(250, 245, 240), earrings=True, lashes=True)
RED = (230, 40, 60)
GREEN = (60, 200, 110)


def P(**kw):
    def f(t, talk):
        p = default_pose(t, talk)
        p.update({k: (v(t) if callable(v) and not k.endswith("_prop") else v) for k, v in kw.items()})
        return p
    return f


# ====================================================================== accessoires
def phone_ui(fr, x, y, w, h, draw_screen, ang=0, k=1.0):
    """Grand telephone dessine sur un calque, contenu de l'ecran fourni par draw_screen(d, x0, y0, x1, y1)."""
    if k < 0.03:
        return
    im = Image.new("RGBA", (int(w + 40), int(h + 40)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 50, fill=(16, 16, 22), outline=INK, width=8)
    d.rounded_rectangle([36, 60, 4 + w, h - 4], 34, fill=(24, 28, 44))
    d.rounded_rectangle([20 + w / 2 - 50, 34, 20 + w / 2 + 50, 50], 8, fill=(40, 40, 50))
    draw_screen(d, 36, 60, 4 + w, h - 4)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k)))).rotate(ang, expand=True, resample=Image.BICUBIC)
    fr.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))


def avatar(d, cx, cy, r, st, tears=False):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=st["skin"], outline=INK, width=5)
    if st["hat"] == "bun":
        d.chord([cx - r - 4, cy - r - 10, cx + r + 4, cy + r * 0.2], 180, 360, fill=st["hair"], outline=INK, width=4)
        d.ellipse([cx - r * 0.35, cy - r * 1.45, cx + r * 0.35, cy - r * 0.8], fill=st["hair"], outline=INK, width=4)
    else:
        d.chord([cx - r - 4, cy - r - 12, cx + r + 4, cy + r * 0.15], 180, 360, fill=st["hat_col"], outline=INK, width=4)
    for e in (-1, 1):
        if st.get("glow"):
            d.ellipse([cx + e * r * 0.38 - r * 0.2, cy - r * 0.15, cx + e * r * 0.38 + r * 0.2, cy + r * 0.12], fill=st["glow"], outline=INK, width=3)
        else:
            d.ellipse([cx + e * r * 0.38 - r * 0.1, cy - r * 0.15, cx + e * r * 0.38 + r * 0.1, cy + r * 0.08], fill=INK)
        if tears:
            d.ellipse([cx + e * r * 0.45 - r * 0.08, cy + r * 0.12, cx + e * r * 0.45 + r * 0.08, cy + r * 0.36], fill=(110, 190, 255), outline=INK, width=2)
    if tears:
        d.arc([cx - r * 0.3, cy + r * 0.35, cx + r * 0.3, cy + r * 0.7], 200, 340, fill=INK, width=4)
    else:
        d.arc([cx - r * 0.3, cy + r * 0.2, cx + r * 0.3, cy + r * 0.5], 20, 160, fill=INK, width=4)


def waveform(d, x0, y0, x1, y1, t, amp, col):
    n = 28
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        h = (y1 - y0) * 0.45 * amp * (0.3 + 0.7 * abs(math.sin(t * 9 + i * 0.7) * math.sin(t * 4.3 + i * 1.3)))
        cy = (y0 + y1) / 2
        d.rounded_rectangle([x - 5, cy - h - 3, x + 5, cy + h + 3], 5, fill=col)


def dog(fr, x, y, s, t, tilt=0.0):
    d = ImageDraw.Draw(fr)
    brown, light = (190, 130, 70), (240, 210, 170)
    wag = 30 * math.sin(t * 14)
    d.line([x + 110 * s, y - 80 * s, x + 170 * s, y - 150 * s - wag * s * 0.3], fill=INK, width=int(26 * s))
    d.line([x + 110 * s, y - 80 * s, x + 170 * s, y - 150 * s - wag * s * 0.3], fill=brown, width=int(16 * s))
    d.ellipse([x - 120 * s, y - 170 * s, x + 130 * s, y], fill=brown, outline=INK, width=6)
    d.ellipse([x - 60 * s, y - 120 * s, x + 50 * s, y - 10 * s], fill=light)
    for lx in (-80, -20, 40, 90):
        d.rounded_rectangle([x + lx * s - 16 * s, y - 40 * s, x + lx * s + 16 * s, y + 10 * s], int(12 * s), fill=brown, outline=INK, width=4)
    hx, hy = x - 110 * s, y - 210 * s
    a = math.radians(tilt)
    for k in (-1, 1):  # oreilles tombantes
        ex = hx + k * 70 * s
        d.ellipse([ex - 34 * s, hy - 30 * s + k * a * 20, ex + 34 * s, hy + 70 * s + k * a * 20], fill=(130, 80, 40), outline=INK, width=5)
    d.ellipse([hx - 80 * s, hy - 70 * s, hx + 80 * s, hy + 70 * s], fill=brown, outline=INK, width=6)
    d.ellipse([hx - 44 * s, hy + 6 * s, hx + 44 * s, hy + 66 * s], fill=light, outline=INK, width=4)
    d.ellipse([hx - 16 * s, hy + 8 * s, hx + 16 * s, hy + 30 * s], fill=INK)
    for k in (-1, 1):
        d.ellipse([hx + k * 32 * s - 13 * s, hy - 26 * s, hx + k * 32 * s + 13 * s, hy + 2 * s], fill=INK)
        d.ellipse([hx + k * 32 * s - 4 * s, hy - 20 * s, hx + k * 32 * s + 4 * s, hy - 12 * s], fill=(255, 255, 255))
    d.chord([hx - 18 * s, hy + 34 * s, hx + 18 * s, hy + 70 * s], 0, 180, fill=(240, 100, 120), outline=INK, width=3)
    d.rounded_rectangle([hx - 60 * s, hy + 70 * s, hx + 60 * s, hy + 90 * s], int(8 * s), fill=RED, outline=INK, width=3)
    d.ellipse([hx - 12 * s, hy + 84 * s, hx + 12 * s, hy + 108 * s], fill=ACC, outline=INK, width=3)


def shadow_figure(fr, x, y, s, t, screen=True):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(x - 90 * s, y - 520 * s), (x + 90 * s, y - 520 * s), (x + 200 * s, y), (x - 200 * s, y)], fill=(8, 6, 14, 250), outline=INK + (255,))
    d.ellipse([x - 120 * s, y - 720 * s, x + 120 * s, y - 470 * s], fill=(8, 6, 14, 255), outline=INK + (255,))
    d.ellipse([x - 78 * s, y - 660 * s, x + 78 * s, y - 520 * s], fill=(0, 0, 0, 255))
    for k in (-1, 1):
        d.ellipse([x + k * 30 * s - 12 * s, y - 610 * s, x + k * 30 * s + 12 * s, y - 590 * s], fill=(240, 240, 255, 255))
    fr.alpha_composite(lay)
    if screen:
        sx, sy = x + 60 * s, y - 380 * s
        glow(fr, sx, sy, 120 * s, (110, 230, 255), int(120 + 80 * C.VOC[0]))
        d = ImageDraw.Draw(fr)
        d.rounded_rectangle([sx - 40 * s, sy - 70 * s, sx + 40 * s, sy + 70 * s], int(12 * s), fill=(110, 230, 255), outline=INK, width=4)
        waveform(d, sx - 32 * s, sy - 30 * s, sx + 32 * s, sy + 30 * s, t, 1.0, (20, 40, 80))


def stamp(fr, txt, x, y, k, ang=-12, col=RED):
    if k < 0.03:
        return
    f = font(130)
    tw = f.getlength(txt)
    im = Image.new("RGBA", (int(tw + 120), 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, im.width - 20, 240], 24, outline=col, width=16)
    d.text((im.width / 2, 130), txt, font=f, fill=col, anchor="mm")
    sc = 2.4 - 1.4 * k  # arrive de pres puis se pose (sans tremblement)
    im = im.resize((int(im.width * sc * 0.8), int(im.height * sc * 0.8))).rotate(ang, expand=True, resample=Image.BICUBIC)
    a = im.getchannel("A").point(lambda v: int(v * min(1, k * 1.4)))
    im.putalpha(a)
    fr.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))


# ====================================================================== scenes (1 par phrase)
CLOSE = dict(hx=540, hero_s=1.45, hero_gy=2280)


def s1(c):  # 800 balles
    lt = c["lt"]
    def front(fr, c):
        b = bill_img()
        for i in range(5):
            k = eob((lt - 0.3 - i * 0.12) / 0.3)
            paste(fr, b, 300 + i * 120, 760 - 40 * math.sin(c["t"] * 2 + i), ang=(i - 2) * 12, k=0.5 * k)
        big_text(fr, 540, 600, "800 €", 150, eob((lt - 0.2) / 0.3), col=(150, 230, 140))
    return dict(hero=P(mouth="talk", look=(0, 0), brows="up"), front=front, **CLOSE)


def s2(c):  # pas ma mere -> ARNAQUE
    lt = c["lt"]
    def front(fr, c):
        b = bill_img()
        for i in range(5):
            paste(fr, b, 300 + i * 120, 760, ang=(i - 2) * 12, k=0.5)
        stamp(fr, "ARNAQUE", 540, 760, ease((lt - 0.15) / 0.25))
    return dict(hero=P(brows="skeptic", look=(1, 0), mouth="smirk"), front=front, **CLOSE)


def s3(c):  # le tel sonne
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        y = c["gy"] - 330
        d.rounded_rectangle([480, y, 1060, y + 44], 10, fill=(120, 76, 46), outline=INK, width=6)
        sh = 6 * math.sin(c["t"] * 60) if (lt % 0.9) < 0.55 else 0
        px, py = 770 + sh, y - 12
        d.rounded_rectangle([px - 110, py - 36, px + 110, py + 6], 12, fill=(16, 16, 22), outline=INK, width=5)
        d.rounded_rectangle([px - 96, py - 30, px + 96, py], 8, fill=(110, 230, 200))
        for i in range(3):
            r = 140 + i * 40 + 30 * ((c["t"] * 2) % 1)
            d.arc([px - r, py - r, px + r, py + r], 200, 340, fill=ACC, width=7)
        big_text(fr, 780, y - 330, "DRRRING", 90, eob((lt - 0.1) / 0.3), ang=8, col=ACC)
    return dict(hero=P(look=(1, 0.5), brows="up", mouth="o"), hx=280, front=front)


def s4(c):  # numero inconnu
    lt = c["lt"]
    def screen(d, x0, y0, x1, y1):
        cx = (x0 + x1) / 2
        d.text((cx, y0 + 80), "Appel entrant", font=font(34), fill=(200, 200, 220), anchor="mm")
        d.ellipse([cx - 80, y0 + 140, cx + 80, y0 + 300], fill=(60, 60, 80), outline=INK, width=5)
        d.text((cx, y0 + 220), "?", font=font(120), fill=(220, 220, 240), anchor="mm")
        d.text((cx, y0 + 360), "NUMÉRO", font=font(56), fill=(255, 255, 255), anchor="mm")
        d.text((cx, y0 + 420), "INCONNU", font=font(56), fill=(255, 255, 255), anchor="mm")
        d.text((cx, y0 + 480), "+33 7 •• •• •• ••", font=font(30), fill=(160, 160, 190), anchor="mm")
        pulse = 1 + 0.1 * math.sin(c["t"] * 8)
        for bx, col in ((cx - 110, RED), (cx + 110, GREEN)):
            r = 52 * (pulse if col == GREEN else 1)
            d.ellipse([bx - r, y1 - 150 - r, bx + r, y1 - 150 + r], fill=col, outline=INK, width=5)
    return dict(hero=P(rh=(60, -560), look=(1, 0), brows="skeptic", mouth="flat"), hx=200,
                front=lambda fr, c: phone_ui(fr, 690, 1060, 440, 860, screen, ang=-4, k=eob(lt / 0.3)))


def s5(c):  # elle pleure
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        k = eob((lt - 0.2) / 0.3)
        x, y = 560, c["gy"] - 1130
        if k > 0.05:
            d.rounded_rectangle([x, y, x + 400 * k, y + 280 * k], int(60 * k), fill=(255, 255, 255), outline=INK, width=6)
            d.polygon([(x + 40 * k, y + 270 * k), (x - 30 * k, y + 330 * k), (x + 110 * k, y + 270 * k)], fill=(255, 255, 255), outline=INK)
            avatar(d, x + 120 * k, y + 140 * k, 80 * k, MOM, tears=True)
            waveform(d, x + 220 * k, y + 80 * k, x + 380 * k, y + 200 * k, c["t"], 0.6 + 0.4 * C.VOC[0], (150, 90, 170))
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, brows="sad", mouth="o", look=(1, -0.5)), hx=300, front=front)


def s6(c):  # accident, payer
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        k = eob((lt - 0.15) / 0.3)
        x, y = 470, c["gy"] - 1180
        if k > 0.05:
            d.rounded_rectangle([x, y, x + 560 * k, y + 360 * k], int(60 * k), fill=(255, 255, 255), outline=INK, width=6)
            d.polygon([(x + 40 * k, y + 350 * k), (x - 40 * k, y + 420 * k), (x + 120 * k, y + 350 * k)], fill=(255, 255, 255), outline=INK)
        if k > 0.6:
            R.sportscar(fr, x + 200, y + 260, 0.28, (90, 150, 220), c["t"], 0)
            d = ImageDraw.Draw(fr)
            burst(d, x + 320, y + 200, 1.2, ACC)
            d.rounded_rectangle([x + 400, y + 90, x + 480, y + 230], 12, fill=(16, 16, 22), outline=INK, width=4)   # telephone casse
            d.line([(x + 410, y + 110), (x + 450, y + 160), (x + 430, y + 200), (x + 470, y + 220)], fill=(220, 220, 240), width=4)
            big_text(fr, x + 300, y + 80, "€€€", 70, 1.0, col=RED)
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, brows="sad", mouth="o", look=(1, -0.5)), hx=250, front=front)


def s7(c):  # c'etait sa voix
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        k = eob((lt - 0.1) / 0.3)
        if k > 0.05:
            cx, cy = 540, 880
            d.ellipse([cx - 330 * k, cy - 200 * k, cx + 330 * k, cy + 200 * k], fill=(255, 255, 255), outline=INK, width=6)
            avatar(d, cx - 190 * k, cy, 100 * k, MOM)
            waveform(d, cx - 60 * k, cy - 120 * k, cx + 290 * k, cy + 120 * k, c["t"], 0.5 + 0.5 * C.VOC[0], (150, 90, 170))
        big_text(fr, 540, 1150, "100% ELLE", 80, eob((lt - 0.5) / 0.3), ang=-6, col=(255, 255, 255))
    return dict(hero=P(brows="up", mouth="o", look=(0, -1)), front=front, **CLOSE)


def s8(c):  # ca devient bizarre
    lt = c["lt"]
    def pre(fr, c):
        fr.alpha_composite(Image.new("RGBA", (W, H), (60, 0, 90, int(90 * ease(lt / 0.6)))))
    def front(fr, c):
        rnd = random.Random(8)
        for i in range(7):
            x, y = rnd.randint(120, 960), rnd.randint(560, 1300)
            big_text(fr, x, y + 20 * math.sin(c["t"] * 2 + i), "?", rnd.randint(90, 150), eob((lt - i * 0.12) / 0.3), ang=rnd.randint(-20, 20), col=(200, 160, 255))
    return dict(hero=P(brows="skeptic", mouth="flat", look=(1, 0)), pre_hero=pre, front=front, hx=540, hero_s=1.2, hero_gy=2120)


def baby_photo(fr, x, y, k):
    if k < 0.05:
        return
    d = ImageDraw.Draw(fr)
    w, h = 300 * k, 360 * k
    d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=(250, 246, 236), outline=INK, width=6)
    d.rectangle([x - w / 2 + 20 * k, y - h / 2 + 20 * k, x + w / 2 - 20 * k, y + h / 2 - 70 * k], fill=(170, 220, 240))
    st = C.ACTIVE[0]
    cx, cy, r = x, y - 20 * k, 70 * k
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=st["skin"], outline=INK, width=4)
    d.ellipse([cx - 14 * k, cy - r - 20 * k, cx + 14 * k, cy - r + 6 * k], fill=st["hair"])
    for e in (-1, 1):
        d.ellipse([cx + e * 26 * k - 8 * k, cy - 14 * k, cx + e * 26 * k + 8 * k, cy + 4 * k], fill=INK)
    d.ellipse([cx - 22 * k, cy + 20 * k, cx + 22 * k, cy + 44 * k], fill=(120, 190, 255), outline=INK, width=3)   # tetine
    d.text((x, y + h / 2 - 36 * k), "6 ANS", font=font(int(40 * k) + 1), fill=INK, anchor="mm")


def s9(c):  # surnom d'enfance
    lt = c["lt"]
    def front(fr, c):
        baby_photo(fr, 760, 820 + 10 * math.sin(c["t"] * 2), eob((lt - 0.2) / 0.3))
        d = ImageDraw.Draw(fr)
        L.heart(d, 900, 640, 46 * eob((lt - 0.5) / 0.3))
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, brows="up", mouth="o", look=(1, -1)), hx=280, front=front)


def s10(c):  # personne le connait, a part elle
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        k = eob((lt - 0.15) / 0.3)
        x, y = 760, 820
        if k > 0.05:
            glow(fr, x, y, 200 * k, ACC, 120)
            d = ImageDraw.Draw(fr)
            d.rectangle([x - 170 * k, y - 200 * k, x + 170 * k, y + 200 * k], fill=ACC, outline=INK, width=6)
            d.rectangle([x - 140 * k, y - 170 * k, x + 140 * k, y + 170 * k], fill=(250, 236, 220))
            avatar(d, x, y - 10 * k, 100 * k, MOM)
            d.rounded_rectangle([x - 50 * k, y + 120 * k, x + 50 * k, y + 200 * k], int(10 * k), fill=(90, 90, 110), outline=INK, width=4)  # cadenas
            d.arc([x - 34 * k, y + 70 * k, x + 34 * k, y + 150 * k], 180, 360, fill=INK, width=int(10 * k) + 1)
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, mouth="smile", look=(1, -0.5)), hx=280, front=front)


def bank_screen(c, finger=0.0, alert=False):
    def screen(d, x0, y0, x1, y1):
        cx = (x0 + x1) / 2
        d.rectangle([x0, y0, x1, y0 + 120], fill=(40, 90, 200))
        d.text((cx, y0 + 60), "MA BANQUE", font=font(44), fill=(255, 255, 255), anchor="mm")
        d.text((cx, y0 + 190), "Virement", font=font(40), fill=(200, 200, 230), anchor="mm")
        d.text((cx, y0 + 290), "800,00 €", font=font(96), fill=(255, 255, 255), anchor="mm")
        d.text((cx, y0 + 380), "à : Maman (nouveau)", font=font(30), fill=(170, 170, 200), anchor="mm")
        pulse = 1 + 0.06 * math.sin(c["t"] * 8)
        bw, bh = 150 * pulse, 50 * pulse
        d.rounded_rectangle([cx - bw, y1 - 190 - bh, cx + bw, y1 - 190 + bh], 40, fill=RED if alert else GREEN, outline=INK, width=5)
        d.text((cx, y1 - 190), "VALIDER", font=font(48), fill=(255, 255, 255), anchor="mm")
        if finger > 0:
            fx, fy = cx + 40, y1 - 190 + 260 * (1 - finger)
            d.rounded_rectangle([fx - 34, fy, fx + 34, fy + 220], 30, fill=C.ACTIVE[0]["skin"], outline=INK, width=5)
            d.ellipse([fx - 22, fy + 6, fx + 22, fy + 40], fill=(240, 220, 210))
    return screen


def s11(c):  # appli de banque
    lt = c["lt"]
    return dict(hero=P(brows="angry", mouth="flat", look=(1, 0.5)), hx=180, hero_s=0.95,
                front=lambda fr, c: phone_ui(fr, 690, 1080, 480, 900, bank_screen(c, finger=ease((lt - 0.3) / 1.0) * 0.6), k=eob(lt / 0.3)))


def s12(c):  # meme pas le pire
    lt = c["lt"]
    def pre(fr, c):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        a = int(90 + 60 * C.VOC[0])
        for i in range(40):
            d.rectangle([i * 6, i * 10, W - i * 6, H - i * 10], outline=(200, 0, 30, max(0, a - i * 3)), width=10)
        fr.alpha_composite(lay)
    return dict(hero=P(brows="angry", mouth="flat", look=(1, 0.5)), hx=180, hero_s=0.95, pre_hero=pre,
                front=lambda fr, c: phone_ui(fr, 690, 1080, 480, 900, bank_screen(c, finger=0.6 + 0.35 * ease(lt / 1.6), alert=True)))


def s13(c):  # le chien
    lt = c["lt"]
    def front(fr, c):
        dog(fr, 780, c["gy"] - 10, 1.0, c["t"], tilt=20 * math.sin(c["t"] * 2))
        big_text(fr, 680, c["gy"] - 560, "OUAF ?", 90, eob((lt - 0.4) / 0.3), ang=8, col=(255, 255, 255))
        big_text(fr, 300, c["gy"] - 1060, "?", 150, eob((lt - 1.2) / 0.3), ang=-10)
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, brows="skeptic", mouth="flat", look=(1, 1)), hx=260, front=front)


def s14(c):  # le nom de mamie ?
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        k = eob((lt - 0.2) / 0.3)
        x, y = 470, c["gy"] - 1150
        if k > 0.05:
            d.rounded_rectangle([x, y, x + 560 * k, y + 220 * k], int(50 * k), fill=ACC, outline=INK, width=6)
            d.polygon([(x + 40 * k, y + 210 * k), (x - 40 * k, y + 280 * k), (x + 120 * k, y + 210 * k)], fill=ACC, outline=INK)
            d.text((x + 280 * k, y + 75 * k), "C'EST QUOI LE NOM", font=font(int(46 * k) + 1), fill=INK, anchor="mm")
            d.text((x + 280 * k, y + 145 * k), "DE MAMIE ?", font=font(int(56 * k) + 1), fill=INK, anchor="mm")
    return dict(hero=P(rh=(140, -700), rh_prop=L.phone_glow, brows="angry", mouth="talk", look=(1, 0)), hx=260, front=front)


def s15(c):  # silence
    lt = c["lt"]
    def front(fr, c):
        fr.alpha_composite(Image.new("RGBA", (W, H), (4, 4, 10, int(225 * ease(lt / 0.4)))))
        def screen(d, x0, y0, x1, y1):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            d.line([x0 + 30, cy, x1 - 30, cy], fill=(110, 230, 200), width=6)
            d.text((cx, cy - 120), "• • •", font=font(70), fill=(110, 230, 200), anchor="mm")
        phone_ui(fr, 540, 1000, 360, 680, screen)
        for k_ in (-1, 1):  # seuls ses yeux brillent
            ex, ey = 540 + k_ * 0.92 * 1.45 * 40 + 0 * 0, 2280 - 0.92 * 1.45 * 695
            C.glow(fr, 540 + k_ * 53, 1352, 40, (255, 176, 20), 150)
    return dict(hero=P(mouth="flat", look=(0, 0), brows="angry"), front=front, **CLOSE)


def s16(c):  # elle raccroche
    lt = c["lt"]
    def screen(d, x0, y0, x1, y1):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        d.ellipse([cx - 90, cy - 180, cx + 90, cy], fill=RED, outline=INK, width=6)
        d.text((cx, cy - 90), "✕" if False else "X", font=font(110), fill=(255, 255, 255), anchor="mm")
        d.text((cx, cy + 80), "APPEL", font=font(64), fill=(255, 255, 255), anchor="mm")
        d.text((cx, cy + 150), "TERMINÉ", font=font(64), fill=RED, anchor="mm")
        d.text((cx, cy + 230), "00:47", font=font(36), fill=(170, 170, 200), anchor="mm")
    return dict(hero=P(brows="up", mouth="o", look=(1, 0)), hx=200, front=lambda fr, c: phone_ui(fr, 690, 1060, 440, 860, screen, ang=4, k=eob(lt / 0.25)))


def couch_tv(fr, c):
    d = ImageDraw.Draw(fr)
    y = c["gy"]
    # tele qui eclaire la piece
    glow(fr, 880, 820, 230, (120, 170, 255), int(90 + 40 * math.sin(c["t"] * 5)))
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([700, 680, 1060, 900], 14, fill=(20, 20, 26), outline=INK, width=6)
    d.rectangle([716, 696, 1044, 884], fill=(80 + int(40 * math.sin(c["t"] * 3)), 130, 220))
    d.rectangle([860, 900, 900, 960], fill=INK)
    # canape
    d.rounded_rectangle([60, y - 420, 640, y - 230], 50, fill=(200, 80, 90), outline=INK, width=LW)
    d.rounded_rectangle([40, y - 260, 660, y - 120], 40, fill=(220, 96, 104), outline=INK, width=LW)
    for ax in (40, 600):
        d.rounded_rectangle([ax, y - 330, ax + 60, y - 120], 30, fill=(190, 70, 80), outline=INK, width=6)
    for lx in (90, 610):
        d.rectangle([lx - 12, y - 120, lx + 12, y - 70], fill=(110, 70, 40))


def mom_on_couch(kind, lt):
    def f(t, talk):
        p = default_pose(t, 0, 1.2)
        p["talk"] = 0
        if kind == "chill":
            p.update(lh=(-140, -420), lh_prop=L.prop_popcorn if False else None, rh=(80, -640), mouth="smile", look=(1, 0), eyes="sleepy")
        elif kind == "shrug":
            p.update(lh=(-240, -620), rh=(240, -620), lh_shape="open", rh_shape="open", brows="up", mouth="o", look=(0, 0))
        elif kind == "worried":
            p.update(rh=(140, -700), rh_prop=L.phone_glow, brows="sad", mouth="talk", talk=0.35 + 0.3 * abs(math.sin(t * 7)), look=(-0.5, 0))
        return p
    return f


def s17(c):  # elle va tres bien, devant sa serie
    lt = c["lt"]
    return dict(hero=None, back=couch_tv, extras=[dict(x=330, style=MOM, posefn=mom_on_couch("chill", lt), s=0.8, gy_off=-150)],
                front=lambda fr, c: big_text(fr, 880, 600, "ÉPISODE 4", 60, eob((lt - 0.3) / 0.3), ang=-6, col=(200, 220, 255)))


def s18(c):  # elle m'a jamais appele
    lt = c["lt"]
    return dict(hero=None, back=couch_tv, extras=[dict(x=330, style=MOM, posefn=mom_on_couch("shrug", lt), s=0.8, gy_off=-150)],
                front=lambda fr, c: big_text(fr, 330, c["gy"] - 1000, "MOI ?", 100, eob((lt - 0.2) / 0.3), ang=8, col=(255, 255, 255)))


def s19(c):  # pas dormi
    lt = c["lt"]
    def back(fr, c):
        d = ImageDraw.Draw(fr)
        y = c["gy"] - 200
        d.rounded_rectangle([60, y - 220, 1020, y + 140], 30, fill=(110, 70, 50), outline=INK, width=LW)  # lit
        d.rounded_rectangle([100, y - 160, 360, y - 40], 40, fill=(240, 240, 250), outline=INK, width=6)  # oreiller
        R.head_in_car(d, 240, y - 140, C.ACTIVE[0], 1.4, look=0)
        d.rounded_rectangle([300, y - 90, 1000, y + 100], 40, fill=(60, 80, 150), outline=INK, width=LW)  # couverture
        for x in range(380, 980, 120):
            d.line([x, y - 80, x - 30, y + 90], fill=(80, 100, 170), width=6)
        # reveil 03:00
        d.rounded_rectangle([780, y - 420, 1000, y - 300], 18, fill=(20, 18, 26), outline=INK, width=6)
        d.text((890, y - 360), "03:00", font=font(70), fill=RED, anchor="mm")
        glow(fr, 890, y - 360, 90, RED, 70)
    def front(fr, c):
        big_text(fr, 300, 760, "Z ?", 90, eob((lt - 0.4) / 0.3), ang=-8, col=(200, 200, 255))
    return dict(hero=None, back=back, front=front)


def s20(c):  # elle m'a dit : ce matin, quelqu'un m'a appelee
    lt = c["lt"]
    return dict(hero=None, back=couch_tv, extras=[dict(x=330, style=MOM, posefn=mom_on_couch("worried", lt), s=0.8, gy_off=-150)],
                front=lambda fr, c: big_text(fr, 820, 1100, "...", 120, eob((lt - 0.3) / 0.3), col=(255, 255, 255)))


def s21(c):  # avec ta voix (twist)
    lt = c["lt"]
    def screen(d, x0, y0, x1, y1):
        cx = (x0 + x1) / 2
        d.text((cx, y0 + 70), "Appel de ce matin", font=font(32), fill=(200, 200, 220), anchor="mm")
        avatar(d, cx, y0 + 250, 110, C.ACTIVE[0])
        d.text((cx, y0 + 430), "TON FILS ?", font=font(64), fill=(255, 255, 255), anchor="mm")
        waveform(d, x0 + 40, y0 + 480, x1 - 40, y0 + 600, c["t"], 0.5 + 0.5 * C.VOC[0], (255, 176, 20))
    def front(fr, c):
        fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * ease(lt / 0.3)))))
        phone_ui(fr, 540, 1060, 460, 880, screen, k=eob(lt / 0.3))
        big_text(fr, 540, 520, "SA VOIX À LUI", 70, eob((lt - 0.4) / 0.3), col=RED)
    return dict(hero=None, front=front)


def s22(c):  # qui a enregistre nos voix ?
    lt = c["lt"]
    def front(fr, c):
        shadow_figure(fr, 540, c["gy"], 1.15, c["t"])
        d = ImageDraw.Draw(fr)
        for i, (x, st) in enumerate(((210, MOM), (870, C.ACTIVE[0]))):
            k = eob((lt - 0.3 - i * 0.2) / 0.3)
            if k > 0.05:
                d.ellipse([x - 120 * k, 700 - 120 * k, x + 120 * k, 700 + 120 * k], fill=(255, 255, 255), outline=INK, width=6)
                avatar(d, x, 700, 80 * k, st)
                waveform(d, x - 90 * k, 830, x + 90 * k, 880, c["t"] + i, 0.8, (110, 230, 255))
        big_text(fr, 540, 1240, "?", 180, eob((lt - 0.8) / 0.3), col=(110, 230, 255))
    return dict(hero=None, front=front)


def s23(c):  # vous auriez capte ?
    lt = c["lt"]
    def front(fr, c):
        d = ImageDraw.Draw(fr)
        y = 1560 + 20 * math.sin(c["t"] * 5)
        d.polygon([(540, y + 120), (440, y), (500, y), (500, y - 120), (580, y - 120), (580, y), (640, y)], fill=ACC, outline=INK)
        big_text(fr, 540, y - 220, "COMMENTE", 90, eob((lt - 0.3) / 0.3), col=(255, 255, 255))
    return dict(hero=P(rh=(60, -300), rh_shape="point", mouth="talk", brows="up", look=(0, 1)), front=front, **CLOSE)


C.ACTIONS.update({f"st{i}": f for i, f in enumerate([s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23], 1)})

if __name__ == "__main__":
    C.main()
