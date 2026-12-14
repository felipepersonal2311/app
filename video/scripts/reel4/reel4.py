# Reel 4 (leg press) — SDR bt709: monta sem conversão de cor; textos entram convertidos com a matriz bt709
import json, math, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
O, F, SAIDA, SFX = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
FPS, SR = 30, 44100
pal = json.load(open(O + "/palavras.json"))
for w in pal:
    w["p"] = {"lego": "leg", "ta": "tá"}.get(w["p"], w["p"])

# ---------------- blocos: (src_ini, src_fim, velocidade, maior pausa mantida, tag) ----------------
BLOCOS = [
    (1.3, 8.23, 1.0, 0.35, "abertura"),
    (8.23, 16.75, 1.15, 0.3, "peso"),
    (17.2, 28.95, 1.0, 0.9, "completa"),
    (28.95, 33.85, 1.18, 0.3, "explica"),
    (41.35, 42.55, 1.18, 0.3, "explica"),
    (45.2, 56.95, 1.0, 0.45, "carga"),
    (57.7, 71.75, 1.0, 0.3, "cta"),
]
SEG = []  # (a, b, v, tag, bloco)
for bi, (A, B, v, gmax, tag) in enumerate(BLOCOS):
    ws = [w for w in pal if A <= (w["i"] + w["f"]) / 2 < B]
    cortes = []
    for w1, w2 in zip(ws, ws[1:]):
        g = w2["i"] - w1["f"]
        if g > gmax: cortes.append((w1["f"] + gmax / 2, w2["i"] - gmax / 2))
    a = A
    for c0, c1 in cortes:
        SEG.append((a, c0, v, tag, bi)); a = c1
    SEG.append((a, B, v, tag, bi))
INI, t0 = [], 0.0
for s in SEG:
    INI.append(t0); t0 += (s[1] - s[0]) / s[2]
D = t0
def saida(src):  # tempo de saída de um instante do original (num corte: início do trecho seguinte)
    for k, (a, b, v, *_ ) in enumerate(SEG):
        if a <= src < b: return INI[k] + (src - a) / v
        if src < a: return INI[k]
    return D
pals = []
for k, (a, b, v, *_ ) in enumerate(SEG):
    for w in pal:
        m = (w["i"] + w["f"]) / 2
        if a <= m < b:
            pals.append({"p": w["p"], "i": INI[k] + (max(w["i"], a) - a) / v, "f": INI[k] + (min(w["f"], b) - a) / v})
COMENTA = next(w["i"] for w in pals if w["p"].lower().startswith("comenta"))
CTA0 = saida(57.7)

# ---------------- zoom por bloco (contínuo no tempo de saída do bloco) ----------------
def b_ini(bi): return min(INI[k] for k, s in enumerate(SEG) if s[4] == bi)
def b_fim(bi): return max(INI[k] + (s[1] - s[0]) / s[2] for k, s in enumerate(SEG) if s[4] == bi)
ZOOM = {  # tag: (z0, z1, origem x, origem y)
    "abertura": (1.0, 1.06, 540, 960), "peso": (1.0, 1.08, 700, 300), "completa": (1.0, 1.05, 540, 960),
    "explica": (1.15, 1.22, 500, 0), "carga": (1.37, 1.41, 400, 1920), "cta": None,
}
def zoom_expr(k):
    a, b, v, tag, bi = SEG[k]; T0 = INI[k]  # t do filtro = tempo desde o início do segmento
    if tag == "cta":
        tt = f"(t+{T0:.4f})"
        z = (f"(1+0.12*clip(({tt}-{CTA0:.4f})/({COMENTA:.4f}-{CTA0:.4f}),0,1)"
             f"+0.08*clip(({tt}-{COMENTA:.4f})/0.25,0,1)+0.04*clip(({tt}-{COMENTA:.4f})/({D:.4f}-{COMENTA:.4f}),0,1))")
        return z, 520, 0
    z0, z1, ox, oy = ZOOM[tag]
    if tag == "explica":  # os dois trechos da explicação são um bloco só de zoom
        i0 = min(INI[j] for j, s in enumerate(SEG) if s[3] == tag); i1 = max(INI[j] + (s[1]-s[0])/s[2] for j, s in enumerate(SEG) if s[3] == tag)
    else: i0, i1 = b_ini(bi), b_fim(bi)
    return f"({z0}+({z1}-{z0})*clip((t+{T0 - i0:.4f})/{i1 - i0:.4f},0,1))", ox, oy

# ---------------- textos ----------------
ANTON = O + "/Anton.woff"
BRANCO, AMARELO, PRETO = (255, 255, 255, 255), (255, 212, 0, 255), (0, 0, 0, 255)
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

