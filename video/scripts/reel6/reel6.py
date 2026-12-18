# Reel 6 (Carol e Dani) — falando para a câmera. Cortes (última versão de cada fala, silêncios),
# zoom suave por trecho, textos de destaque no topo, prints na parte de baixo, legendas da fala,
# limpeza de áudio e trilha baixa. Cor original preservada (bt709, só conversão de faixa pc→tv).
# Uso: python3 reel6.py <pasta> <video_fonte> <saida.mp4> <pasta_sfx> [--quadro t]
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

O, SRC, SAIDA, SFX = sys.argv[1:5]
QUADRO = float(sys.argv[sys.argv.index("--quadro") + 1]) if "--quadro" in sys.argv else None
FPS = 30
def run(*a): subprocess.run(a, check=True)
def snap(t): return round(t * FPS) / FPS

# ---------------- cortes (tempos do vídeo fonte) ----------------
# fala: segmentos de voz medidos por energia; corta 1ª versão de "Treinos curtos..." (6.05–9.27)
# e as 2 primeiras de "Então você está esperando o quê" (32.0–34.8) + o "o quê?" repetido (35.86–36.25)
KEEP = [(0.00, 4.20), (4.33, 5.90), (9.26, 12.43), (12.57, 14.23), (14.33, 15.71), (15.80, 17.81),
        (17.94, 20.43), (20.52, 22.15), (22.34, 24.89), (25.28, 28.50), (28.59, 31.83),
        (34.85, 35.87), (36.25, 38.41), (38.56, 43.17), (43.20, 43.88)]
KEEP = [(snap(a), snap(b)) for a, b in KEEP]
OFF = []; acc = 0.0
for a, b in KEEP: OFF.append(acc); acc += b - a
D = acc
def novo(t):  # tempo fonte -> tempo editado (None se cortado)
    for (a, b), o in zip(KEEP, OFF):
        if a <= t < b: return o + t - a
    return None
def novo_ini(t):  # para limites de trecho: início do 1º segmento mantido em t ou depois
    for (a, b), o in zip(KEEP, OFF):
        if t < b: return o + max(0, t - a)
    return D

CUT, VOZ = O + "/cut.mov", O + "/voz.wav"
if not os.path.exists(CUT):
    fc = []
    for i, (a, b) in enumerate(KEEP):
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={b - a - 0.015:.3f}:d=0.015[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(KEEP))) + f"concat=n={len(KEEP)}:v=1:a=1[v][a]")
    run("ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-crf", "6", "-preset", "medium", "-pix_fmt", "yuvj420p", "-color_range", "pc",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "pcm_s16le", "-ar", "48000", CUT)

