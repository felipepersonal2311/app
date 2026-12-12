import json, math, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, sys.argv[4]); from hlg import rgba_para_yuva10
O, F, SAIDA, SFX = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[5]
FPS = 30
pal = json.load(open(O + "/palavras.json"))
CORR = {"câmera": "Kamila", "camila": "Kamila"}
for w in pal:
    base = re.sub(r"[^\wà-ú]", "", w["p"].lower())
    if base in CORR: w["p"] = CORR[base] + re.sub(r"[\wà-ú]", "", w["p"])

# ---------------- segmentos (src_ini, src_fim, velocidade, zoom0, zoom1, origem) ----------------
PERNAS = (700, 1300); ELE = (740, 0); ELE_CTA = (900, 0)
SEG = [
    (32.3, 35.22, 1.0, 1.18, 1.26, PERNAS, "gancho"),  # só a última (falha), ~2,9 s
    (0.0, 5.6, 1.0, 1.0, 1.06, PERNAS, "primeira"),
    (28.9, 37.2, 1.0, 1.06, 1.16, PERNAS, "ultima"),
]
CORTES = [(48.6, 64.2), (66.4, 66.95)]  # meio: fica só "Chega perto da falha, já muda o treino todo"
CTA_SRC = 79.26  # "E pra ter perna, barriga e glúteo…"
fora = lambda t: any(a <= t < b for a, b in CORTES)
fala = [w for w in pal if w["i"] >= 37.45 and not fora(w["i"])]
runs, cur = [], [fala[0]]
for w in fala[1:]:
    corte = any(cur[-1]["f"] <= a <= w["i"] for a, b in CORTES)
    if (w["i"] - cur[-1]["f"] > 0.25 or corte) and not (w["i"] >= CTA_SRC - 0.01 and cur[0]["i"] >= CTA_SRC - 0.01):
        runs.append(cur); cur = [w]
    else: cur.append(w)
runs.append(cur)
NIVEIS = [1.12, 1.3, 1.18, 1.36]
for k, r in enumerate(runs):
    a = max(r[0]["i"] - 0.08, 37.3); b = r[-1]["f"] + 0.12
    if k + 1 < len(runs): b = min(b, runs[k + 1][0]["i"] - 0.08)
    else: b = 86.7
    if r[0]["i"] >= CTA_SRC - 0.01:
        SEG.append((a, b, 1.1, None, None, ELE_CTA, "cta"))
    else:
        z = NIVEIS[k % len(NIVEIS)]
        SEG.append((a, b, 1.1, z, z + 0.03, ELE, "fala"))
# CTA: um trecho só; zoom gradual 1.15 -> 1.55 até "comenta" e segura
COM_SRC = next(w["i"] for w in pal if w["p"].lower().startswith("comenta"))
k_cta = [i for i, s in enumerate(SEG) if s[6] == "cta"]; assert len(k_cta) == 1
a, b, v, _, _, o, tag = SEG[k_cta[0]]
SEG[k_cta[0]] = (a, b, v, 1.15, 1.55, o, tag); RAMPA = {k_cta[0]: (COM_SRC - a) / v}

# tempo de saída de cada segmento
t0 = 0; INI = []
for s in SEG:
    INI.append(t0); t0 += (s[1] - s[0]) / s[2]
D = t0
def para_saida(k, src): return INI[k] + (src - SEG[k][0]) / SEG[k][2]

# palavras no tempo de saída (cada segmento leva as suas)
pals = []
for k, s in enumerate(SEG):
    for w in pal:
        m = (w["i"] + w["f"]) / 2
        if s[0] <= m < s[1]:
            pals.append({"p": w["p"], "i": para_saida(k, max(w["i"], s[0])), "f": para_saida(k, min(w["f"], s[1])), "src": w["i"]})
COMENTA = next(w["i"] for w in pals if w["p"].lower().startswith("comenta"))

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

# legendas: frases curtas pelo sentido (pontuação, pausa ou 3 palavras); "comenta…" vira texto grande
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
                fr.alpha_composite(im, (int(x + lw / 2 - im.width / 2), int(960 - im.height / 2)))
            x += lw + 22

def bloco(linhas):
    imgs = []
    for l in linhas:
        ps = [palavra_img(tx, fonte(sz), cor, 7) for tx, cor, sz in l]
        w = sum(p.width for p in ps) - 10 * (len(ps) - 1); h = max(p.height for p in ps)
        li = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
        for p in ps: li.alpha_composite(p, (x, h - p.height)); x += p.width - 10
        imgs.append(li)
    W = max(i.width for i in imgs); H = sum(i.height for i in imgs) - 30 * (len(imgs) - 1)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); y = 0
    for i in imgs: out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height - 30
    if out.width > 980:
        out = out.resize((980, int(out.height * 980 / out.width)), Image.LANCZOS)
    return out.rotate(2, resample=Image.BICUBIC, expand=True)

def src_para_saida(src):  # primeira ocorrência na fala (segmentos "fala"/"cta")
    for k, s in enumerate(SEG):
        if s[6] in ("fala", "cta") and s[0] - 0.2 <= src < s[1] + 0.2: return para_saida(k, max(src, s[0]))
    raise ValueError(src)
