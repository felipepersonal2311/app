# Reel 5 (5 erros) — cortes do Felipe; zoom por corte, lista de erros com ✓, palavras-chave, legendas, SFX e trilha. SDR bt709.
import json, math, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, F, SAIDA, SFX = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
FPS = 30
D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", F], capture_output=True, text=True).stdout)
pal = json.load(open(O + "/palavras.json"))
VEL = 1.2
for w in pal: w["i"] /= VEL; w["f"] /= VEL
FIX = {"1": "UMA", "2": "DUAS", "direto": "DIRECT"}
for w in pal:
    b = w["p"].strip(",.?"); 
    if b in FIX and not re.match(r"^\d\.$", w["p"]): w["p"] = w["p"].replace(b, FIX[b])

# ---------------- cortes do Felipe e zoom por corte ----------------
A, M, C = 1.35, 1.7, 2.0
CORTES = [(0.0, C, C + 0.1), (2.5, A, A + 0.05), (6.33, C, C + 0.06), (8.3, M, M + 0.03), (9.37, A, A + 0.05),
          (13.33, M, M + 0.03), (14.53, A, A + 0.05), (17.53, M, M + 0.04), (21.23, A, A + 0.05), (25.1, C, C + 0.06),
          (28.2, M, M + 0.03), (29.77, A, A + 0.03), (31.57, M, M + 0.06), (35.23, None, None)]
CORTES = [(t / VEL, a, b) for t, a, b in CORTES]
CTA, COMENTE = 35.23 / VEL, 37.40 / VEL
def zexpr():
    T = "(on/30)"; e = None
    for k in range(len(CORTES) - 1, -1, -1):
        t0, z0, z1 = CORTES[k]; t1 = CORTES[k + 1][0] if k + 1 < len(CORTES) else D
        if z0 is None:
            f = (f"(1.7+0.4*clip(({T}-{t0})/({COMENTE}-{t0}),0,1)+0.4*clip(({T}-{COMENTE})/0.2,0,1)"
                 f"+0.08*clip(({T}-{COMENTE})/({D}-{COMENTE}),0,1))")
        else:
            f = f"({z0}+{z1 - z0:.3f}*clip(({T}-{t0})/{t1 - t0:.3f},0,1))"
        e = f if e is None else f"if(lt({T},{t1}),{f},{e})"
    return e

# ---------------- gráficos ----------------
ANTON = O + "/Anton.woff"
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
VERMELHO, VERDE = (232, 52, 58, 255), (46, 189, 89, 255)
def fonte(n): return ImageFont.truetype(ANTON, n)
def palavra_img(txt, f, cor, stroke):
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 24, b - t + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((12 - l + 3, 12 - t + 5), txt, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((12 - l, 12 - t), txt, font=f, fill=cor, stroke_width=stroke, stroke_fill=PRETO)
    return im
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def alpha(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(a, 0)))); return im
def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    fr.alpha_composite(alpha(im, a), (int(cx - im.width / 2), int(cy - im.height / 2)))
def linhas(ls, rot=2):  # [(texto, cor, tamanho)]
    imgs = [palavra_img(t, fonte(s), c, 7) for t, c, s in ls]
    W = max(i.width for i in imgs); H = sum(i.height for i in imgs) - 30 * (len(imgs) - 1)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = 0
    for i in imgs: out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height - 30
    if out.width > 800: out = out.resize((800, int(out.height * 800 / out.width)), Image.LANCZOS)
    return out.rotate(rot, resample=Image.BICUBIC, expand=True) if rot else out