# ---------------- áudio da voz ----------------
if not os.path.exists(VOZ):
    run("ffmpeg", "-v", "error", "-y", "-i", CUT, "-vn", "-ac", "1", "-ar", "48000",
        "-af", "highpass=f=75,afftdn=nr=10:nf=-44:tn=1,afftdn=nr=4:nf=-50", O + "/voz_dn.wav")
    import wave
    with wave.open(O + "/voz_dn.wav") as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    h = 480; n = len(x) // h
    db = np.array([20 * np.log10(np.sqrt((x[i * h:(i + 1) * h] ** 2).mean()) + 1e-9) for i in range(n)])
    fala = db > (np.percentile(db, 90) - 30)
    g = fala.astype(float)
    # segura 150 ms depois e abre 40 ms antes de cada fala
    g = np.maximum.reduce([np.roll(g, k) for k in range(0, 16)] + [np.roll(g, -k) for k in range(1, 5)])
    g = np.where(g > 0, 1.0, 0.06)  # pausa: ambiente cai ~24 dB
    ker = np.ones(4) / 4; g = np.convolve(g, ker, "same")
    env = np.interp(np.arange(len(x)), np.arange(n) * h + h / 2, g)
    y = (x * env * 32767).clip(-32768, 32767).astype(np.int16)
    with wave.open(O + "/voz_gate.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(y.tobytes())
    run("ffmpeg", "-v", "error", "-y", "-i", O + "/voz_gate.wav", "-af",
        "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=150:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=6", "-ar", "48000", VOZ)

# ---------------- palavras (tempo editado) ----------------
pal = []
for w in json.load(open(O + "/palavras.json")):
    m = novo((w["i"] + w["f"]) / 2)
    if m is None: continue
    d = m - (w["i"] + w["f"]) / 2
    pal.append({"p": w["p"], "i": w["i"] + d, "f": w["f"] + d, "src": w["i"]})
# correções de transcrição
txt = []
for k, w in enumerate(pal):
    p = w["p"]
    if p == "Trinos": p = "Treinos"
    if p == "um" and k + 1 < len(pal) and pal[k + 1]["p"] == "número": continue
    if p == "número": p = "inúmeras"
    if p == "de" and k and pal[k - 1]["p"] == "número": pal[k - 1]["f"] = w["f"]; continue
    if p == "a" and k + 1 < len(pal) and pal[k + 1]["p"] == "método": continue
    if p == "O" and 36.0 < w["src"] < 36.6: p = "o"
    w["p"] = p; txt.append(w)
pal = txt

# trechos (tempo editado)
T = [0.0, novo_ini(9.26), novo_ini(14.33), novo_ini(22.34), novo_ini(25.28), novo_ini(34.85)]
TC = novo_ini(36.25)          # plano fechado (CTA)
MET = next(w for w in pal if w["p"].lower().startswith("método") and w["i"] > T[5])
PRINT_C = (T[2], T[4]); PRINT_D = (T[4], T[5] - 0.1)
# trechos em que a fala repete o texto de destaque: sai da legenda
ESCONDE = [(novo_ini(2.20), novo_ini(4.25)), (novo_ini(14.33), novo_ini(15.75)), (novo_ini(25.28), novo_ini(26.72))]

# ---------------- zoom (zoompan na fonte ampliada 2160x3840) ----------------
def zexpr():
    t = "(on/30)"
    base = [1.12, 1.15, 1.18, 1.13, 1.16, 1.20]
    partes = []
    lim = T[1:] + [TC]
    for k in range(6):
        a, b = T[k], lim[k]
        partes.append((b, f"({base[k]}+0.03*clip(({t}-{a:.3f})/{b - a:.3f},0,1))"))
    cta = (f"(1.0+0.07*clip(({t}-{TC:.3f})/{MET['i'] - TC:.3f},0,1)"
           f"+0.06*clip(({t}-{MET['i']:.3f})/0.25,0,1)+0.02*clip(({t}-{MET['i']:.3f})/{D - MET['i']:.3f},0,1))")
    e = cta
    for b, f in reversed(partes): e = f"if(lt({t},{b:.3f}),{f},{e})"
    return e
def pos(fw, fh, alvo_y):  # rosto (fração da fonte) -> canto do recorte
    return (f"clip({fw}*iw-0.5*iw/zoom,0,iw-iw/zoom)", f"clip({fh}*ih-{alvo_y / 1920}*ih/zoom,0,ih-ih/zoom)")
xa, ya = pos(0.56, 0.40, 720)       # plano aberto: rosto em y≈720
_, yp = pos(0.56, 0.40, 640)        # durante os prints: rosto em y≈640
xc, yc = pos(0.43, 0.305, 586)      # plano fechado: posição natural
xb, yb = pos(0.44, 0.42, 600)       # CTA, plano aberto: rosto mais alto para o COMENTA MÉTODO ficar abaixo do queixo
XZ = f"if(lt(on/30,{T[5]:.3f}),{xa},if(lt(on/30,{TC:.3f}),{xb},{xc}))"
YZ = f"if(lt(on/30,{T[2]:.3f}),{ya},if(lt(on/30,{T[5]:.3f}),{yp},if(lt(on/30,{TC:.3f}),{yb},{yc})))"

# ---------------- gráficos ----------------
ANTON = O + "/Anton.ttf"; MONT = O + "/Montserrat-800.woff"
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x): x = min(max(x, 0), 1); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def alpha(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * max(a, 0)))); return im
def cola(fr, im, cx, cy, s=1.0, a=1.0):
    if a <= 0: return
    if s != 1: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    fr.alpha_composite(alpha(im, a), (int(cx - im.width / 2), int(cy - im.height / 2)))
