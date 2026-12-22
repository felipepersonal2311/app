# Reel 8 (ptose abdominal) — gancho em tela dividida (polia em cima, banco embaixo, Felipe recortado no meio),
# zoom por frase com rastreio da cabeça, texto atrás da cabeça, palavras-chave, legendas dinâmicas,
# exercícios na tela dividida quando ele cita, final com print do perfil e setinha clicando em Seguir.
# Composição quadro a quadro em Python (RGB bt709 ida e volta, sem mexer na cor).
# Uso: python3 reel8.py <pasta> <saida.mp4> <pasta_sfx> [--quadro t ...]
import json, math, re, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

O, SAIDA, SFX = sys.argv[1:4]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
FPS, W, H = 30, 1080, 1920
VEL = 1.15  # vídeo inteiro acelerado na exportação (atempo mantém o tom da voz)
SW, SH = 720, 1280
FALA, ALFA = O + "/fala.mp4", O + "/alfa.mkv"
POLIA, BANCO = O + "/IMG_4732.mp4", O + "/IMG_4709.mp4"
D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", FALA], capture_output=True, text=True).stdout)
N = int(D * FPS)

# ---------------- palavras ----------------
pal = json.load(open(O + "/pal.json"))
FIX = {"pitose": "ptose", "abdominales": "abdominais", "Filipe": "Felipe", "uns": "os"}
out = []
for w in pal:
    b = w["p"].strip(",.?")
    if b == "dessa": continue
    if b in FIX: w["p"] = w["p"].replace(b, FIX[b])
    out.append(w)
pal = out

# ---------------- seções ----------------
GANCHO = 4.62          # fim do gancho (antes de "mas ele não acaba")
AD = (18.33, 36.17)    # trecho com a imagem antes/depois (já editado pelo Felipe): sem zoom
EX = (45.38, 53.60)    # exercícios em tela dividida
EX_TROCA = 48.95       # polia -> banco ("e um deitado no banco")
FIM = 68.6             # print do perfil + Seguir
CLIQUE = 70.62
A, M, C = 1.15, 1.30, 1.45
ZOOM = [(GANCHO, C), (6.88, A), (7.98, M), (11.50, C), (13.54, A), (16.58, M), (AD[0], None), (AD[1], A), (38.18, M),
        (41.04, C), (43.02, A), (EX[0], None), (EX[1], M), (59.02, A), (61.48, M), (63.10, C), (65.26, A), (66.94, M), (FIM, 1.05)]
def zoom_em(t):
    z = None; t0 = 0
    for a, zz in ZOOM:
        if t >= a: z, t0 = zz, a
    return z, t0

# ---------------- rastreio da cabeça (pelo alfa) ----------------
alfa_cap = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ALFA, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
def ler(p, n): b = p.stdout.read(n); return b if len(b) == n else None
try:
    trk = np.load(O + "/trk.npy")
except FileNotFoundError:
    tops, cxs = [], []
    while True:
        b = ler(alfa_cap, SW * SH)
        if b is None: break
        a = np.frombuffer(b, np.uint8).reshape(SH, SW)[:, :] > 128
        rows = np.where(a[:700].any(1))[0]
        top = rows[0] if len(rows) else 300
        xs = np.where(a[min(top + 90, SH - 1)])[0]
        tops.append(top); cxs.append(xs.mean() if len(xs) else 360)
    k = np.ones(21) / 21
    def suave(v): v = np.array(v, float); return np.convolve(np.pad(v, 10, mode="edge"), k, "valid")
    trk = np.stack([suave(tops), suave(cxs)], 1); np.save(O + "/trk.npy", trk)
    alfa_cap = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ALFA, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
def cabeca(i): i = min(i, len(trk) - 1); return trk[i][0], trk[i][1]   # topo da cabeça (y) e centro x, px da fonte

