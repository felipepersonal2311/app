# Reel 9 — abdominal no banco: título fixo, checklist (1 por vez, no topo das repetições) e frase final.
# Vídeo sem aceleração e sem mexer na cor (só escala + leve deslocamento para baixo). Áudio com redução de ruído.
# Uso: python3 reel9.py <pasta> <video> <saida.mp4> [--quadro t ...]
import subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, SAIDA = sys.argv[1:4]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
FPS, W, H = 30, 1080, 1920
INI, FIM = 0.0, 20.8          # corta só o fim morto (larga a anilha e levanta)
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
            cola(fr, im2, COL_X + im2.width / 2 + 120 * (1 - ease(p)), ITEM_Y0 + k * ITEM_DY, 1.0, ease(p * 1.6))
    if t >= FRASE_T:
        p = (t - FRASE_T) / 0.4
        cola(fr, FRASE, W / 2, FRASE_Y + 80 * (1 - ease(p)), 0.92 + 0.08 * ease_back(p), ease(p * 1.5))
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
     f"afade=t=in:d=0.15,afade=t=out:st={D - 0.4:.2f}:d=0.4[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", TXT, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "8000k", "-bufsize", "16000k", "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", SAIDA], check=True)
print("ok", D)
