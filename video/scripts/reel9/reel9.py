# Reel 9 — abdominal no banco: título fixo, checklist (1 por vez, no topo das repetições), frase final e CTA de seguir.
# Zooms (punch no início e a cada item), palavras grandes atrás do corpo (recorte RVM: alfa.mkv), batida + ruído da academia reduzido.
# Vídeo sem aceleração e sem mexer na cor (só escala/zoom em RGB com ida e volta bt709 exata).
# Uso: python3 reel9.py <pasta> <video> <saida.mp4> [--quadro t ...]
import subprocess, sys, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, SAIDA = sys.argv[1:4]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
FPS, W, H = 30, 1080, 1920
INI, FIM = 0.0, 23.6          # série até 20.8; depois o CTA (card do perfil) por cima do fim
SERIE_FIM = 20.8
CLIQUE = 22.25
D = FIM - INI
DESC = 100                     # desce o vídeo 100 px para o título não encostar na anilha no topo do movimento
ITENS_T = [1.4, 4.53, 7.33, 12.5]    # topos de repetição (o 4º quando as repetições começam a ficar lentas)
FRASE_T = 15.8

ANTON = O + "/Anton.ttf"
def f(n): return ImageFont.truetype(ANTON, n)
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def texto(txt, tam, cor, stroke=None):
    """padrão dos Reels: Anton, contorno preto e sombra leve. A caixa útil é a altura das maiúsculas;
    acentos e Ç ficam na margem m, assim as linhas ficam com espaçamento igual."""
    ft = f(tam); stroke = stroke or max(4, tam // 14)
    ct, cb = ft.getbbox("H")[1], ft.getbbox("H")[3]; m = int(0.42 * tam)
    w = int(ft.getlength(txt)) + 2 * stroke
    im = Image.new("RGBA", (w + 2 * m, cb - ct + 2 * stroke + 2 * m), (0, 0, 0, 0))
    org = (m + stroke, m + stroke - ct)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 3, org[1] + 5), txt, font=ft, fill=(0, 0, 0, 160), stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text(org, txt, font=ft, fill=cor, stroke_width=stroke, stroke_fill=PRETO)
    return im, m, cb - ct + 2 * stroke