# ---------------- leitores de vídeo ----------------
def leitor(path, ss=0.0):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path, "-vf", "fps=30,scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
class Clip:
    def __init__(self, path, ss): self.path, self.ss, self.p = path, ss, None
    def quadro(self):
        if self.p is None: self.p = leitor(self.path, self.ss); self.last = None
        b = ler(self.p, SW * SH * 3)
        if b is not None: self.last = np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
        return self.last

# ---------------- desenho ----------------
ANTON = O + "/Anton.ttf"
BRANCO, AMARELO, PRETO, VERMELHO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255), (232, 52, 58, 255)
def fonte(n): return ImageFont.truetype(ANTON, n)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def texto_img(txt, f, cor, stroke, sombra=150):
    asc, desc = f.getmetrics(); w = int(f.getlength(txt)) + 2 * stroke
    im = Image.new("RGBA", (w + 24, asc + desc + 2 * stroke + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((12 + stroke + 3, 12 + stroke + asc + 5), txt, font=f, fill=(0, 0, 0, sombra), anchor="ls", stroke_width=stroke, stroke_fill=(0, 0, 0, sombra))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((12 + stroke, 12 + stroke + asc), txt, font=f, fill=cor, anchor="ls", stroke_width=stroke, stroke_fill=PRETO)
    return im
def linhas(ls, maxw=800, risco=False):  # [(texto, cor, tamanho)]
    imgs = [texto_img(t, fonte(s), c, max(4, s // 16)) for t, c, s in ls]
    Wd = max(i.width for i in imgs); Hd = sum(i.height for i in imgs) - int(0.28 * sum(s for _, _, s in ls) / len(ls)) * (len(imgs) - 1)
    out = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); y = 0
    for i, (_, _, s) in zip(imgs, ls): out.alpha_composite(i, ((Wd - i.width) // 2, y)); y += i.height - int(0.28 * s)
    if risco:  # risco vermelho por cima (o que NÃO funciona)
        d = ImageDraw.Draw(out); y0 = out.height * 0.52
        d.line((20, y0 + 14, out.width - 20, y0 - 14), fill=VERMELHO, width=max(12, out.height // 10))
    k = min(1, maxw / out.width)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if k < 1 else out
def pilula(txt, cor, tam=50):
    f = fonte(tam); l, t, r, b = f.getbbox(txt); w, h = r - l + 56, b - t + 30
    im = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((12, 16, w + 12, h + 16), h // 2, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((12, 12, w + 12, h + 12), h // 2, fill=cor); d.text((40 - l, 27 - t), txt, font=f, fill=BRANCO)
    return im
def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if a <= 0.01: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def entra(fr, im, t, ini, fim, cx, cy, sai=0.12):
    if not (ini <= t < fim): return
    p = (t - ini) / 0.3
    s = (0.6 + 0.4 * ease_back(p)) * (1 + 0.012 * math.sin((t - ini) * 5))
    cola(fr, im, cx, cy, s, min(ease(p * 1.6), (fim - t) / sai))

# textos
TOP_Y = 385
HOOK1 = linhas([("ABDOMINAL ACABA", BRANCO, 120), ("COM A BARRIGA?", AMARELO, 132)])
HOOK2 = linhas([("MIL ABDOMINAIS", AMARELO, 132), ("POR DIA", BRANCO, 120)])
PALAVRAS = [  # (ini, fim, imagem, y)
    (9.80, 11.45, linhas([("FORTALECER", AMARELO, 120), ("A MUSCULATURA", BRANCO, 96)]), TOP_Y),
    (12.30, 13.50, linhas([("QUASE NINGUÉM", BRANCO, 100), ("FALA", AMARELO, 130)]), TOP_Y),
    (14.75, 16.50, linhas([("PROTUSO", BRANCO, 100), ("POR FLACIDEZ", AMARELO, 120)]), TOP_Y),
    (38.45, 41.00, linhas([("REDUZ A", BRANCO, 100), ("PROJEÇÃO", AMARELO, 130)]), TOP_Y),
    (41.60, 42.98, linhas([("GORDURA", BRANCO, 110), ("LOCALIZADA", BRANCO, 110)], risco=True), TOP_Y),
    (43.40, 45.30, linhas([("A PAREDE SEGURA", AMARELO, 104), ("OS ÓRGÃOS", BRANCO, 96)]), TOP_Y),
    (65.20, 66.90, linhas([("MIL ABDOMINAIS", BRANCO, 104), ("TODO DIA", BRANCO, 104)], risco=True), TOP_Y),
    (66.90, 68.55, linhas([("SEM CARGA,", BRANCO, 100), ("SEM PROGRESSÃO", AMARELO, 110)]), TOP_Y),
]
LISTA = [(60.10, "TREINO BEM MONTADO"), (61.45, "+ ALIMENTAÇÃO"), (62.15, "+ ABDÔMEN FORTE")]
LISTA_FIM = 63.05
LISTA_IMG = [texto_img(t, fonte(86), AMARELO if k == 0 else BRANCO, 5) for k, (_, t) in enumerate(LISTA)]
ATRAS = [  # texto atrás da cabeça: (ini, fim, [(texto, cor, tamanho)])
    (4.62, 6.86, [("NÃO ACABA", BRANCO, 250)], -0.18),
    (16.55, 18.30, [("PTOSE", AMARELO, 330)], -0.05),
    (53.62, 58.90, [("CARGA E", BRANCO, 200), ("PROGRESSÃO", AMARELO, 220)], -0.30),
]
ATRAS = [(a, b, (linhas(ls, maxw=800), off)) for a, b, ls, off in ATRAS]
SELO_POLIA, SELO_BANCO = pilula("NA POLIA", VERMELHO, 52), pilula("DEITADO NO BANCO", VERMELHO, 52)

# ---------------- legendas ----------------
F_LEG = fonte(80)
def escondida(m):
    return (m < GANCHO or any(a - 0.05 <= m < b for a, b, _, _ in PALAVRAS) or any(a <= m < b for a, b, _ in ATRAS)
            or LISTA[0][0] - 0.3 <= m < LISTA_FIM)
leg = [w for w in pal if not escondida((w["i"] + w["f"]) / 2)]
cortes = [a for a, _ in ZOOM] + [a for a, _, _, _ in PALAVRAS] + [a for a, _, _ in ATRAS] + [EX_TROCA]
grupos, cur = [], []
for w in leg:
    if cur and (len(cur) >= 3 or w["i"] - cur[-1]["f"] > 0.3 or re.search(r"[,.?!]$", cur[-1]["p"])
                or any(cur[-1]["f"] - 0.05 <= c <= w["i"] + 0.05 for c in cortes)):
        grupos.append(cur); cur = []
    cur.append(w)
grupos.append(cur)
for g in grupos:
    for w in g: w["img"] = texto_img(re.sub(r"[,.]$", "", w["p"]).upper(), F_LEG, BRANCO, 4)
def cap_y(t):
    if AD[0] <= t < AD[1]: return 935
    if EX[0] <= t < EX[1]: return 985
    if t >= FIM: return 380
    return 1125
def legenda(fr, t):
    proxs = sorted(set(cortes))
    for gi, g in enumerate(grupos):
        ini = g[0]["i"]; prox = grupos[gi + 1][0]["i"] if gi + 1 < len(grupos) else D
        fim = min(prox, g[-1]["f"] + 0.5, min([c for c in proxs if c > ini + 0.05] + [D]))
        if not (ini - 0.05 <= t < fim): continue
        lado = -1 if gi % 2 == 0 else 1
        ent = ease((t - ini + 0.05) / 0.18); sai = min(max((fim - t) / 0.08, 0), 1)
        esc = []
        for w in g:
            if t >= w["i"] - 0.04:
                sc = 1.25 - 0.25 * ease_back((t - w["i"] + 0.04) / 0.14)
                if w["i"] - 0.04 <= t < w["f"] + 0.05: sc *= 1.08
            else: sc = None
            esc.append(sc)
        base = sum(w["img"].width - 24 for w in g) + 22 * (len(g) - 1); k = min(1, 800 / base)
        larg = [(w["img"].width - 24) * k for w in g]
        x = (W - sum(larg) - 22 * k * (len(g) - 1)) / 2 + lado * 50 * (1 - ent)
        cy = cap_y(t)
        for w, sc, lw in zip(g, esc, larg):
            if sc: cola(fr, w["img"], x + lw / 2, cy, sc * k, min(ent * 1.5, sai))
            x += lw + 22 * k
        return

# ---------------- vídeo de fundo ----------------
def janela(img, cx, cy, z, alvo_y=0.40, alvo_x=0.5, ow=W, oh=H):
    """recorta a fonte com zoom z (1 = quadro inteiro na largura) pondo (cx,cy) em (alvo_x, alvo_y) da saída"""
    ww, hh = SW / z * (ow / W), SH / z * (oh / H)
    x0 = min(max(cx - alvo_x * ww, 0), SW - ww); y0 = min(max(cy - alvo_y * hh, 0), SH - hh)
    return x0, y0, ww, hh
def recorta(img, x0, y0, ww, hh, ow, oh):
    M = np.float32([[ow / ww, 0, -x0 * ow / ww], [0, oh / hh, -y0 * oh / hh]])
    return cv2.warpAffine(img, M, (ow, oh), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)

polia_g, banco_g = Clip(POLIA, 1.0), Clip(BANCO, 2.0)
polia_e, banco_e = Clip(POLIA, 8.0), Clip(BANCO, 9.5)
def painel(img, x0, y0, ww, hh, ow, oh, z=1.0):
    cx, cy = x0 + ww / 2, y0 + hh / 2; ww, hh = ww / z, hh / z
    return recorta(img, cx - ww / 2, cy - hh / 2, ww, hh, ow, oh)

SOCO = 0.2
NOTE = np.zeros((SH, SW), np.uint8)   # notebook no colo (fixo na cena) entra no recorte
_n = Image.new("L", (SW, SH), 0); ImageDraw.Draw(_n).rounded_rectangle((40, 890, 600, 1205), 18, fill=255); NOTE = np.array(_n)
def quadro(i, fala, alfa):
    t = i / FPS
    htop, hx = cabeca(i)
    hcy = htop + 130                                 # centro do rosto (px da fonte)
    pessoa = None
    if t < GANCHO:
        # ---------- gancho: polia em cima, banco embaixo, Felipe recortado e pequeno no meio ----------
        zt = 1.0 + 0.06 * t / GANCHO
        bg = np.empty((H, W, 3), np.uint8)
        bg[:960] = painel(polia_g.quadro(), 0, 40, 640, 569, W, 960, zt)
        bg[960:] = painel(banco_g.quadro(), 0, 360, 720, 640, W, 960, zt)
        fr = Image.fromarray(bg).convert("RGBA")
        d = Image.new("RGBA", (W, 60), (0, 0, 0, 0)); g = np.zeros((60, W, 4), np.uint8); g[..., 3] = (np.hanning(60) * 110)[:, None]
        fr.alpha_composite(Image.fromarray(g), (0, 930))
        # recorte do Felipe com o notebook (adesivo com contorno branco)
        y0 = int(max(htop - 50, 0)); y1 = 1205; ch, cw = y1 - y0, SW
        rgb = fala[y0:y1]; al = np.maximum(alfa[y0:y1], NOTE[y0:y1])
        borda = cv2.dilate(al, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
        borda[-8:] = al[-8:]
        st = np.zeros((ch, cw, 4), np.uint8); st[..., :3] = 255; st[..., 3] = borda
        sombra = Image.fromarray(np.dstack([np.zeros((ch, cw, 3), np.uint8), (borda * 0.55).astype(np.uint8)])).filter(ImageFilter.GaussianBlur(14))
        adesivo = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
        adesivo.alpha_composite(sombra, (26, 32)); adesivo.alpha_composite(Image.fromarray(st), (20, 20))
        adesivo.alpha_composite(Image.fromarray(np.dstack([rgb, al])), (20, 20))
        s = 0.5 * (0.85 + 0.15 * ease_back(t / 0.35))
        cola(fr, adesivo, W / 2, 965, s)
        # textos do gancho
        if t < 2.45: entra(fr, HOOK1, t, 0.0, 2.45, W / 2, TOP_Y)
        else: entra(fr, HOOK2, t, 2.45, GANCHO + 0.01, W / 2, TOP_Y)
        return fr
    if AD[0] <= t < AD[1]:
        base = recorta(fala, 0, 0, SW, SH, W, H)
    elif EX[0] <= t < EX[1]:
        # ---------- exercícios em cima, Felipe embaixo, degradê longo ----------
        ex = (polia_e if t < EX_TROCA else banco_e).quadro()
        top = painel(ex, 0, 320, 600, 589, W, 1060, 1.0 + 0.05 * ((t - EX[0]) % 3.5) / 3.5) if t < EX_TROCA else \
              painel(ex, 0, 340, 720, 706, W, 1060, 1.0 + 0.05 * ((t - EX_TROCA) % 4.6) / 4.6)
        x0, y0, ww, hh = janela(fala, hx, hcy, 1.15, alvo_y=0.42, ow=W, oh=960)
        bot = recorta(fala, x0, y0, ww, hh, W, 960)
        base = np.empty((H, W, 3), np.uint8); base[:960] = top[:960]; base[960:] = bot
        # degradê: mistura a borda inferior do painel de cima com o topo do de baixo
        alto = top[880:1060].astype(np.float32); baixo = np.concatenate([recorta(fala, x0, y0 - hh * 80 / 960, ww, hh * 80 / 960, W, 80), bot[:100]]).astype(np.float32)
        gg = np.linspace(0, 1, 180)[:, None, None]; gg = 3 * gg ** 2 - 2 * gg ** 3
        base[880:1060] = (alto * (1 - gg) + baixo * gg).astype(np.uint8)
        fr = Image.fromarray(base).convert("RGBA")
        selo = SELO_POLIA if t < EX_TROCA else SELO_BANCO; ini = EX[0] if t < EX_TROCA else EX_TROCA
        entra(fr, selo, t, ini + 0.1, (EX_TROCA if t < EX_TROCA else EX[1]), W / 2, 345)
        return fr
    else:
        z, t0 = zoom_em(t)
        if t >= FIM: z = 1.0 + 0.05 * ease((t - FIM) / 1.5)
        elif t - t0 < SOCO: z *= 1 + 0.06 * (1 - ease((t - t0) / SOCO))      # "soco" na troca
        else: z *= 1 + 0.03 * min((t - t0 - SOCO) / 3, 1)                    # aproximação lenta dentro da frase
        x0, y0, ww, hh = janela(fala, hx, hcy, z, alvo_y=0.40 if t < FIM else 0.37)
        base = recorta(fala, x0, y0, ww, hh, W, H)
        for a, b, (im, off) in ATRAS:
            if a <= t < b:
                pessoa = recorta(alfa, x0, y0, ww, hh, W, H)
                ytopo = (htop - y0) * H / hh
                fr = Image.fromarray(base).convert("RGBA")
                camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                p = (t - a) / 0.35
                cola(camada, im, W / 2, ytopo + im.height * off, 0.8 + 0.2 * ease_back(p), min(ease(p * 1.6), (b - t) / 0.12))
                cam = np.array(camada).astype(np.float32)
                m = (pessoa.astype(np.float32) / 255)[..., None]
                cam[..., 3:] *= (1 - m)                    # a pessoa fica na frente do texto
                fr.alpha_composite(Image.fromarray(cam.astype(np.uint8)))
                return fr
    return Image.fromarray(base).convert("RGBA")

# ---------------- final: print do perfil + setinha ----------------
perfil = Image.open(O + "/perfil.jpg").convert("RGBA")
BOT = (48, 744, 582, 838)
seg = perfil.copy(); dd = ImageDraw.Draw(seg); dd.rounded_rectangle(BOT, 18, fill=(43, 48, 54, 255))
dd.text(((BOT[0] + BOT[2]) / 2, (BOT[1] + BOT[3]) / 2), "Seguindo", font=ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 38), fill=BRANCO, anchor="mm")
CW = 760; KP = CW / perfil.width; CH = int(perfil.height * KP)
def cartao(im):
    im = im.resize((CW, CH), Image.LANCZOS); m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, CW - 1, CH - 1), 30, fill=255); im.putalpha(m)
    o = Image.new("RGBA", (CW + 60, CH + 60), (0, 0, 0, 0)); sh = Image.new("RGBA", o.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 40, CW + 30, CH + 40), 30, fill=(0, 0, 0, 150))
    o.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); o.alpha_composite(im, (30, 30)); return o
CARD1, CARD2 = cartao(perfil), cartao(seg); CCY = 1550 - CH / 2
SETA = Image.new("RGBA", (108, 130), (0, 0, 0, 0))
P = [(10 + x * 2.2, 10 + y * 2.2) for x, y in [(0, 0), (0, 34), (8, 26), (14, 40), (20, 37), (14, 24), (25, 24)]]
_s = Image.new("RGBA", SETA.size, (0, 0, 0, 0)); ImageDraw.Draw(_s).polygon([(x + 3, y + 5) for x, y in P], fill=(0, 0, 0, 140))
SETA.alpha_composite(_s.filter(ImageFilter.GaussianBlur(4))); ImageDraw.Draw(SETA).polygon(P, fill=BRANCO, outline=PRETO, width=4)
def final(fr, t):
    if t < FIM: return
    p = (t - FIM) / 0.4; im = CARD2 if t >= CLIQUE + 0.05 else CARD1
    s = 0.85 + 0.15 * ease_back(p)
    if CLIQUE <= t < CLIQUE + 0.25: s *= 1 - 0.025 * math.sin(math.pi * (t - CLIQUE) / 0.25)
    cola(fr, im, W / 2, CCY + 160 * (1 - ease(p)), s, ease(p * 1.5))
    bx = W / 2 - CW / 2 + (BOT[0] + BOT[2]) / 2 * KP; by = CCY - CH / 2 + (BOT[1] + BOT[3]) / 2 * KP
    if CLIQUE <= t < CLIQUE + 0.45:
        q = (t - CLIQUE) / 0.45; r = 20 + 90 * ease(q); ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 255, 255, int(230 * (1 - q))), width=8); fr.alpha_composite(ov)
    t0, chega = FIM + 0.6, CLIQUE - 0.25
    if t >= t0:
        if t < chega:
            u = min(max((t - t0) / (chega - t0), 0), 1); u = 3 * u * u - 2 * u ** 3; x, y = 980 + (bx - 980) * u, 1700 + (by - 1700) * u
        else:
            v = ease((t - CLIQUE - 0.3) / 0.5) if t > CLIQUE + 0.3 else 0; x, y = bx + 60 * v, by + 50 * v
        sc = 0.8 if CLIQUE - 0.08 <= t < CLIQUE + 0.15 else 1.0
        ar = SETA.resize((int(108 * sc), int(130 * sc)), Image.LANCZOS) if sc != 1 else SETA
        fr.alpha_composite(ar, (int(x - 10 * sc), int(y - 10 * sc)))

def sobrepor(fr, t):
    for a, b, im, y in PALAVRAS: entra(fr, im, t, a, b, W / 2, y)
    if LISTA[0][0] <= t < LISTA_FIM:  # lista que vai crescendo
        n = sum(1 for a, _ in LISTA if t >= a); y = 320
        for k in range(n):
            im = LISTA_IMG[k]; p = (t - LISTA[k][0]) / 0.25
            cola(fr, im, W / 2 + 120 * (1 - ease(p)) * (1 if k % 2 else -1), y + k * 100, 1.0, min(ease(p * 1.5), (LISTA_FIM - t) / 0.12))
    legenda(fr, t)
    final(fr, t)

# ---------------- render ----------------
fala_r = leitor(FALA); alfa_r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ALFA, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
def proximo():
    b = ler(fala_r, SW * SH * 3); a = ler(alfa_r, SW * SH)
    return (np.frombuffer(b, np.uint8).reshape(SH, SW, 3) if b else None), (np.frombuffer(a, np.uint8).reshape(SH, SW) if a else None)
if QUADROS is not None:
    alvo = sorted(int(round(q * FPS)) for q in QUADROS); i = 0; last = (None, None)
    while alvo:
        f, a = proximo()
        if f is not None: last = (f, a if a is not None else last[1])
        if i < GANCHO * FPS or EX[0] * FPS <= i < EX[1] * FPS:
            pass
        if i == alvo[0]:
            fr = quadro(i, *last); sobrepor(fr, i / FPS); fr.convert("RGB").save(f"{O}/q_{i / FPS:05.1f}.png"); alvo.pop(0)
        # clipes de exercício avançam só quando usados (como no render)
        i += 1
    sys.exit()

VID = O + "/video_mudo.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-color_range", "tv", VID], stdin=subprocess.PIPE)
last = (None, None)
for i in range(N):
    f, a = proximo()
    if f is not None: last = (f, a if a is not None else last[1])
    fr = quadro(i, *last); sobrepor(fr, i / FPS)
    enc.stdin.write(np.asarray(fr.convert("RGB")).tobytes())
    if i % 300 == 0: print(i, flush=True)
enc.stdin.close(); enc.wait()

# ---------------- áudio: voz original + trilha baixa + sons ----------------
sfx = [("whoosh.wav", GANCHO - 0.1, 0.14), ("whoosh.wav", AD[0] - 0.1, 0.10), ("whoosh.wav", AD[1] - 0.1, 0.10),
       ("whoosh.wav", EX[0] - 0.1, 0.12), ("whoosh.wav", EX_TROCA - 0.1, 0.10), ("whoosh.wav", EX[1] - 0.1, 0.10)]
sfx += [("pop.wav", a, 0.10) for a, _, _, _ in PALAVRAS] + [("pop.wav", a, 0.09) for a, _ in LISTA]
sfx += [("thump.wav", a, 0.14) for a, _, _ in ATRAS] + [("pop.wav", FIM + 0.05, 0.12), ("tick.wav", CLIQUE, 0.35)]
ins = ["-i", VID, "-i", FALA, "-stream_loop", "-1", "-i", O + "/musica.wav"]
for f, _, _ in sfx: ins += ["-i", f"{SFX}/{f}"]
fc = ["[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=VOLDB,asplit[voz][sc]",
      f"[2:a]atrim=0:{D:.3f},afade=t=in:d=0.6,afade=t=out:st={D - 1.5:.3f}:d=1.5,aformat=sample_rates=48000:channel_layouts=stereo,lowpass=7000,volume=0.10[mus]",
      "[mus][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md]"]
lab = []
for k, (f, t, g) in enumerate(sfx):
    ms = int(max(t, 0) * 1000)
    fc.append(f"[{3 + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g},adelay={ms}|{ms}[s{k}]"); lab.append(f"[s{k}]")
fc.append(f"[voz][md]{''.join(lab)}amix=inputs={2 + len(sfx)}:normalize=0:duration=first,atempo={VEL},alimiter=limit=0.89[a]")
fc.append(f"[0:v]setpts=PTS/{VEL},fps=30[v]")
# ganho da voz para -14 LUFS (só volume, sem processar)
m = subprocess.run(["ffmpeg", "-i", FALA, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1]); g = min(-14.5 - I, 10)
fc[0] = fc[0].replace("VOLDB", f"{g:.2f}dB")
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{D / VEL:.3f}",
                "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "2900k", "-bufsize", "5800k", "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", SAIDA], check=True)
print("ok", D, "voz", I, "->", g)