F_LEG = fonte(88)
leg = [w for w in pals if w["i"] < COMENTA - 0.01]
grupos, cur = [], []
for w in leg:
    if cur and (len(cur) >= 3 or w["i"] - cur[-1]["f"] > 0.3 or re.search(r"[,.?!]$", cur[-1]["p"])):
        grupos.append(cur); cur = []
    cur.append(w)
grupos.append(cur)
for g in grupos:
    for w in g: w["img"] = palavra_img(re.sub(r"[,.]$", "", w["p"]).upper(), F_LEG, BRANCO, 4)
def legenda(fr, t):
    for gi, g in enumerate(grupos):
        ini = g[0]["i"]; prox = grupos[gi + 1][0]["i"] if gi + 1 < len(grupos) else COMENTA
        fim = min(prox, g[-1]["f"] + 0.6, COMENTA)
        if not (ini - 0.05 <= t < fim): continue
        cy = 1560 if ini >= CTA0 - 0.05 else 960
        lado = -1 if gi % 2 == 0 else 1
        ent = ease((t - ini + 0.05) / 0.18); sai = min(max((fim - t) / 0.08, 0), 1)
        esc = []
        for w in g:
            if t >= w["i"] - 0.04:
                sc = 1.35 - 0.35 * ease_back((t - w["i"] + 0.04) / 0.14)
                if w["i"] - 0.04 <= t < w["f"] + 0.05: sc *= 1.08
            else: sc = None
            esc.append(sc)
        larg = [(w["img"].width - 24) * (sc or 1) for w, sc in zip(g, esc)]
        x = (1080 - sum(larg) - 22 * (len(g) - 1)) / 2 + lado * 70 * (1 - ent)
        for w, sc, lw in zip(g, esc, larg):
            if sc:
                im = w["img"].resize((max(1, int(w["img"].width * sc)), max(1, int(w["img"].height * sc))), Image.LANCZOS)
                a2 = min(sai, 0.25 + 0.75 * ent)
                if a2 < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * a2)))
                fr.alpha_composite(im, (int(x + lw / 2 - im.width / 2), int(cy - im.height / 2)))
            x += lw + 22
def bloco(l1, l2, s1=100, s2=100):
    imgs = [palavra_img(l1, fonte(s1), BRANCO, 7), palavra_img(l2, fonte(s2), AMARELO, 7)]
    W = max(i.width for i in imgs); H = sum(i.height for i in imgs) - 30
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = 0
    for i in imgs: out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height - 30
    if out.width > 980: out = out.resize((980, int(out.height * 980 / out.width)), Image.LANCZOS)
    return out.rotate(2, resample=Image.BICUBIC, expand=True)
GRANDES = [  # (ini, fim, imagem, lado, centro y)
    (0.0, saida(4.6), bloco("LEG PRESS", "MUITO PESADO"), -1, 230),
    (saida(4.6), saida(8.23), bloco("AMPLITUDE", "CURTA"), 1, 230),
    (saida(10.8), saida(12.35), bloco("TIRO", "PESO", 110, 130), -1, 230),
    (saida(12.35), saida(16.75), bloco("TREINAR MÚSCULO,", "NÃO EGO"), 1, 230),
    (saida(17.2), saida(28.95), bloco("AMPLITUDE", "COMPLETA"), -1, 230),
    (saida(28.95), saida(33.85), bloco("AMPLITUDE PRIMEIRO,", "CARGA DEPOIS", 88, 88), 1, 150),
    (saida(45.2), saida(56.95), bloco("CARGA CERTA,", "PERTO DA FALHA"), -1, 230),
    (saida(58.9), COMENTA, bloco("40 MINUTOS", "POR DIA"), 1, 200),
    (COMENTA, D + 1, bloco("COMENTA", "MÉTODO", 100, 170), 0, 190),
]
def grandes(fr, t):
    for ini, fim, im, lado, cy in GRANDES:
        if not (ini <= t < fim): continue
        p = (t - ini) / 0.32
        s = (0.55 + 0.45 * ease_back(p)) if lado == 0 else (0.85 + 0.15 * ease_back(p))
        s *= 1 + 0.012 * math.sin((t - ini) * 5)
        dx = lado * 260 * (1 - ease(p)); sai = min(max((fim - t) / 0.15, 0), 1)
        im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        a = min(ease(p * 1.6), sai)
        if a < 1: im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(im2, (int(540 - im2.width / 2 + dx), int(cy - im2.height / 2)))

