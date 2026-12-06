"""Genera el logo de Lumivex (original, sin relacion con ninguna marca de terceros) como PNG e ICO en assets/.
Diseno: una tecla redondeada con borde de luz degradado, una «V» de prisma y una chispa de luz."""
import os, math
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
N = 1024                                   # lienzo de trabajo (se reduce despues: bordes suaves)
STOPS = [(0.0, (25, 227, 255)), (0.5, (138, 92, 255)), (1.0, (255, 47, 180))]   # cian -> violeta -> magenta


def grad_color(t):
    t = max(0.0, min(1.0, t))
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            return tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return STOPS[-1][1]


def gradient(size, vertical=False):
    g = Image.new("RGB", (size, size)); d = ImageDraw.Draw(g)
    for i in range(size * 2):                       # bandas diagonales
        c = grad_color(i / (size * 2 - 1))
        d.line([(i, 0), (i - size, size)], fill=c, width=3)
    return g


def make(size=N):
    S = size
    grad = gradient(S)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # 1) placa: tecla redondeada oscura
    m = int(S * 0.05); r = int(S * 0.22)
    plate = Image.new("L", (S, S), 0); ImageDraw.Draw(plate).rounded_rectangle([m, m, S - m, S - m], r, fill=255)
    body = Image.new("RGBA", (S, S), (9, 12, 24, 255)); img.paste(body, (0, 0), plate)
    # brillo suave interior (da volumen de tecla)
    glow = Image.new("L", (S, S), 0); ImageDraw.Draw(glow).rounded_rectangle([m + 14, m + 14, S - m - 14, S - m - 14], r - 10, fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.05))
    img.paste(Image.new("RGBA", (S, S), (40, 60, 120, 255)), (0, 0), Image.composite(glow, Image.new("L", (S, S), 0), plate))
    # 2) borde degradado
    ring = Image.new("L", (S, S), 0); dr = ImageDraw.Draw(ring)
    dr.rounded_rectangle([m, m, S - m, S - m], r, fill=255)
    w = int(S * 0.035); dr.rounded_rectangle([m + w, m + w, S - m - w, S - m - w], r - w, fill=0)
    img.paste(grad.convert("RGBA"), (0, 0), ring)
    # 3) la «V» (prisma): dos trazos gruesos con bordes cortados
    vm = Image.new("L", (S, S), 0); dv = ImageDraw.Draw(vm)
    cx = S / 2; top = S * 0.27; bot = S * 0.74; hw = S * 0.27; th = S * 0.17
    dv.polygon([(cx - hw, top), (cx - hw + th, top), (cx, bot - th * 1.15), (cx + hw - th, top), (cx + hw, top), (cx + th * 0.05, bot)], fill=255)
    dv.polygon([(cx - th * 0.05, bot), (cx - hw, top), (cx - hw + th, top)], fill=255)
    vglow = vm.filter(ImageFilter.GaussianBlur(S * 0.03))
    img.paste(grad.convert("RGBA"), (0, 0), vglow.point(lambda p: int(p * 0.55)))     # aura
    img.paste(grad.convert("RGBA"), (0, 0), vm)
    # arista de luz blanca en el vertice
    ImageDraw.Draw(img).polygon([(cx - th * 0.45, bot - th * 0.35), (cx + th * 0.45, bot - th * 0.35), (cx, bot)], fill=(235, 250, 255, 255))
    # 4) chispa de 4 puntas arriba a la derecha
    sx, sy, sr = S * 0.76, S * 0.27, S * 0.085
    sp = Image.new("L", (S, S), 0); ds = ImageDraw.Draw(sp)
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2; rr = sr if i % 2 == 0 else sr * 0.28
        pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
    ds.polygon(pts, fill=255)
    img.paste(Image.new("RGBA", (S, S), (255, 255, 255, 255)), (0, 0), sp)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    big = make()
    for px in (256, 128, 64, 44, 32, 16):
        big.resize((px, px), Image.LANCZOS).save(os.path.join(OUT, "logo_%d.png" % px))
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "lumivex.ico"), sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    # variante apagada (gris, algo transparente) para el icono de la bandeja cuando las luces estan apagadas
    from PIL import ImageEnhance
    g = big.resize((256, 256), Image.LANCZOS); a = g.getchannel("A")
    g = ImageEnhance.Brightness(g.convert("L").convert("RGBA")).enhance(0.75); g.putalpha(a.point(lambda p: int(p * 0.7)))
    g.save(os.path.join(OUT, "lumivex_off.ico"), sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    print("logo generado en", OUT)


if __name__ == "__main__":
    main()