def pilula(txt, cor_fundo, tam=54):
    f = fonte(tam); l, t, r, b = f.getbbox(txt)
    w, h = r - l + 60, b - t + 34
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((12, 14, w + 12, h + 14), h // 2, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d.rounded_rectangle((10, 10, w + 10, h + 10), h // 2, fill=cor_fundo)
    d.text((40 - l, 27 - t), txt, font=f, fill=BRANCO)
    if im.width > 820: im = im.resize((820, int(im.height * 820 / im.width)), Image.LANCZOS)
    return im

KW_Y, CAP_Y = 850, 1055
ERROS = [(2.5, 3.55, "TREINAR SEM MÉTODO"), (8.3, 9.37, "CARGA LEVE DEMAIS"), (13.33, 14.53, "AMPLITUDE CURTA"),
         (17.53, 18.95, "TROCAR TUDO TODA SEMANA"), (28.2, 29.77, "FALTA DE CONSISTÊNCIA")]
ERROS = [(a / VEL, b / VEL, n) for a, b, n in ERROS]
TICK = [t / VEL for t in [8.3, 13.33, 17.53, 28.2, 34.75]]
BADGE = [pilula(f"ERRO {i + 1}", VERMELHO, 110) for i in range(5)]
PALAVRAS = [  # (ini, fim, imagem)
    (5.68, 6.33, linhas([("SEM MÉTODO", AMARELO, 110)])),
    (6.40, 8.30, linhas([("TEMPO NA ACADEMIA", BRANCO, 90), ("NÃO É RESULTADO", AMARELO, 90)])),
    (9.50, 10.52, linhas([("CARGA LEVE", AMARELO, 110)])),
    (10.52, 13.33, linhas([("ÚLTIMA REPETIÇÃO", BRANCO, 90), ("IGUAL À PRIMEIRA", AMARELO, 90)])),
    (14.60, 15.62, linhas([("CARGA ALTA", AMARELO, 110)])),
    (16.45, 17.53, linhas([("AMPLITUDE CURTA", AMARELO, 110)])),
    (19.94, 21.23, linhas([("TROCAR TUDO", BRANCO, 96), ("TODA SEMANA", AMARELO, 96)])),
    (22.60, 25.10, linhas([("SEM PROGRESSÃO", AMARELO, 110)])),
    (27.00, 28.20, linhas([("VOCÊ PROGRIDE", BRANCO, 96), ("O TREINO", AMARELO, 96)])),
    (29.85, 31.57, linhas([("FALTA DE", BRANCO, 96), ("CONSISTÊNCIA", AMARELO, 96)])),
    (31.65, 34.35, linhas([("UMA SEMANA SIM,", BRANCO, 90), ("OUTRA NÃO", AMARELO, 90)])),
]
PALAVRAS = [(a / VEL, b / VEL, im) for a, b, im in PALAVRAS]
GANCHO = linhas([("5 ERROS", AMARELO, 210), ("QUE SABOTAM O", BRANCO, 92), ("EMAGRECIMENTO", BRANCO, 92)])
CTA_TXT = linhas([("ABDÔMEN, PERNAS E GLÚTEOS", BRANCO, 84), ("DEFINIDOS", AMARELO, 120)])
COMENTA = linhas([("COMENTA", BRANCO, 110), ("MÉTODO", AMARELO, 190)])
P40 = pilula("COM APENAS 40 MIN POR DIA DE TREINO", VERMELHO, 52)

def entra(fr, im, t, ini, fim, cx, cy, lado=0):
    if not (ini <= t < fim): return
    p = (t - ini) / 0.3
    s = (0.6 + 0.4 * ease_back(p)) if lado == 0 else (0.85 + 0.15 * ease_back(p))
    s *= 1 + 0.01 * math.sin((t - ini) * 5)
    a = min(ease(p * 1.6), (fim - t) / 0.12)
    cola(fr, im, cx + lado * 240 * (1 - ease(p)), cy, s, a)

# legendas (fala exata; sem "erro N", sem o gancho e sem o CTA, que têm texto grande)
def fora(w):
    m = (w["i"] + w["f"]) / 2
    return m < ERROS[0][0] or m >= CTA or any(a <= m < b for a, b, _ in ERROS) or any(a - 0.05 <= m < b for a, b, _ in PALAVRAS)
F_LEG = fonte(72)
leg = [w for w in pal if not fora(w)]
grupos, cur = [], []
for w in leg:
    if cur and (len(cur) >= 3 or w["i"] - cur[-1]["f"] > 0.3 or re.search(r"[,.?!]$", cur[-1]["p"])
                or any(cur[-1]["f"] <= c[0] <= w["i"] + 0.05 for c in CORTES)):
        grupos.append(cur); cur = []
    cur.append(w)
grupos.append(cur)
for g in grupos:
    for w in g: w["img"] = palavra_img(re.sub(r"[,.?]$", "", w["p"]).upper(), F_LEG, BRANCO, 4)
def legenda(fr, t):
    for gi, g in enumerate(grupos):
        ini = g[0]["i"]; prox = grupos[gi + 1][0]["i"] if gi + 1 < len(grupos) else CTA
        fim = min(prox, g[-1]["f"] + 0.5, CTA, min([a for a, b, _ in PALAVRAS if a > ini] + [CTA]))
        if not (ini - 0.05 <= t < fim): continue
        lado = -1 if gi % 2 == 0 else 1
        ent = ease((t - ini + 0.05) / 0.18); sai = min(max((fim - t) / 0.08, 0), 1)
        esc = []
        for w in g:
            if t >= w["i"] - 0.04:
                sc = 1.3 - 0.3 * ease_back((t - w["i"] + 0.04) / 0.14)
                if w["i"] - 0.04 <= t < w["f"] + 0.05: sc *= 1.08
            else: sc = None
            esc.append(sc)
        base = sum(w["img"].width - 24 for w in g) + 20 * (len(g) - 1); k = min(1, 820 / base)
        esc = [sc * k if sc else sc for sc in esc]
        larg = [(w["img"].width - 24) * (sc or k) for w, sc in zip(g, esc)]
        x = (1080 - sum(larg) - 20 * k * (len(g) - 1)) / 2 + lado * 50 * (1 - ent)
        for w, sc, lw in zip(g, esc, larg):
            if sc: cola(fr, w["img"], x + lw / 2, CAP_Y, sc, min(sai, 0.25 + 0.75 * ent))
            x += lw + 20 * k

# lista dos erros (embaixo), com ✓ quando o erro termina
LX, LY, LH, LW = 150, 1170, 74, 780
F_LISTA, F_NUM = fonte(48), fonte(40)
def lista(fr, t):
    if t < ERROS[0][0] + 0.9 or t >= CTA + 0.25: return
    afim = min(1, (CTA + 0.25 - t) / 0.25)
    vis = [i for i, e in enumerate(ERROS) if t >= e[0] + 0.9]
    n = len(vis); hbox = 30 + n * LH
    lay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((LX - 24, LY - 18, LX + LW, LY - 18 + hbox), 30, fill=(10, 14, 30, 150))
    for i in vis:
        p = ease((t - ERROS[i][0] - 0.9) / 0.3)
        y = LY + i * LH; cx, cy = LX + 30, y + 34
        feito = t >= TICK[i]; pt = ease((t - TICK[i]) / 0.25) if feito else 0
        r = 28 * (1 + 0.25 * math.sin(math.pi * min(pt, 1)) if feito else 1)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=VERDE if feito else VERMELHO)
        if feito:
            k = min(1, pt * 1.5)
            pts = [(cx - 13, cy + 1), (cx - 4, cy + 11), (cx + 14, cy - 10)]
            seg = pts[:2] if k < 0.5 else pts
            if k < 0.5: seg = [pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * k * 2, pts[0][1] + (pts[1][1] - pts[0][1]) * k * 2)]
            else: seg = [pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * (k - 0.5) * 2, pts[1][1] + (pts[2][1] - pts[1][1]) * (k - 0.5) * 2)]
            d.line(seg, fill=BRANCO, width=7, joint="curve")
        else:
            l_, t_, r_, b_ = F_NUM.getbbox(str(i + 1)); d.text((cx - (r_ + l_) / 2, cy - (b_ + t_) / 2), str(i + 1), font=F_NUM, fill=BRANCO)
        atual = not feito
        d.text((LX + 78 + 40 * (1 - p), y + 2), ERROS[i][2], font=F_LISTA, fill=AMARELO if atual else BRANCO,
               stroke_width=3, stroke_fill=PRETO)
    fr.alpha_composite(alpha(lay, afim))

