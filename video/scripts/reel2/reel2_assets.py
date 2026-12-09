import sys, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O, foto = sys.argv[1], sys.argv[2]
FONT = ImageFont.truetype(O + "/Montserrat-800.woff", 54)
AMARELO = (255, 212, 0, 255)

# Foto de lado: tira a margem branca da direita
im = Image.open(foto).convert("RGB")
im = im.crop((0, 0, 842, im.height))
w, h = im.size
s = 960 / h
cov = im.resize((round(w * s), 960), Image.LANCZOS)
x = (cov.width - 1080) // 2
cov.crop((x, 0, x + 1080, 960)).save(O + "/foto_960.png")
# fundo do meio: a própria foto bem escura e desfocada
bg = im.resize((round(w * 1920 / h), 1920), Image.LANCZOS)
x = (bg.width - 1080) // 2
bg = bg.crop((x, 0, x + 1080, 1920)).filter(ImageFilter.GaussianBlur(40))
bg = Image.eval(bg, lambda v: int(v * 0.28))
bg.save(O + "/fundo.png")

# Legendas (palavras faladas; só pontuação/grafia de transcrição ajustadas)
CAPS = [
    (0.37, 2.79, "Ela perdeu 10 kg de janeiro a setembro"),
    (2.79, 4.63, "e renovou comigo agora na Black,"),
    (4.63, 7.47, "contratando mais um ano de treinamento."),
    (7.47, 9.35, "Mas o ponto não é o peso,"),
    (9.35, 10.65, "é emagrecer sem ficar flácida"),
    (10.65, 12.63, "e sem perder perna e glúteo."),
    (12.63, 14.33, "Um treino bem prescrito, com método,"),
    (14.33, 16.13, "perto da falha e constância,"),
    (16.13, 17.83, "é isso que muda um corpo."),
    (17.83, 20.03, "Para ter barriga, pernas e glúteos definidos,"),
    (20.03, 22.23, "treinando apenas 40 minutos por dia,"),
    (22.23, 23.51, "comenta aqui *MÉTODO*"),
    (23.51, 25.08, "que eu te mando no direct como funciona."),
]
def tokens(t):
    out = []
    for i, part in enumerate(t.split("*")):
        for wd in part.split():
            out.append((wd, i % 2 == 1))
    return out
def linhas(toks, maxw=900):
    ls, cur = [], []
    for tk in toks:
        test = " ".join(w for w, _ in cur + [tk])
        if cur and FONT.getlength(test) > maxw:
            ls.append(cur); cur = [tk]
        else:
            cur.append(tk)
    ls.append(cur)
    if len(ls) == 2:  # equilibra as duas linhas
        allt = ls[0] + ls[1]; best = None
        for k in range(1, len(allt)):
            a, b = allt[:k], allt[k:]
            wa = FONT.getlength(" ".join(w for w, _ in a)); wb = FONT.getlength(" ".join(w for w, _ in b))
            if max(wa, wb) <= maxw and (best is None or abs(wa - wb) < best[0]): best = (abs(wa - wb), [a, b])
        ls = best[1]
    assert len(ls) <= 2, ls
    return ls
meta = []
for n, (a, b, t) in enumerate(CAPS):
    ls = linhas(tokens(t)); LH = 66; padx, pady = 30, 18
    wmax = max(FONT.getlength(" ".join(w for w, _ in l)) for l in ls)
    W, H = int(wmax + 2 * padx), int(LH * len(ls) + 2 * pady)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=22, fill=(0, 0, 0, 150))
    for li, l in enumerate(ls):
        lw = FONT.getlength(" ".join(w for w, _ in l)); x = (W - lw) / 2; y = pady + li * LH + 4
        for wi, (wd, dest) in enumerate(l):
            txt = wd + (" " if wi < len(l) - 1 else "")
            d.text((x, y), txt, font=FONT, fill=AMARELO if dest else (255, 255, 255, 255))
            x += FONT.getlength(txt)
    p = f"{O}/caps/c{n:02d}.png"; img.save(p)
    meta.append({"a": a, "b": b, "png": p, "w": W, "h": H, "texto": t})
json.dump(meta, open(O + "/caps.json", "w"), ensure_ascii=False, indent=1)
print(len(meta), "legendas")
