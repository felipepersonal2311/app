# Reel 10 — búlgaro 3 anos (vídeo já vem em tela dividida até 58.8 s e depois tela cheia).
# Cortes das pausas e enrolações, legenda dinâmica (Anton), zoom por frase, textos grandes nos pontos-chave,
# COMENTA MÉTODO no CTA, efeitos baixos. Cor preservada (ida e volta bt709 exata). Sem música (Felipe põe no Instagram).
# Uso: python3 reel10.py <pasta> <video> <palavras.json> <saida.mp4> [--quadro t ...]
import json, math, re, subprocess, sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, PAL, SAIDA = sys.argv[1:5]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
FPS, W, H, SW, SH = 30, 1080, 1920, 720, 1280

# ---------------- cortes (tempo do original) ----------------
SEG = [(0.88, 2.40), (6.06, 9.95), (14.04, 20.00), (21.52, 25.47), (30.74, 35.75), (38.58, 43.25),
       (51.10, 54.72), (55.45, 60.45), (61.18, 63.50), (63.98, 68.45), (68.85, 75.05), (75.33, 83.70)]
OFF = np.cumsum([0] + [b - a for a, b in SEG]); D = float(OFF[-1])
def mapa(t):
    for k, (a, b) in enumerate(SEG):
        if a - 1e-6 <= t <= b + 1e-6: return OFF[k] + t - a
    return None
CHEIA = mapa(58.80)          # a partir daqui o vídeo original é só o Felipe em tela cheia

# ---------------- palavras (transcrição, com correções) ----------------
pal = json.load(open(PAL))
pal = [w for w in pal if not (w["i"] < 2.0 or 44.5 < w["i"] < 52.2)]          # trechos re-transcritos abaixo
pal += [{"p": "3", "i": 0.90, "f": 1.40}, {"p": "anos", "i": 1.40, "f": 1.68}, {"p": "de", "i": 1.68, "f": 1.86},
        {"p": "búlgaro.", "i": 1.86, "f": 2.30}, {"p": "Entendeu?", "i": 35.00, "f": 35.70},
        {"p": "Tá", "i": 51.19, "f": 51.35}, {"p": "melhorando.", "i": 51.35, "f": 51.99}]
CORR = {"logo": "lógico"}
pal.sort(key=lambda w: w["i"])
fala = []
for w in pal:
    a, b = mapa(w["i"]), mapa(min(w["f"], w["i"] + 1.2))
    if a is None: continue
    if b is None: b = a + 0.3
    p = CORR.get(w["p"], w["p"])
    if w["p"] == "resultado." and w["i"] > 34: b = min(b, mapa(34.98))
    fala.append({"p": p, "i": float(a), "f": float(max(b, a + 0.08))})