def texto_img(txt, f, cor, stroke, sombra=150):
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 24, b - t + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((12 - l + 2, 12 - t + 4), txt, font=f, fill=(0, 0, 0, sombra), stroke_width=stroke, stroke_fill=(0, 0, 0, sombra))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((12 - l, 12 - t), txt, font=f, fill=cor, stroke_width=stroke, stroke_fill=PRETO)
    return im
def palavra_img(txt, f, cor, stroke):
    asc, desc = f.getmetrics(); w = int(f.getlength(txt)) + 2 * stroke
    H = asc + desc + 2 * stroke
    im = Image.new("RGBA", (w + 24, H + 24), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((12 + stroke + 2, 12 + stroke + asc + 4), txt, font=f, fill=(0, 0, 0, 150), anchor="ls", stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).text((12 + stroke, 12 + stroke + asc), txt, font=f, fill=cor, anchor="ls", stroke_width=stroke, stroke_fill=PRETO)
    return im
def destaque(ls, maxh=190):  # [(texto, cor, tamanho)] Anton, máx. 800 px de largura
    imgs = [texto_img(t, ImageFont.truetype(ANTON, s), c, 6) for t, c, s in ls]
    W = max(i.width for i in imgs); H = sum(i.height for i in imgs) - 26 * (len(imgs) - 1)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = 0
    for i in imgs: out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height - 26
    k = min(1, 820 / out.width, maxh / out.height)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if k < 1 else out

TOP_Y = 385
DESTAQUES = [
    destaque([("NÃO PRECISA", BRANCO, 96), ("DE 2 HORAS", AMARELO, 110)]),
    destaque([("40 MINUTOS SÃO", AMARELO, 100), ("O SUFICIENTE", BRANCO, 96)]),
    destaque([("FAZ IGUAL A CAROL", AMARELO, 96)], maxh=100),
    destaque([("TREINO DENTRO DO TEMPO DELA", AMARELO, 96)], maxh=100),
    destaque([("E A DANI, COM 1 SEMANA", AMARELO, 96)], maxh=100),
]
COMENTA = destaque([("COMENTA", BRANCO, 100), ("MÉTODO", AMARELO, 170)], maxh=250)
CTA_Y, CAP_Y, CAP_Y_CTA = 1080, 1095, 1290

def print_img(nome, maxw=820, maxh=380):
    caminho = O + "/" + nome
    if os.path.exists(caminho):
        im = Image.open(caminho).convert("RGBA")
    else:  # provisório até chegar o print
        im = Image.new("RGBA", (900, 380), (40, 40, 40, 255)); d = ImageDraw.Draw(im)
        d.text((450, 190), f"PRINT {nome.split('.')[0].upper()}", font=ImageFont.truetype(MONT, 60), fill=BRANCO, anchor="mm")
    k = min(maxw / im.width, maxh / im.height); im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 26, fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.array(im.getchannel("A")), np.array(m))))
    out = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 26, im.width + 20, im.height + 26), 26, fill=(0, 0, 0, 140))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); out.alpha_composite(im, (20, 20))
    return out
# print inteiro (conversa real); depois de um tempo aproxima devagar na mensagem
def moldura(im):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 26, fill=255)
    im = im.copy(); im.putalpha(m)
    out = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((20, 26, im.width + 20, im.height + 26), 26, fill=(0, 0, 0, 140))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); out.alpha_composite(im, (20, 20))
    return out
