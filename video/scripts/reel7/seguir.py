# Final do Reel: print do perfil entra embaixo e uma setinha clica em "Seguir" (vira "Seguindo").
# Uso: python3 seguir.py <pasta> <video> <saida.mp4> <pasta_sfx>
import math, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, SRC, SAIDA, SFX = sys.argv[1:5]
FPS = 30
D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout)
INI, CLIQUE = 68.6, 70.62          # "E para mais conteúdos..." / "seguir"
CHEGA = CLIQUE - 0.25              # a seta chega no botão

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ease_io(x): x = min(max(x, 0), 1); return 3 * x * x - 2 * x * x * x

# print do perfil e versão com o botão "Seguindo"
perfil = Image.open(O + "/perfil.jpg").convert("RGBA")
BOT = (48, 744, 582, 838)          # botão Seguir no print (px do print)
seguindo = perfil.copy(); d = ImageDraw.Draw(seguindo)
d.rounded_rectangle(BOT, 18, fill=(43, 48, 54, 255))
f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 38)
d.text(((BOT[0] + BOT[2]) / 2, (BOT[1] + BOT[3]) / 2), "Seguindo", font=f, fill=(255, 255, 255, 255), anchor="mm")
W = 760; K = W / perfil.width; H = int(perfil.height * K)
def cartao(im):
    im = im.resize((W, H), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), 30, fill=255); im.putalpha(m)
    out = Image.new("RGBA", (W + 60, H + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((30, 40, W + 30, H + 40), 30, fill=(0, 0, 0, 150))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(im, (30, 30))
    return out
C1, C2 = cartao(perfil), cartao(seguindo)
CX, BASE = 540, 1550               # borda de baixo do print em y 1550 (área segura)
CY = BASE - H / 2

# setinha (cursor), ponta em (0,0)
S = 2.2
pts = [(0, 0), (0, 34), (8, 26), (14, 40), (20, 37), (14, 24), (25, 24)]
seta = Image.new("RGBA", (int(40 * S) + 20, int(50 * S) + 20), (0, 0, 0, 0))
sh = Image.new("RGBA", seta.size, (0, 0, 0, 0))
P = [(10 + x * S, 10 + y * S) for x, y in pts]
ImageDraw.Draw(sh).polygon([(x + 3, y + 5) for x, y in P], fill=(0, 0, 0, 140))
seta.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
ImageDraw.Draw(seta).polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=4)

def alvo():  # centro do botão Seguir no quadro
    bx = CX - W / 2 + (BOT[0] + BOT[2]) / 2 * K; by = CY - H / 2 + (BOT[1] + BOT[3]) / 2 * K
    return bx, by
def quadro(t):
    fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    p = (t - INI) / 0.4
    im = C2 if t >= CLIQUE + 0.05 else C1
    s = 0.85 + 0.15 * ease_back(p)
    # leve "soco" no cartão no clique
    if CLIQUE <= t < CLIQUE + 0.25: s *= 1 - 0.025 * math.sin(math.pi * (t - CLIQUE) / 0.25)
    im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    a = ease(p * 1.5)
    if a < 1: im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
    cy = CY + 160 * (1 - ease(p))
    fr.alpha_composite(im2, (int(CX - im2.width / 2), int(cy - im2.height / 2)))
    bx, by = alvo()
    # onda do clique
    if CLIQUE <= t < CLIQUE + 0.45:
        q = (t - CLIQUE) / 0.45; r = 20 + 90 * ease(q)
        ov = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 255, 255, int(230 * (1 - q))), width=8)
        fr.alpha_composite(ov)
    # setinha: entra pela direita/baixo, chega no botão, clica e se afasta um pouco
    t0 = INI + 0.6
    if t >= t0:
        x0, y0 = 980, 1700
        if t < CHEGA: u = ease_io((t - t0) / (CHEGA - t0)); x, y = x0 + (bx - x0) * u, y0 + (by - y0) * u
        else:
            v = ease((t - CLIQUE - 0.3) / 0.5) if t > CLIQUE + 0.3 else 0
            x, y = bx + 60 * v, by + 50 * v
        sc = 1.0
        if CLIQUE - 0.08 <= t < CLIQUE + 0.15: sc = 0.8
        ar = seta.resize((int(seta.width * sc), int(seta.height * sc)), Image.LANCZOS) if sc != 1 else seta
        fr.alpha_composite(ar, (int(x - 10 * sc), int(y - 10 * sc)))
    return fr

TXT = O + "/seguir.mov"; N = int(round((D - INI) * FPS)) + 2
pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS),
                       "-i", "-", "-c:v", "qtrle", TXT], stdin=subprocess.PIPE)
for i in range(N): pr.stdin.write(quadro(INI + i / FPS).tobytes())
pr.stdin.close(); pr.wait()

fc = ["[0:v]fps=30,scale=1080:1920:flags=lanczos,setsar=1[v0]",
      f"[1:v]setpts=PTS+{INI}/TB,scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[tx]",
      "[v0][tx]overlay=0:0:format=yuv420:eof_action=pass,format=yuv420p[v]",
      f"[2:a]volume=0.12,adelay={int(INI * 1000 + 50)}|{int(INI * 1000 + 50)}[s1]",
      f"[3:a]volume=0.35,adelay={int(CLIQUE * 1000)}|{int(CLIQUE * 1000)}[s2]",
      "[0:a][s1][s2]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[a]"]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", TXT, "-i", f"{SFX}/pop.wav", "-i", f"{SFX}/tick.wav",
                "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "2900k", "-bufsize", "5800k", "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", SAIDA], check=True)
print("ok", D)