# ---------------- texto ----------------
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
    if risco:
        d = ImageDraw.Draw(out)
        d.line((20, out.height * 0.72, out.width - 20, out.height * 0.30), fill=VERMELHO, width=max(12, out.height // 12))
    k = min(1, maxw / out.width)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if k < 1 else out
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

DIV_Y = 1262          # divisão da tela dividida (onde fica a legenda)
BAIXO_Y = 1420        # tela cheia: abaixo do queixo
M = mapa
PALAVRAS = [  # (ini, fim, imagem, y) — tempo já no vídeo cortado
    (M(0.90), M(2.40), linhas([("3 ANOS DE BÚLGARO", AMARELO, 120)]), DIV_Y - 20),
    (M(53.88), M(54.72), linhas([("OLHA A DIFERENÇA", BRANCO, 112)]), DIV_Y - 20),
    (M(55.50), M(56.45), linhas([("3 ANOS", AMARELO, 140)]), DIV_Y - 20),
    (M(61.22), M(62.30), linhas([("FORAM", BRANCO, 110), ("3 ANOS", AMARELO, 150)]), BAIXO_Y),
    (M(69.35), M(71.88), linhas([("ÓTIMO EXERCÍCIO", BRANCO, 104), ("PARA GLÚTEOS", AMARELO, 120)]), BAIXO_Y),
    (M(72.40), M(75.05), linhas([("RESULTADO", BRANCO, 110), ("IMEDIATO", BRANCO, 120)], risco=True), BAIXO_Y),
]
CTA_T = M(80.28)
CTA = linhas([("COMENTA", BRANCO, 150), ("MÉTODO", AMARELO, 190)])
METODO_T = M(80.80)

# ---------------- legendas (padrão Reels anteriores) ----------------
F_LEG = fonte(80)
GAP = 36   # espaço entre palavras (a palavra falada cresce e não pode encostar na vizinha)
def escondida(m): return m >= CTA_T - 0.05 or any(a - 0.05 <= m < b for a, b, _, _ in PALAVRAS)
leg = [w for w in fala if not escondida((w["i"] + w["f"]) / 2)]
cortes = [float(x) for x in OFF[1:-1]] + [a for a, _, _, _ in PALAVRAS] + [CHEIA]
grupos, cur = [], []
for w in leg:
    if cur and (len(cur) >= 3 or w["i"] - cur[-1]["f"] > 0.3 or re.search(r"[,.?!]$", cur[-1]["p"])
                or any(cur[-1]["f"] - 0.05 <= c <= w["i"] + 0.05 for c in cortes)):
        grupos.append(cur); cur = []
    cur.append(w)
grupos.append(cur)
for g in grupos:
    for w in g: w["img"] = texto_img(re.sub(r"[,.]$", "", w["p"]).upper(), F_LEG, BRANCO, 4)
def cap_y(t): return DIV_Y if t < CHEIA else BAIXO_Y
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
        base = sum(w["img"].width - 24 for w in g) + GAP * (len(g) - 1); k = min(1, 800 / base)
        larg = [(w["img"].width - 24) * k for w in g]
        x = (W - sum(larg) - GAP * k * (len(g) - 1)) / 2 + lado * 50 * (1 - ent)
        cy = cap_y(t)
        for w, sc, lw in zip(g, esc, larg):
            if sc: cola(fr, w["img"], x + lw / 2, cy, sc * k, min(ent * 1.5, sai))
            x += lw + GAP * k
        return

# ---------------- zoom por frase ----------------
# tela dividida: âncora na divisão (fonte 360,850 -> saída 540,1275), zoom leve para não cortar o material de cima
# tela cheia: rosto (fonte 380,620) vai para (540,860); zoom mínimo 1.08 para cobrir a tela
TROCAS = sorted(set([g[0]["i"] for g in grupos if g[0]["i"] < CTA_T - 0.3] + [a for a, _, _, _ in PALAVRAS] + [0.0, CHEIA]))
NIV_DIV, NIV_CHEIA = [1.0, 1.04, 1.075], [1.08, 1.20, 1.32]
def zoom(t):
    if t >= CTA_T - 4.9:                                  # CTA: zoom gradual, mais forte em "comenta MÉTODO"
        t0 = CTA_T - 4.9
        if t < METODO_T: return 1.12 + 0.16 * ease((t - t0) / (METODO_T - t0)) if t < CTA_T else 1.28 + 0.06 * ease((t - CTA_T) / 0.5)
        return 1.34 + 0.16 * ease((t - METODO_T) / 0.25) + 0.02 * (t - METODO_T)
    k = max(i for i, c in enumerate(TROCAS) if c <= t + 1e-6); c = TROCAS[k]
    niv = NIV_DIV if c < CHEIA else NIV_CHEIA
    alvo = niv[k % 3] if not (k and TROCAS[k - 1] < CHEIA <= c) else niv[1]
    soco = 0.035 * (1 - ease((t - c) / 0.2)) if t - c < 0.2 else 0
    return alvo + soco + 0.012 * (t - c)
def matriz(t):
    z = zoom(t); k = 1.5 * z
    if t < CHEIA: P, A = (360, 850), (540, 1275)
    else: P, A = (380, 620), (540, 860)
    return np.float32([[k, 0, A[0] - P[0] * k], [0, k, A[1] - P[1] * k]])

def sobrepor(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ativo = False
    for a, b, im, y in PALAVRAS:
        if a <= t < b: entra(fr, im, t, a, b, W / 2, y); ativo = True
    if t >= CTA_T:
        p = (t - CTA_T) / 0.3; s = (0.6 + 0.4 * ease_back(p))
        if METODO_T <= t < METODO_T + 0.2: s *= 1 + 0.08 * math.sin(math.pi * (t - METODO_T) / 0.2)
        cola(fr, CTA, W / 2, BAIXO_Y, s, ease(p * 1.6)); ativo = True
    if not ativo: legenda(fr, t)
    return fr

def compoe(rgb, t):
    v = cv2.warpAffine(rgb, matriz(t), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    fr = np.asarray(sobrepor(t), np.float32); fa = fr[..., 3:] / 255
    return np.clip(v * (1 - fa) + fr[..., :3] * fa + 0.5, 0, 255).astype(np.uint8)

DEC = "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int"
def src_t(t):
    k = int(np.searchsorted(OFF, t, side="right") - 1); k = min(k, len(SEG) - 1)
    return SEG[k][0] + t - OFF[k]
if QUADROS is not None:
    for q in QUADROS:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{src_t(q):.3f}", "-i", SRC, "-frames:v", "1", "-vf", DEC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        Image.fromarray(compoe(np.frombuffer(r, np.uint8).reshape(SH, SW, 3), q)).save(f"{O}/q_{q:04.1f}.png")
    sys.exit()

# cortes: vídeo e áudio pelo concat (vídeo sem conversão de cor; áudio com microfade em cada corte)
fc, cat = "", ""
for k, (a, b) in enumerate(SEG):
    fc += f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b - a - 0.03:.3f}:d=0.03[a{k}];"
    cat += f"[v{k}][a{k}]"
fc += cat + f"concat=n={len(SEG)}:v=1:a=1[v][a]"
CUT = O + "/cortado.mkv"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-qp", "0",
                "-preset", "ultrafast", "-c:a", "pcm_s16le", CUT], check=True)

VID = O + "/video.mkv"
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", CUT, "-vf", "fps=30," + DEC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "3600k", "-bufsize", "7200k",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", VID], stdin=subprocess.PIPE)
i = 0
while True:
    b = dec.stdout.read(SW * SH * 3)
    if len(b) < SW * SH * 3: break
    enc.stdin.write(compoe(np.frombuffer(b, np.uint8).reshape(SH, SW, 3), i / FPS).tobytes()); i += 1
    if i % 300 == 0: print(i, flush=True)
enc.stdin.close(); enc.wait()

# áudio: voz limpa e normalizada + efeitos baixos
SFX = "/home/user/app/video/public/sfx"
ef = [("whoosh", a - 0.08, 0.10) for a, _, _, _ in PALAVRAS] + [("pop", a, 0.10) for a, _, _, _ in PALAVRAS] + \
     [("whoosh", CHEIA - 0.1, 0.10), ("whoosh", CTA_T - 0.08, 0.12), ("ding1", METODO_T, 0.14)]
ins = ["-i", CUT, "-i", VID]; mix = "[voz]"
fc = "[0:a]highpass=f=75,afftdn=nr=10:nf=-44:tn=1,loudnorm=I=-14.5:TP=-2:LRA=7[voz];"
for k, (nome, t, g) in enumerate(ef):
    ins += ["-i", f"{SFX}/{nome}.wav"]; ms = int(max(t, 0) * 1000)
    fc += f"[{2 + k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={ms}|{ms}[e{k}];"; mix += f"[e{k}]"
fc += mix + f"amix=inputs={1 + len(ef)}:normalize=0:duration=first,alimiter=limit=0.89[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "1:v", "-map", "[a]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", SAIDA], check=True)
print("ok", round(D, 2))
