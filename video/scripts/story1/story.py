# Story "encerrando o expediente": notebook fechando em bumerangue + textos + congelado final.
# Cor preservada: decodifica em RGB (faixa cheia do iPhone) e volta para bt709 tv, sem mexer em tom.
# Uso: python3 story.py <pasta> <video> <saida.mp4> [--quadro t ...]
import math, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, SAIDA = sys.argv[1:4]
QUADROS = [float(x) for x in sys.argv[sys.argv.index("--quadro") + 1:]] if "--quadro" in sys.argv else None
W, H, FPS = 1080, 1920, 30
SEM_TEXTO = True   # v2: sem nenhum texto na tela (pedido do Felipe)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "scale=in_color_matrix=bt709:in_range=pc:flags=accurate_rnd+full_chroma_int",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); N = len(F)

# linha do tempo em índices de quadro do original
ABRE = list(np.arange(0, 34, 1.0))                     # 0–1,1 s: notebook aberto (22:29 na tela)
FECHA = list(np.arange(34, 72, 1.6))                   # fechar acelerado
VOLTA = FECHA[::-1]
SEQ = ABRE + FECHA + VOLTA + FECHA + VOLTA + FECHA     # bumerangue: fecha, abre, fecha, abre, fecha
T_FIM_BUM = len(SEQ) / FPS
SEQ += list(np.arange(72, N, 1.0))                     # fechado
T_ENC = len(SEQ) / FPS - 0.35
SEQ += [N - 1] * int(2.6 * FPS)                        # congelado com o texto final
D = len(SEQ) / FPS
PASSES = [len(ABRE) / FPS + k * len(FECHA) / FPS for k in range(5)]

ANTON = O + "/Anton.ttf"; EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def texto(txt, tam, cor):
    f = ImageFont.truetype(ANTON, tam); st = max(4, tam // 16); ct, cb = f.getbbox("H")[1], f.getbbox("H")[3]; m = int(0.4 * tam)
    im = Image.new("RGBA", (int(f.getlength(txt)) + 2 * st + 2 * m, cb - ct + 2 * st + 2 * m), (0, 0, 0, 0))
    org = (m + st, m + st - ct); sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 3, org[1] + 5), txt, font=f, fill=(0, 0, 0, 150), stroke_width=st, stroke_fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); ImageDraw.Draw(im).text(org, txt, font=f, fill=cor, stroke_width=st, stroke_fill=PRETO)
    return im
def emoji(ch, tam):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    return im.crop(im.getbbox()).resize((tam, tam), Image.LANCZOS)
def junta(*ims, gap=10):
    w = sum(i.width for i in ims) + gap * (len(ims) - 1); h = max(i.height for i in ims)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    for i in ims: o.alpha_composite(i, (x, (h - i.height) // 2)); x += i.width + gap
    return o
def empilha(*ims, gap=-10):
    w = max(i.width for i in ims); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: o.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + gap
    return o
HORA = empilha(texto("30/12 • 22:29", 120, AMARELO), texto("E EU AINDA AQUI", 92, BRANCO))
FIM = empilha(texto("EXPEDIENTE", 130, BRANCO), junta(texto("ENCERRADO", 150, AMARELO), emoji("✅", 120), gap=4))
TY = 1590   # mesa vazia, abaixo do notebook e acima da barra de resposta do story

def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if a <= 0.01: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def textos(t):
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if SEM_TEXTO: return fr
    if t < T_ENC:
        p = (t - 0.1) / 0.35; q = (T_ENC - t) / 0.2
        cola(fr, HORA, W / 2, TY, 0.6 + 0.4 * ease_back(p), min(ease(p * 1.6), ease(q)))
    else:
        p = (t - T_ENC) / 0.35
        s = (0.5 + 0.5 * ease_back(p)) * (1 + 0.05 * math.sin(math.pi * min(max((t - T_ENC - 0.35) / 0.25, 0), 1)))
        cola(fr, FIM, W / 2, TY, s, ease(p * 1.6))
    return fr
def quadro(i):
    t = i / FPS; x = SEQ[i]; a = int(x); b = min(a + 1, N - 1); u = x - a
    img = F[a] if u < 1e-3 else (F[a] * (1 - u) + F[b] * u)
    if t >= T_ENC:   # leve aproximação no congelado final
        z = 1 + 0.06 * ease((t - T_ENC) / 1.5); img = np.asarray(Image.fromarray(np.uint8(img)).resize((int(W * z), int(H * z)), Image.LANCZOS))
        y0, x0 = (img.shape[0] - H) // 2, (img.shape[1] - W) // 2; img = img[y0:y0 + H, x0:x0 + W]
    tx = np.asarray(textos(t), np.float32); al = tx[..., 3:] / 255
    return np.clip(np.asarray(img, np.float32) * (1 - al) + tx[..., :3] * al + 0.5, 0, 255).astype(np.uint8)

if QUADROS is not None:
    for q in QUADROS: Image.fromarray(quadro(int(q * FPS))).save(f"{O}/q_{q:04.1f}.png")
    sys.exit()
VID = O + "/video.mkv"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-color_range", "tv", VID], stdin=subprocess.PIPE)
for i in range(len(SEQ)): enc.stdin.write(quadro(i).tobytes())
enc.stdin.close(); enc.wait()
SFX = "/home/user/app/video/public/sfx"
ef = [("whoosh", p, 0.35) for p in PASSES] + [("thump", T_FIM_BUM - 0.05, 0.6)] + ([] if SEM_TEXTO else [("ding1", T_ENC, 0.45)]) + []
ins = ["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={D:.3f}", "-i", VID]; fc = ""; mix = "[0:a]"
for k, (n, t, g) in enumerate(ef):
    ins += ["-i", f"{SFX}/{n}.wav"]; ms = int(t * 1000)
    fc += f"[{2 + k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={ms}|{ms}[e{k}];"; mix += f"[e{k}]"
fc += mix + f"amix=inputs={1 + len(ef)}:normalize=0:duration=first,alimiter=limit=0.89[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "1:v", "-map", "[a]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", SAIDA], check=True)
print("ok", round(D, 2))
