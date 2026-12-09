import json, math, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, saida = sys.argv[1], sys.argv[2]
FPS, D = 30, 25.076
CTA_TROCA, COMENTA = 17.83, 22.23
ANTON = O + "/Anton.woff"
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)

# ---------- palavras faladas (só grafia de transcrição corrigida) ----------
CORR = {"janeira": "janeiro", "perno": "perna", "10kg": "10 KG", "comento": "comenta"}
pal = json.load(open(O + "/palavras.json"))
for w in pal:
    base = re.sub(r"[^\wà-ú]", "", w["p"].lower())
    if base in CORR:
        w["p"] = CORR[base] + re.sub(r"[\wà-ú]", "", w["p"])
    if w["p"].lower().startswith("black"): w["p"] = "Black" + w["p"][5:]

# frases curtas, quebradas pelo sentido (nº de palavras de cada frase, na ordem falada)
TAMANHOS = [3, 4, 3, 3, 4, 2, 3, 4, 2, 3, 3, 3, 4, 2, 3, 2, 3, 3, 3, 3, 1, 2, 4]
antes = [w for w in pal if w["i"] < COMENTA - 0.01]
assert sum(TAMANHOS) == len(antes), (sum(TAMANHOS), len(antes))
grupos, k = [], 0
for n in TAMANHOS:
    grupos.append(antes[k:k + n]); k += n

def fonte(n): return ImageFont.truetype(ANTON, n)
F_LEG = fonte(88)

def palavra_img(txt, f, cor, stroke):
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 24, b - t + 24), (0, 0, 0, 0))
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).text((12 - l + 3, 12 - t + 5), txt, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((12 - l, 12 - t), txt, font=f, fill=cor, stroke_width=stroke, stroke_fill=PRETO)
    return im

for g in grupos:
    for w in g:
        txt = re.sub(r"[,.]$", "", w["p"]).upper()
        w["img"] = palavra_img(txt, F_LEG, BRANCO, 4)

def ease_back(x):  # overshoot
    x = min(max(x, 0), 1); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ease(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3

def desenha_legenda(fr, t):
    for gi, g in enumerate(grupos):
        ini = g[0]["i"]; fim = grupos[gi + 1][0]["i"] if gi + 1 < len(grupos) else COMENTA
        fim = min(fim, g[-1]["f"] + 0.6, COMENTA)
        if not (ini - 0.05 <= t < fim): continue
        cy = 960 if ini < CTA_TROCA else 1470
        lado = -1 if gi % 2 == 0 else 1
        ent = ease((t - ini + 0.05) / 0.18)
        sai = min(max((fim - t) / 0.08, 0), 1)
        dx = lado * 70 * (1 - ent)
        # escala atual de cada palavra (pop ao entrar, um pouco maior enquanto é falada)
        escalas = []
        for w in g:
            if t >= w["i"] - 0.04:
                sc = 1.35 - 0.35 * ease_back((t - w["i"] + 0.04) / 0.14)
                if w["i"] - 0.04 <= t < w["f"] + 0.05: sc *= 1.08
            else:
                sc = None
            escalas.append(sc)
        PAD, GAP = 12, 22  # a imagem de cada palavra tem 12 px de margem de cada lado
        larg = [(w["img"].width - 2 * PAD) * (sc if sc else 1.0) for w, sc in zip(g, escalas)]
        total = sum(larg) + GAP * (len(g) - 1)
        x = (1080 - total) / 2 + dx
        for w, sc, lw in zip(g, escalas, larg):
            if sc:
                im = w["img"]
                im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
                if sai < 1 or ent < 1:
                    a2 = min(sai, 0.25 + 0.75 * ent)
                    im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a2)))
                cx = x + lw / 2
                fr.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))
            x += lw + GAP

# ---------- textos grandes ----------
def bloco(linhas, rot):
    """linhas: lista de [(texto, cor, tamanho)]"""
    imgs = []
    for l in linhas:
        partes = [palavra_img(tx, fonte(sz), cor, 7) for tx, cor, sz in l]
        w = sum(p.width for p in partes) - 24 * (len(partes) - 1) + 14 * (len(partes) - 1)
        h = max(p.height for p in partes)
        li = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
        for p in partes:
            li.alpha_composite(p, (x, h - p.height)); x += p.width - 24 + 14
        imgs.append(li)
    W = max(i.width for i in imgs); H = sum(i.height for i in imgs) - 30 * (len(imgs) - 1)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = 0
    for i in imgs:
        out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height - 30
    return out.rotate(rot, resample=Image.BICUBIC, expand=True)

GRANDES = [
    (0.97, 7.2, 230, bloco([[("10 KG", AMARELO, 170), ("A MENOS", BRANCO, 130)]], 3), -1),
    (9.35, 12.6, 230, bloco([[("EMAGRECER SEM", BRANCO, 112)], [("PERDER ", BRANCO, 112), ("MÚSCULO", AMARELO, 112)]], 3), 1),
    (COMENTA, D + 1, 430, bloco([[("COMENTA", BRANCO, 130)], [("MÉTODO", AMARELO, 230)]], 3), 0),
]
def desenha_grandes(fr, t):
    for ini, fim, cy, im, lado in GRANDES:
        if not (ini <= t < fim): continue
        p = (t - ini) / 0.32
        s = 0.55 + 0.45 * ease_back(p) if lado == 0 else 0.85 + 0.15 * ease_back(p)
        s *= 1 + 0.012 * math.sin((t - ini) * 5)
        dx = lado * 260 * (1 - ease(p))
        sai = min(max((fim - t) / 0.15, 0), 1)
        im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        a = min(ease(p * 1.6), sai)
        if a < 1: im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(im2, (int(540 - im2.width / 2 + dx), int(cy - im2.height / 2)))

proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS),
                         "-i", "-", "-c:v", "qtrle", saida], stdin=subprocess.PIPE)
n = int(round(D * FPS))
for i in range(n):
    t = i / FPS
    fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    desenha_legenda(fr, t)
    desenha_grandes(fr, t)
    proc.stdin.write(fr.tobytes())
proc.stdin.close(); proc.wait()
print("ok", n, "quadros,", len(grupos), "frases")
for g in grupos: print(round(g[0]["i"], 2), " ".join(w["p"] for w in g))