if "--so-mapa" not in sys.argv:
    n = int(round(D * FPS))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1080x1920", "-r", str(FPS),
                            "-i", "-", "-c:v", "qtrle", O + "/textos.mov"], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); legenda(fr, t); grandes(fr, t)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()

    # ---------------- áudio da voz: cortes + velocidade + redução de ruído ----------------
    fa = []
    for k, (a, b, v, *_ ) in enumerate(SEG):
        at = f",atempo={v}" if v != 1 else ""
        fa.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS{at},aresample={SR}[a{k}]")
    fa.append("".join(f"[a{k}]" for k in range(len(SEG))) + f"concat=n={len(SEG)}:v=0:a=1,pan=mono|c0=0.5*c0+0.5*c1,"
              "highpass=f=85,afftdn=nr=14:nf=-38:tn=1,lowpass=f=11000[voz]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", F, "-filter_complex", ";".join(fa), "-map", "[voz]",
                    "-c:a", "pcm_s16le", O + "/voz_bruta.wav"], check=True)
    with wave.open(O + "/voz_bruta.wav") as wv:
        x = np.frombuffer(wv.readframes(wv.getnframes()), "<i2").astype(np.float64) / 32768
    N = len(x); tt = np.arange(N) / SR
    # frases (no tempo de saída) para nivelar a voz do começo ao fim
    fr_, cur = [], [pals[0]]
    for w in pals[1:]:
        if w["i"] - cur[-1]["f"] > 0.25: fr_.append(cur); cur = [w]
        else: cur.append(w)
    fr_.append(cur)
    fala = np.zeros(N, bool)
    for w in pals: fala[int(max(w["i"] - 0.02, 0) * SR):int((w["f"] + 0.02) * SR)] = True
    ganho = np.ones(N); alvo = None; gs = []
    for f in fr_:
        i0, i1 = int(f[0]["i"] * SR), int(f[-1]["f"] * SR)
        seg = x[i0:i1][fala[i0:i1]]
        gs.append(np.sqrt(np.mean(seg ** 2)) + 1e-9)
    alvo = np.median(gs)
    for f, r in zip(fr_, gs):
        g = np.clip(alvo / r, 10 ** (-6 / 20), 10 ** (9 / 20))
        ganho[int((f[0]["i"] - 0.15) * SR):int((f[-1]["f"] + 0.25) * SR)] = g
    # portão: ambiente quase em silêncio quando não falo (-28 dB), rampas suaves
    porta = np.full(N, 10 ** (-28 / 20))
    for w in pals: porta[int(max(w["i"] - 0.1, 0) * SR):int((w["f"] + 0.14) * SR)] = 1.0
    k = int(0.06 * SR); ker = np.ones(k) / k
    env = np.convolve(ganho * porta, ker, "same")
    y = x * env
    with wave.open(O + "/voz.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR)
        wv.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())

    # ---------------- vídeo + mix final ----------------
    M = "scale=out_color_matrix=bt709:out_range=tv"
    fc, cv = [], []
    for k, (a, b, v, *_ ) in enumerate(SEG):
        Z, ox, oy = zoom_expr(k)
        fc.append(f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{v},"
                  f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame:flags=lanczos,"
                  f"crop=1080:1920:'{ox}*(iw/1080-1)':'{oy}*(ih/1920-1)',fps=30,setsar=1[v{k}]")
        cv.append(f"[v{k}]")
    fc.append("".join(cv) + f"concat=n={len(SEG)}:v=1:a=0[vc]")
    fc.append(f"[1:v]{M},format=yuva420p[tx]")
    fc.append("[vc][tx]overlay=0:0:shortest=1,format=yuv420p[out]")
    SONS = [(b_ini(1) - 0.05, "whoosh.wav", 0.12), (b_ini(2) - 0.05, "whoosh.wav", 0.12), (b_ini(5) - 0.05, "whoosh.wav", 0.12),
            (CTA0 - 0.05, "whoosh.wav", 0.12), (COMENTA - 0.03, "thump.wav", 0.2)]
    inp = ["-i", F, "-i", O + "/textos.mov", "-i", O + "/voz.wav", "-stream_loop", "-1", "-i", O + "/musica.wav"]
    fc.append("[2:a]loudnorm=I=-15:TP=-1.5:LRA=7,aresample=44100,aformat=channel_layouts=stereo,asplit=2[vz][sc]")
    fc.append(f"[3:a]atrim=0:{D:.3f},lowpass=f=4500,volume=0.1,afade=t=out:st={D - 1.5:.3f}:d=1.5[mu0]")
    fc.append("[mu0][sc]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=350[mu]")
    for j, (t, f, vol) in enumerate(SONS):
        inp += ["-i", f"{SFX}/{f}"]
        fc.append(f"[{4 + j}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={int(t * 1000)}:all=1[s{j}]")
    fc.append("[vz][mu]" + "".join(f"[s{j}]" for j in range(len(SONS))) + f"amix=inputs={2 + len(SONS)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[out]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "4300k", "-bufsize", "8600k", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{D:.3f}", SAIDA]
    subprocess.run(cmd, check=True)
json.dump({"SEG": SEG, "INI": INI, "D": D, "COMENTA": COMENTA, "CTA0": CTA0}, open(O + "/mapa.json", "w"))
print("ok", round(D, 2), "s,", len(SEG), "segmentos,", len(grupos), "legendas")