def print_quadro(im, alvo, p):  # p: 0 = print inteiro, 1 = recorte na mensagem
    x0, y0, x1, y1 = [a + (b - a) * p for a, b in zip((0, 0, im.width, im.height), alvo)]
    k = min(800 / (x1 - x0), 540 / (y1 - y0))
    return moldura(im.crop((int(x0), int(y0), int(x1), int(y1))).resize((int((x1 - x0) * k), int((y1 - y0) * k)), Image.LANCZOS))
PRINTS = [(PRINT_C, Image.open(O + "/carol.jpg").convert("RGBA"), (0, 290, 1179, 884), 2.0),
          (PRINT_D, Image.open(O + "/dani.jpg").convert("RGBA"), (0, 560, 1179, 1100), 1.0)]
PRINT_BASE = 1550 + 20  # borda de baixo do print (com sombra) fica em y 1550

# ---------------- legendas ----------------
F_LEG = ImageFont.truetype(MONT, 62)
def escondida(w):
    m = (w["i"] + w["f"]) / 2
    return any(a <= m < b for a, b in ESCONDE)
leg = [w for w in pal if not escondida(w)]
grupos, cur = [], []
def larg(ws): return sum(F_LEG.getlength(w["p"]) for w in ws) + 16 * len(ws)
for w in leg:
    quebra = cur and (w["i"] - cur[-1]["f"] > 0.35 or re.search(r"[.?!]$", cur[-1]["p"])
                      or (re.search(r",$", cur[-1]["p"]) and len(cur) >= 3) or larg(cur + [w]) > (790 if T[2] <= w["i"] < T[5] else 1500)
                      or any(cur[-1]["f"] <= c <= w["i"] + 0.05 for c in T[1:] + [TC]))
    if quebra: grupos.append(cur); cur = []
    cur.append(w)
grupos.append(cur)
for g in grupos:
    for w in g:
        p = w["p"]
        if p.lower().startswith("método") and w["i"] >= T[5]: w["img"] = palavra_img("MÉTODO", F_LEG, AMARELO, 5)
        else: w["img"] = palavra_img(p, F_LEG, BRANCO, 5)
    # quebra em até 2 linhas equilibradas
    tot = larg(g); linha, acc2 = 0, 0
    for w in g:
        if linha == 0 and acc2 > 0 and acc2 + F_LEG.getlength(w["p"]) / 2 > tot / 2 and tot > 800: linha = 1
        w["ln"] = linha; acc2 += F_LEG.getlength(w["p"]) + 16
def legenda(fr, t):
    for gi, g in enumerate(grupos):
        ini = g[0]["i"]; prox = grupos[gi + 1][0]["i"] if gi + 1 < len(grupos) else D
        fim = min(prox, g[-1]["f"] + 0.35)
        if ini < PRINT_C[0]: fim = min(fim, PRINT_C[0])  # legenda baixa não fica por cima do print
        if not (ini - 0.05 <= t < fim): continue
        cy = CAP_Y_CTA if ini >= T[5] else (975 if T[2] <= ini < T[5] else CAP_Y)
        sai = min(max((fim - t) / 0.08, 0), 1)
        nl = 1 + max(w["ln"] for w in g); lh = 76
        for ln in range(nl):
            ws = [w for w in g if w["ln"] == ln]
            W = sum(w["img"].width - 24 for w in ws) + 24 * (len(ws) - 1); k = min(1, 800 / W)
            x = (1080 - W * k) / 2; y = cy + (ln - (nl - 1) / 2) * lh
            for w in ws:
                lw = (w["img"].width - 24) * k
                if t >= w["i"] - 0.04:
                    p = (t - w["i"] + 0.04) / 0.14
                    s = k * (1.08 - 0.08 * ease_back(p))
                    cola(fr, w["img"], x + lw / 2, y, s, min(ease(p * 2), sai))
                x += lw + 24 * k
        return

