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
DESC = 80                     # desce o vídeo 80 px para o título não encostar na anilha no topo do movimento
ITENS_T = [1.4, 4.53, 7.33, 10.23]   # topos de repetição
FRASE_T = 13.93

MONT = ImageFont.truetype(O + "/Montserrat-800.woff", 10).path
def f(n): return ImageFont.truetype(MONT, n)
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def caixa(linhas, tam, cor=BRANCO, pad=(30, 18), destaque=None, alinhar="c", gap=10, raio=22):
    """linhas de texto sobre caixa escura translúcida"""
    ft = f(tam); asc, desc = ft.getmetrics(); lh = asc + desc
    larg = max(ft.getlength(l) for l in linhas)
    w = int(larg + 2 * pad[0]); h = int(len(linhas) * lh + (len(linhas) - 1) * gap + 2 * pad[1])
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 24, w + 20, h + 24), raio, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((20, 20, w + 20, h + 20), raio, fill=(12, 12, 14, 185))
    y = 20 + pad[1]
    for i, l in enumerate(linhas):
        x = 20 + pad[0] + ((larg - ft.getlength(l)) / 2 if alinhar == "c" else 0)
        d.text((x, y + asc), l, font=ft, fill=(destaque if destaque and i == destaque[0] else cor), anchor="ls")
        y += lh + gap
    return im

TITULO = caixa(["4 requisitos para um", "abdômen forte e definido"], 54, gap=6)
def item(n, l1, l2):
    ft = f(40); asc, desc = ft.getmetrics(); lh = asc + desc
    larg = max(ft.getlength(l1), ft.getlength(l2)); R = 30
    w = int(larg + 2 * R + 24 + 44); h = int(2 * lh + 4 + 28)
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 24, w + 20, h + 24), 20, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((20, 20, w + 20, h + 20), 20, fill=(12, 12, 14, 185))
    cx, cy = 20 + 18 + R, 20 + h / 2
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=AMARELO)
    d.text((cx, cy + 1), str(n), font=f(36), fill=PRETO, anchor="mm")
    x = cx + R + 22; y = 20 + 14
    d.text((x, y + asc), l1, font=ft, fill=BRANCO, anchor="ls"); d.text((x, y + lh + 4 + asc), l2, font=ft, fill=BRANCO, anchor="ls")
    return im
ITENS = [item(1, "Tensão", "mecânica"), item(2, "Tempo sob", "tensão"), item(3, "Intervalo", "adequado"), item(4, "Séries perto", "da falha")]
FRASE = caixa(["Exercícios abdominais precisam dos", "mesmos requisitos que outros", "músculos para evoluírem."], 40, gap=6)

TIT_Y = 285 + TITULO.height / 2 - 20                 # topo da caixa em y≈285
COL_X = 940 - max(i.width for i in ITENS) / 2 + 20   # coluna da direita, borda em x≈940
ITEM_Y0, ITEM_DY = 505, 118
FRASE_Y = 1550 - FRASE.height / 2 + 20               # base da caixa em y≈1550

def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if a <= 0.01: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def quadro(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cola(fr, TITULO, W / 2, TIT_Y, 0.9 + 0.1 * ease_back(t / 0.35) if t < 0.35 else 1.0, 1.0)   # visível já no 1º quadro
    for k, (ti, im) in enumerate(zip(ITENS_T, ITENS)):
        if t >= ti:
            p = (t - ti) / 0.35
            cola(fr, im, COL_X + 160 * (1 - ease(p)), ITEM_Y0 + k * ITEM_DY, 0.85 + 0.15 * ease_back(p), ease(p * 1.6))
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