k_ult = [k for k, s in enumerate(SEG) if s[6] == "ultima"][0]
GRANDES = [
    (0.0, INI[1], bloco([[("ÚLTIMA REPETIÇÃO", BRANCO, 112)], [("IGUAL À PRIMEIRA?", AMARELO, 112)]]), -1),
    (INI[1], INI[2], bloco([[("PRIMEIRA REPETIÇÃO:", BRANCO, 96)], [("RÁPIDA E COM CONTROLE", AMARELO, 96)]]), 1),
    (INI[2], src_para_saida(41.6), bloco([[("ÚLTIMA REPETIÇÃO:", BRANCO, 96)], [("LENTA, PERTO DA FALHA", AMARELO, 96)]]), -1),
    (src_para_saida(69.7), src_para_saida(73.6), bloco([[("CARGA CERTA,", BRANCO, 110)], [("PERTO DA FALHA", AMARELO, 110)]]), 1),
    (COMENTA, D + 1, bloco([[("COMENTA", BRANCO, 116)], [("MÉTODO", AMARELO, 200)]]), 0),
]
def grandes(fr, t):
    for ini, fim, im, lado in GRANDES:
        if not (ini <= t < fim): continue
        p = (t - ini) / 0.32
        s = (0.55 + 0.45 * ease_back(p)) if lado == 0 else (0.85 + 0.15 * ease_back(p))
        s *= 1 + 0.012 * math.sin((t - ini) * 5)
        dx = lado * 260 * (1 - ease(p)); sai = min(max((fim - t) / 0.15, 0), 1)
        im2 = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        a = min(ease(p * 1.6), sai)
        if a < 1: im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
        cy = 290 if lado == 0 else 330
        fr.alpha_composite(im2, (int(540 - im2.width / 2 + dx), int(cy - im2.height / 2)))

# ---------------- camada de textos em HLG 10 bits (yuva444p10le) ----------------
n = int(round(D * FPS))
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuva444p10le", "-s", "1080x1920", "-r", str(FPS),
                        "-i", "-", "-c:v", "ffv1", O + "/textos.mkv"], stdin=subprocess.PIPE)
vazio = rgba_para_yuva10(np.zeros((1920, 1080, 4), np.uint8)).tobytes()
for i in range(n):
    t = i / FPS
    fr = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); legenda(fr, t); grandes(fr, t)
    arr = np.asarray(fr)
    if arr[..., 3].any():
        ys, xs = np.nonzero(arr[..., 3]); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        full = np.frombuffer(vazio, "<u2").reshape(4, 1920, 1080).copy()
        full[:, y0:y1, x0:x1] = rgba_para_yuva10(arr[y0:y1, x0:x1])
        enc.stdin.write(full.tobytes())
    else:
        enc.stdin.write(vazio)
enc.stdin.close(); enc.wait()

# ---------------- montagem (sem conversão de cor: tudo em YUV 10 bits HLG/bt2020) ----------------
fc, cv, ca = [], [], []
for k, (a, b, v, z0, z1, (ox, oy), tag) in enumerate(SEG):
    d = (b - a) / v
    Z = f"({z0}+({z1}-{z0})*min(t/{RAMPA.get(k, d):.4f},1))"
    fc.append(f"[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{v},"
              f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame:flags=lanczos,"
              f"crop=1080:1920:'{ox}*(iw/1080-1)':'{oy}*(ih/1920-1)',fps=30,setsar=1[v{k}]")
    at = f",atempo={v}" if v != 1 else ""
    fc.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS{at}[a{k}]")
    cv.append(f"[v{k}][a{k}]")
fc.append("".join(cv) + f"concat=n={len(SEG)}:v=1:a=1[vc][ac]")
fc.append("[1:v]format=yuva420p10le[tx]")
fc.append("[vc][tx]overlay=0:0:format=yuv420p10:shortest=1,format=yuv420p10le[out]")
SONS = [(INI[1] - 0.05, "whoosh.wav", 0.2), (INI[2] - 0.05, "whoosh.wav", 0.2), (INI[3] - 0.05, "whoosh.wav", 0.18),
        (GRANDES[3][0], "pop.wav", 0.16), (COMENTA - 0.03, "thump.wav", 0.28)]
inp = ["-i", F, "-i", O + "/textos.mkv"]
for j, (t, f, vol) in enumerate(SONS):
    inp += ["-i", f"{SFX}/{f}"]
    fc.append(f"[{2 + j}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={int(t * 1000)}:all=1[s{j}]")
fc.append("[ac]" + "".join(f"[s{j}]" for j in range(len(SONS))) + f"amix=inputs={1 + len(SONS)}:duration=first:normalize=0[aout]")
cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[out]", "-map", "[aout]",
       "-c:v", "libx265", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1",
       "-x265-params", "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:log-level=error",
       "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-color_range", "tv",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", SAIDA]
subprocess.run(cmd, check=True)
json.dump({"SEG": SEG, "INI": INI, "D": D}, open(O + "/mapa.json", "w"))
print("ok", round(D, 2), "s,", len(SEG), "segmentos,", len(grupos), "legendas")
for g in grupos: print(round(g[0]["i"], 2), " ".join(w["p"] for w in g))