# ---------------- quadro a quadro ----------------
def quadro(t):
    fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    # destaques no topo: entra no início do trecho, sai quando o próximo começa
    for k, im in enumerate(DESTAQUES):
        a, b = T[k], T[k + 1]
        if a <= t < b:
            p = (t - a) / 0.3
            cola(fr, im, 540, TOP_Y if k < 2 else 345, 0.7 + 0.3 * ease_back(p), min(ease(p * 1.6), (b - t) / 0.1))
    if t >= T[5]:  # CTA: COMENTA MÉTODO até o fim, abaixo do rosto
        p = (t - T[5]) / 0.35; pm = (t - MET["i"]) / 0.25
        s = (0.7 + 0.3 * ease_back(p)) * (1 + 0.1 * math.sin(math.pi * min(max(pm, 0), 1)))
        cola(fr, COMENTA, 540, CTA_Y, s, ease(p * 1.6))
    for (a, b), src, alvo, espera in PRINTS:
        if a <= t < b:
            im = print_quadro(src, alvo, ease((t - a - espera) / 0.7) if t > a + espera else 0)
            p = (t - a) / 0.3; q = (b - t) / 0.2
            cy = PRINT_BASE - im.height / 2 + 120 * (1 - ease(p))
            cola(fr, im, 540, cy, 0.94 + 0.06 * ease(p), min(ease(p * 1.5), q))
    legenda(fr, t)
    return fr

if QUADRO is not None:
    quadro(QUADRO).save(O + "/quadro_txt.png"); print("T", [round(x, 2) for x in T], "TC", round(TC, 2), "D", round(D, 2)); sys.exit()

TXT = O + "/textos.mov"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS),
                      "-i", "-", "-c:v", "qtrle", TXT], stdin=subprocess.PIPE)
for i in range(int(round(D * FPS))): p.stdin.write(quadro(i / FPS).tobytes())
p.stdin.close(); p.wait()

# ---------------- sons e mixagem ----------------
sfx = [("whoosh.wav", t + 0.0, 0.10) for t in T[1:]] + [("pop.wav", PRINT_C[0] + 0.05, 0.12), ("pop.wav", PRINT_D[0] + 0.05, 0.12),
       ("thump.wav", MET["i"], 0.14)]
ins = ["-i", CUT, "-i", TXT, "-i", VOZ, "-stream_loop", "-1", "-i", O + "/musica.wav"]
for f, _, _ in sfx: ins += ["-i", f"{SFX}/{f}"]
fc = [f"[0:v]scale=2160:3840:flags=lanczos:in_range=pc:out_range=tv,format=yuv420p,"
      f"zoompan=z='{zexpr()}':x='{XZ}':y='{YZ}':d=1:s=1080x1920:fps=30,unsharp=5:5:0.35:5:5:0,setsar=1[vz]",
      "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[tx]",
      "[vz][tx]overlay=0:0:format=yuv420,format=yuv420p[v]",
      "[2:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit[voz][sc]",
      f"[3:a]atrim=0:{D:.3f},afade=t=out:st={D - 1.2:.3f}:d=1.2,aformat=sample_rates=48000:channel_layouts=stereo,lowpass=7000,volume=0.11[mus]",
      "[mus][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mduck]"]
lab = []
for k, (f, t, g) in enumerate(sfx):
    fc.append(f"[{4 + k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g},adelay={int(t * 1000)}|{int(t * 1000)}[s{k}]")
    lab.append(f"[s{k}]")
fc.append(f"[voz][mduck]{''.join(lab)}amix=inputs={2 + len(sfx)}:normalize=0:duration=first,alimiter=limit=0.89[a]")
run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{D:.3f}",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "5500k", "-bufsize", "11000k", "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", SAIDA)
print(f"ok {D:.2f} s, {len(grupos)} legendas, trechos {[round(x, 2) for x in T]} TC {TC:.2f}")