def badge(fr, t):
    for i, (ini, fim, _) in enumerate(ERROS):
        if not (ini <= t < ini + 0.9): continue
        p = (t - ini) / 0.28; s = 0.5 + 0.5 * ease_back(p)
        q = ease((t - ini - 0.6) / 0.3)  # voa para a lista
        cx = 540 + (LX + 30 - 540) * q; cy = KW_Y + (LY + i * LH + 34 - KW_Y) * q
        cola(fr, BADGE[i], cx, cy, s * (1 - 0.6 * q), 1 - 0.7 * q)

def quadro(t):
    fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    entra(fr, GANCHO, t, 0.0, ERROS[0][0], 540, 1010)
    badge(fr, t)
    for k, (ini, fim, im) in enumerate(PALAVRAS): entra(fr, im, t, ini, fim, 540, KW_Y, -1 if k % 2 == 0 else 1)
    legenda(fr, t); lista(fr, t)
    entra(fr, CTA_TXT, t, CTA + 0.05, COMENTE, 540, 920)
    entra(fr, COMENTA, t, COMENTE, D + 1, 540, 960)
    entra(fr, P40, t, CTA + 0.35, D + 1, 540, 1130 if t < COMENTE else 1160)
    return fr

if "--quadro" in sys.argv:
    t = float(sys.argv[sys.argv.index("--quadro") + 1]); quadro(t).save(O + f"/q_{t}.png"); sys.exit()

