# Reel 9 — abdominal no banco: título fixo, checklist (1 por vez, no topo das repetições) e frase final.
# Vídeo sem aceleração e sem mexer na cor (só escala + leve deslocamento para baixo). Áudio com redução de ruído.
# Uso: python3 reel9.py <pasta> <video> <saida.mp4> [--quadro t ...]
import subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, SAIDA = sys.argv[1:4]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
FPS, W, H = 30, 1080, 1920
INI, FIM = 0.0, 23.6          # série até 20.8; depois o CTA (card do perfil) por cima do fim
SERIE_FIM = 20.8
CLIQUE = 22.25
D = FIM - INI
DESC = 100                     # desce o vídeo 100 px para o título não encostar na anilha no topo do movimento
ITENS_T = [1.4, 4.53, 7.33, 10.23]   # topos de repetição
FRASE_T = 13.93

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

def base_filtro():
    # vídeo: escala para 1080 de largura, desce 80 px; a faixa de cima é o próprio topo do vídeo espelhado e desfocado
    return (f"[0:v]trim={INI}:{FIM},setpts=PTS-STARTPTS,fps=30,scale=1080:1920:flags=lanczos,setsar=1,split[a][b];"
            f"[b]crop=1080:{DESC}:0:0,vflip,boxblur=12:2[topo];"
            f"[a]crop=1080:{H - DESC}:0:0[meio];[topo][meio]vstack[v0]")

if QUADROS is not None:
    for q in QUADROS:
        bg = O + "/_bg.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(q), "-i", SRC, "-filter_complex",
                        base_filtro().replace(f"trim={INI}:{FIM},", ""), "-map", "[v0]", "-frames:v", "1", bg], check=True)
        im = Image.open(bg).convert("RGBA"); im.alpha_composite(quadro(q)); im.convert("RGB").save(f"{O}/q_{q:04.1f}.png")
    sys.exit()

TXT = O + "/textos.mov"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "qtrle", TXT], stdin=subprocess.PIPE)
for i in range(int(round(D * FPS))): p.stdin.write(quadro(i / FPS).tobytes())
p.stdin.close(); p.wait()
fc = base_filtro() + ";[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[tx];" \
     "[v0][tx]overlay=0:0:format=yuv420,format=yuv420p[v];" \
     f"[0:a]atrim={INI}:{FIM},asetpts=PTS-STARTPTS,highpass=f=80,afftdn=nr=14:nf=-40:tn=1,afftdn=nr=6:nf=-48," \
     f"afade=t=in:d=0.15,afade=t=out:st={D - 0.4:.2f}:d=0.4[a0];" \
     f"[2:a]volume=0.12,adelay={int(SERIE_FIM * 1000)}|{int(SERIE_FIM * 1000)}[s1];[3:a]volume=0.35,adelay={int(CLIQUE * 1000)}|{int(CLIQUE * 1000)}[s2];" \
     "[a0][s1][s2]amix=inputs=3:normalize=0:duration=first[a]"
SFX = "/home/user/app/video/public/sfx"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", TXT, "-i", f"{SFX}/pop.wav", "-i", f"{SFX}/tick.wav", "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "8000k", "-bufsize", "16000k", "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", SAIDA], check=True)
print("ok", D)