def bloco(ls, maxw=800, centro=True, entre=0.24):
    linhas = [(texto(t, s, c), s) for t, c, s in ls]
    m0 = max(x[0][1] for x in linhas)
    Wd = max(x[0][0].width for x in linhas)
    ys, y = [], m0
    for k, ((im, m, ch), s) in enumerate(linhas):
        ys.append(y); y += ch + (int(entre * s) if k < len(linhas) - 1 else 0)
    Hd = y + m0
    out = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    for ((im, m, ch), s), yy in zip(linhas, ys):
        x = ((Wd - im.width) // 2) if centro else 0
        tmp = Image.new("RGBA", out.size, (0, 0, 0, 0)); tmp.paste(im, (x, yy - m)); out.alpha_composite(tmp)
    k = min(1, maxw / out.width)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if k < 1 else out

TITULO = bloco([("4 REQUISITOS PARA UM", BRANCO, 78), ("ABDÔMEN FORTE E DEFINIDO", AMARELO, 78)])
def item(n, l1, l2, cor=BRANCO):
    num = Image.new("RGBA", (72, 72), (0, 0, 0, 0)); d = ImageDraw.Draw(num)
    d.ellipse((4, 4, 68, 68), fill=AMARELO, outline=PRETO, width=4)
    d.text((36, 37), str(n), font=f(40), fill=PRETO, anchor="mm")
    txt = bloco([(l1, cor, 46), (l2, cor, 46)], centro=False, entre=0.14)
    im = Image.new("RGBA", (num.width + 10 + txt.width, max(num.height, txt.height)), (0, 0, 0, 0))
    im.alpha_composite(num, (0, (im.height - num.height) // 2)); im.alpha_composite(txt, (num.width + 10, (im.height - txt.height) // 2))
    return im
ROT = [("TENSÃO", "MECÂNICA"), ("TEMPO SOB", "TENSÃO"), ("INTERVALO", "ADEQUADO"), ("SÉRIES PERTO", "DA FALHA")]
ITENS = [item(k + 1, *r) for k, r in enumerate(ROT)]
ITENS_AM = [item(k + 1, *r, cor=AMARELO) for k, r in enumerate(ROT)]   # item da vez em amarelo
FRASE = bloco([("EXERCÍCIOS ABDOMINAIS PRECISAM DOS", BRANCO, 48), ("MESMOS REQUISITOS", AMARELO, 54),
               ("QUE OUTROS MÚSCULOS PARA EVOLUÍREM.", BRANCO, 48)], entre=0.2)

TIT_Y = 285 + TITULO.height / 2 - 14                 # topo do título em y≈285
COL_X = 600                                          # coluna da direita, todos alinhados pela esquerda
ITEM_Y0, ITEM_DY = 552, 122
FRASE_Y = 1550 - FRASE.height / 2 + 14               # base da frase em y≈1550

# ---------------- CTA: card do perfil + setinha clicando em Seguir (igual ao Reel anterior) ----------------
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
CARD1, CARD2 = cartao(perfil), cartao(seg)
CCY = 520 + (1360 - 520) / 2          # entre o título e a frase final
SETA = Image.new("RGBA", (108, 130), (0, 0, 0, 0))
_P = [(10 + x * 2.2, 10 + y * 2.2) for x, y in [(0, 0), (0, 34), (8, 26), (14, 40), (20, 37), (14, 24), (25, 24)]]
_s = Image.new("RGBA", SETA.size, (0, 0, 0, 0)); ImageDraw.Draw(_s).polygon([(x + 3, y + 5) for x, y in _P], fill=(0, 0, 0, 140))
SETA.alpha_composite(_s.filter(ImageFilter.GaussianBlur(4))); ImageDraw.Draw(SETA).polygon(_P, fill=BRANCO, outline=PRETO, width=4)
def final(fr, t):
    if t < SERIE_FIM: return
    p = (t - SERIE_FIM) / 0.4; im = CARD2 if t >= CLIQUE + 0.05 else CARD1
    s = 0.85 + 0.15 * ease_back(p)
    if CLIQUE <= t < CLIQUE + 0.25: s *= 1 - 0.025 * __import__("math").sin(3.14159 * (t - CLIQUE) / 0.25)
    cola(fr, im, W / 2, CCY + 160 * (1 - ease(p)), s, ease(p * 1.5))
    bx = W / 2 - CW / 2 + (BOT[0] + BOT[2]) / 2 * KP; by = CCY - CH / 2 + (BOT[1] + BOT[3]) / 2 * KP
    if CLIQUE <= t < CLIQUE + 0.45:
        q = (t - CLIQUE) / 0.45; r = 20 + 90 * ease(q); ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 255, 255, int(230 * (1 - q))), width=8); fr.alpha_composite(ov)
    t0, chega = SERIE_FIM + 0.45, CLIQUE - 0.25
    if t >= t0:
        if t < chega:
            u = min(max((t - t0) / (chega - t0), 0), 1); u = 3 * u * u - 2 * u ** 3; x, y = 980 + (bx - 980) * u, 1500 + (by - 1500) * u
        else:
            v = ease((t - CLIQUE - 0.3) / 0.5) if t > CLIQUE + 0.3 else 0; x, y = bx + 60 * v, by + 50 * v
        sc = 0.8 if CLIQUE - 0.08 <= t < CLIQUE + 0.15 else 1.0
        ar = SETA.resize((int(108 * sc), int(130 * sc)), Image.LANCZOS) if sc != 1 else SETA
        fr.alpha_composite(ar, (int(x - 10 * sc), int(y - 10 * sc)))

def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if a <= 0.01: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def quadro(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cola(fr, TITULO, W / 2, TIT_Y, 0.9 + 0.1 * ease_back(t / 0.35) if t < 0.35 else 1.0, 1.0)   # visível já no 1º quadro
    for k, ti in enumerate(ITENS_T):
        if t >= ti:
            atual = k == sum(1 for x in ITENS_T if t >= x) - 1 and t < FRASE_T
            im = ITENS_AM[k] if atual else ITENS[k]
            p = (t - ti) / 0.35
            s = 0.7 + 0.3 * ease_back(p); im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            sai = 1 - ease((t - SERIE_FIM) / 0.25) if t > SERIE_FIM else 1   # checklist sai quando o card entra
            cola(fr, im2, COL_X + im2.width / 2 + 120 * (1 - ease(p)), ITEM_Y0 + k * ITEM_DY, 1.0, min(ease(p * 1.6), sai))
    if t >= FRASE_T:
        p = (t - FRASE_T) / 0.4
        cola(fr, FRASE, W / 2, FRASE_Y + 80 * (1 - ease(p)), 0.92 + 0.08 * ease_back(p), ease(p * 1.5))
    final(fr, t)
    return fr

# ---------------- palavras grandes ATRÁS do corpo ----------------
def gigante(txt, tam, cor, maxw):
    return bloco([(txt, cor, tam)], maxw=maxw)
ATRAS = [  # (texto, início, fim, centro x, centro y)
    (gigante("ABDÔMEN", 300, BRANCO, 820), 0.0, 1.3, 540, 640),
    (gigante("TENSÃO", 230, AMARELO, 460), ITENS_T[0], ITENS_T[0] + 2.2, 355, 650),
    (gigante("TEMPO", 230, AMARELO, 460), ITENS_T[1], ITENS_T[1] + 2.2, 355, 650),
    (gigante("INTERVALO", 230, AMARELO, 460), ITENS_T[2], ITENS_T[2] + 2.2, 355, 650),
    (gigante("FALHA", 250, AMARELO, 460), ITENS_T[3], FRASE_T - 0.15, 355, 650),
]
def atras(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tem = False
    for im, t0, t1, cx, cy in ATRAS:
        if t0 <= t < t1:
            p = (t - t0) / 0.3; q = (t1 - t) / 0.25
            cola(fr, im, cx, cy, 1.25 - 0.25 * ease(p), min(ease(p * 1.4), ease(q))); tem = True
    return fr if tem else None

# ---------------- zoom ----------------
# ponto do topo da anilha (base 1080x1920, x 490, y 381) fica sempre em y 470: a anilha nunca encosta no título
P0, A0 = (490.0, 381.0), (490.0, 470.0)
def zoom(t):
    def seg(t, t0, t1, z0, z1, e=ease): return z0 + (z1 - z0) * e((t - t0) / (t1 - t0))
    if t < 0.35: return seg(t, 0, 0.35, 1.45, 1.18)                  # gancho: abre de perto
    if t < ITENS_T[0]: return seg(t, 0.35, ITENS_T[0], 1.18, 1.10, lambda x: x)
    base = [1.22, 1.08, 1.25, 1.12]
    for k in range(4):
        t0 = ITENS_T[k]; t1 = ITENS_T[k + 1] if k < 3 else FRASE_T
        if t0 <= t < t1:
            ant = zoom(t0 - 1e-3)
            if t < t0 + 0.15: return seg(t, t0, t0 + 0.15, ant, base[k] + 0.10)       # soco
            if t < t0 + 1.2: return seg(t, t0 + 0.15, t0 + 1.2, base[k] + 0.10, base[k])
            return seg(t, t0 + 1.2, t1, base[k], base[k] + 0.03, lambda x: x)      # deriva lenta
    if t < FRASE_T + 0.6: return seg(t, FRASE_T, FRASE_T + 0.6, zoom(FRASE_T - 1e-3), 1.0)
    return 1.0                                                        # pés logo acima da frase final: sem zoom
def matriz(z):
    k = 1.5 * z   # fonte 720x1280 -> 1080x1920
    return np.float32([[k, 0, A0[0] - P0[0] * z], [0, k, A0[1] - P0[1] * z]])

def leitor(path, pix, w, h, extra=""):
    vf = "fps=30" + extra
    return subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-t", str(D), "-vf", vf, "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
def compoe(rgb, alfa, t):
    M = matriz(zoom(t))
    v = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT_101)
    topo = int(math.ceil(max(0, M[1, 2]))) + 2       # faixa de cima sem vídeo (reflexo): desfoca
    if topo > 2: v[:topo] = cv2.GaussianBlur(v[:topo + 40], (0, 0), 18)[:topo]
    out = v.astype(np.float32)
    at = atras(t)
    if at is not None:
        a = cv2.warpAffine(alfa, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255
        tx = np.asarray(at, np.float32); ta = tx[..., 3:] / 255 * (1 - a[..., None])
        out = out * (1 - ta) + tx[..., :3] * ta
    fr = np.asarray(quadro(t), np.float32); fa = fr[..., 3:] / 255
    out = out * (1 - fa) + fr[..., :3] * fa
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)

DEC = ",scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int"
if QUADROS is not None:
    for q in QUADROS:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(q), "-i", SRC, "-frames:v", "1", "-vf", DEC[1:], "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        al = subprocess.run(["ffmpeg", "-v", "error", "-i", O + "/alfa.mkv", "-vf", f"select=eq(n\\,{int(round(q * 30))})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        img = compoe(np.frombuffer(r, np.uint8).reshape(1280, 720, 3), np.frombuffer(al, np.uint8).reshape(1280, 720), q)
        Image.fromarray(img).save(f"{O}/q_{q:04.1f}.png")
    sys.exit()

VID = O + "/video.mkv"
dec = leitor(SRC, "rgb24", 720, 1280, DEC); dal = leitor(O + "/alfa.mkv", "gray", 720, 1280)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "9000k", "-bufsize", "18000k",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", VID], stdin=subprocess.PIPE)
n = int(round(D * FPS)); alfa = np.zeros((1280, 720), np.uint8)
for i in range(n):
    b = dec.stdout.read(720 * 1280 * 3)
    if len(b) < 720 * 1280 * 3: break
    ba = dal.stdout.read(720 * 1280)
    if len(ba) == 720 * 1280: alfa = np.frombuffer(ba, np.uint8).reshape(1280, 720)
    enc.stdin.write(compoe(np.frombuffer(b, np.uint8).reshape(1280, 720, 3), alfa, i / FPS).tobytes())
    if i % 120 == 0: print(i, flush=True)
enc.stdin.close(); enc.wait()

# ---------------- áudio: ruído da academia bem reduzido e baixo, batida por cima, efeitos discretos ----------------
SFX = "/home/user/app/video/public/sfx"
MUSICA = False   # sem música de fundo (Felipe põe música em alta no Instagram)
SO_EFEITOS = True   # v6: áudio original mudo; só os efeitos
if MUSICA: subprocess.run(["python3", "-I", O + "/batida.py", O + "/batida.wav", str(D), str(SERIE_FIM)], check=True)
ef = [("whoosh", 0.0, 0.30)] + [("pop", x, 0.30) for x in ITENS_T] + [("whoosh", x - 0.05, 0.18) for x in ITENS_T] + \
     [("pop", FRASE_T, 0.30), ("pop", SERIE_FIM, 0.30), ("tick", CLIQUE, 0.55)]
ins = ["-i", SRC, "-i", VID, "-i", O + "/batida.wav" if MUSICA else "anullsrc=r=44100:cl=stereo:d=1"]
if not MUSICA: ins[4:4] = ["-f", "lavfi"]
fc = f"[0:a]atrim=0:{D},asetpts=PTS-STARTPTS,highpass=f=120,lowpass=f=9000,afftdn=nr=24:nf=-35:tn=1,afftdn=nr=10:nf=-45,volume=" + ("0" if SO_EFEITOS else "0.35") + "[g];" \
     ("[2:a]volume=0.55[m];" if MUSICA else "[2:a]volume=0[m];")
mix = "[g][m]"
for k, (nome, t, g) in enumerate(ef):
    ins += ["-i", f"{SFX}/{nome}.wav"]; ms = int(max(t, 0) * 1000)
    fc += f"[{3 + k}:a]volume={g},adelay={ms}|{ms}[e{k}];"; mix += f"[e{k}]"
fc += mix + f"amix=inputs={2 + len(ef)}:normalize=0:duration=longest,atrim=0:{D}," + ("loudnorm=I=-14:TP=-1.5:LRA=9," if MUSICA else "volume=6.3dB,alimiter=limit=0.84,") + f"" \
      f"afade=t=out:st={D - 0.5:.2f}:d=0.5[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "1:v", "-map", "[a]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", SAIDA], check=True)
print("ok", D)
