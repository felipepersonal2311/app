import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
O, foto, saida, foto_frente = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
FPS, FIM = 30, 17.83
src = Image.open(foto).convert("RGB").crop((0, 0, 842, 645))
frente = Image.open(foto_frente).convert("RGB")
FONT = ImageFont.truetype(O + "/Montserrat-800.woff", 34)

def ease(x):  # easeOutCubic
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def inout(x):
    x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

# Retângulos (x0, y0, w, h); proporção 540:960 em cada lado
LADO = ((0, 0, 363, 645), (475, 0, 315, 560))
L_BARRIGA = ((80, 65, 169, 300), (560, 10, 141, 250))
L_GLUTEO = ((83, 140, 214, 380), (547, 85, 186, 330))
F_CORPO = ((44, 20, 293, 520), (480, 20, 293, 520))
F_BARRIGA = ((107, 70, 146, 260), (552, 60, 146, 260))
F_PERNAS = ((88, 150, 203, 360), (523, 150, 203, 360))
# Linha do tempo pela fala
CENAS = [
    (0.0, 7.3, "larga", None, None),             # "Ela perdeu 10 kg… treinamento."
    (7.3, 9.35, "dupla", F_CORPO, "frente"),     # "Mas o ponto não é o peso,"
    (9.35, 10.65, "dupla", L_BARRIGA, "lado"), # "é emagrecer sem ficar flácida"
    (10.65, 12.63, "dupla", L_GLUTEO, "lado"), # "e sem perder perna e glúteo."
    (12.63, 16.13, "dupla", F_CORPO, "frente"),  # "Um treino bem prescrito… constância,"
    (16.13, FIM, "dupla", LADO, "lado"),         # "é isso que muda um corpo."
]

def recorte(img, rect, z, out_w, out_h):
    x0, y0, w, h = rect
    cx, cy = x0 + w / 2, y0 + h / 2
    w2, h2 = w / z, h / z
    box = (cx - w2 / 2, cy - h2 / 2, cx + w2 / 2, cy + h2 / 2)
    return img.transform((out_w, out_h), Image.EXTENT, box, Image.BICUBIC)

def larga(z):
    s = 960 / 645; W = 842 * s
    w = 1080 / s; h = 645
    return recorte(src, ((842 - w) / 2, 0, w, h), z, 1080, 960)

def chip(d, x, y, txt, cor):
    tw = FONT.getlength(txt); d.rounded_rectangle((x, y, x + tw + 36, y + 56), radius=14, fill=cor)
    d.text((x + 18, y + 8), txt, font=FONT, fill=(255, 255, 255))

proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x960", "-r", str(FPS),
                         "-i", "-", "-c:v", "png", saida], stdin=subprocess.PIPE)
n = int(round(FIM * FPS))
for i in range(n):
    t = i / FPS
    a, b, tipo, rects, qual = next(c for c in CENAS if c[0] <= t < c[1] + 1e-9)
    img = frente if qual == "frente" else src
    p = (t - a) / (b - a)
    # zoom lento dentro da cena + "soco" rápido de 0,2 s na entrada (exceto no início do vídeo)
    z = 1 + 0.06 * inout(p)
    if a > 0:
        z *= 1 + 0.12 * (1 - ease((t - a) / 0.2))
    if tipo == "larga":
        fr = larga(z)
    else:
        fr = Image.new("RGB", (1080, 960))
        fr.paste(recorte(img, rects[0], z, 538, 960), (0, 0))
        fr.paste(recorte(img, rects[1], z, 538, 960), (542, 0))
        d = ImageDraw.Draw(fr)
        d.rectangle((538, 0, 541, 960), fill=(255, 255, 255))
        chip(d, 24, 24, "ANTES", (20, 20, 20))
        chip(d, 566, 24, "DEPOIS", (31, 168, 85))
    proc.stdin.write(fr.tobytes())
proc.stdin.close(); proc.wait()
print("ok", n, "quadros")