n = int(round(D * FPS))
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS),
                        "-i", "-", "-c:v", "qtrle", O + "/textos.mov"], stdin=subprocess.PIPE)
for i in range(n): enc.stdin.write(quadro(i / FPS).tobytes())
enc.stdin.close(); enc.wait()

# ---------------- montagem ----------------
MAT = "scale=out_color_matrix=bt709:out_range=tv"
# tratamento pedido pelo Felipe: menos brilho, mais contraste (só na luminância, pele preservada) + nitidez
_N = "clip((val-16)/219,0,1)"; _G = f"pow({_N},1.13)"
GRADE = f"hqdn3d=1:1:2:2,lutyuv=y='16+219*clip(({_G})*0.75+0.25*({_G})*({_G})*(3-2*({_G})),0,1)',eq=saturation=1.04"
fc = [f"[0:v]fps=30,{GRADE},scale=2160:3840:flags=lanczos,zoompan=z='{zexpr()}':x='960-960/zoom':y='960-960/zoom':d=1:s=1080x1920:fps=30,unsharp=5:5:0.55:5:5:0,setsar=1[vz]",
      f"[1:v]{MAT},format=yuva420p[tx]", "[vz][tx]overlay=0:0:shortest=1,format=yuv420p[out]"]
SONS = [(0.05, "whoosh.wav", 0.16)]
for ini, _, _ in ERROS: SONS += [(ini, "erro.wav", 0.14), (ini + 0.62, "whoosh.wav", 0.1)]
for t in TICK: SONS.append((t, "ok.wav", 0.14))
SONS += [(CTA, "whoosh.wav", 0.16), (COMENTE - 0.02, "thump.wav", 0.26)]
inp = ["-i", F, "-i", O + "/textos.mov", "-i", O + "/musica.wav"]
fc.append("[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=2[voz][sc]")
fc.append(f"[2:a]atrim=0:{D:.3f},lowpass=f=6000,volume=0.16,afade=t=in:d=0.4,afade=t=out:st={D - 1.2:.3f}:d=1.2[mu0]")
fc.append("[mu0][sc]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=300[mu]")
for j, (t, f, vol) in enumerate(SONS):
    inp += ["-i", f"{SFX}/{f}"]
    fc.append(f"[{3 + j}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={int(t * 1000)}:all=1[s{j}]")
fc.append("[voz][mu]" + "".join(f"[s{j}]" for j in range(len(SONS))) + f"amix=inputs={2 + len(SONS)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[out]", "-map", "[aout]",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-maxrate", "5300k", "-bufsize", "10600k", "-tune", "film", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{D:.3f}", SAIDA]
subprocess.run(cmd, check=True)
print("ok", round(D, 2), "s,", len(grupos), "legendas")
