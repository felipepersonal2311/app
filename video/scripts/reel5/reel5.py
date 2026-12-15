# Reel 5 — só cortes + zoom (HDR HLG preservado, sem conversão de cor)
import json, subprocess, sys
F, SAIDA = sys.argv[1], sys.argv[2]
ROSTO = (530, 470)  # ponto fixo do zoom
A, M, C = 1.3, 1.6, 1.95  # aberto, médio, fechado
# (ini, fim, zoom0, zoom1, fala) — última tomada de cada fala repetida
SEG = [
    (4.04, 6.70, C, C + 0.08, "Cinco erros que sabotam o emagrecimento"),
    (13.16, 17.12, A, A + 0.04, "Erro 1. Treinar uma hora e meia, duas horas, sem método."),
    (18.98, 21.00, C, C + 0.04, "O tempo na academia não é resultado."),
    (23.82, 25.12, M, M + 0.03, "Erro 2."),
    (30.94, 34.80, A, A + 0.04, "Carga muito leve, a última repetição sempre saindo igual à primeira."),
    (41.54, 43.32, M, M + 0.03, "Erro número 3"),
    (57.62, 59.98, A, A + 0.04, "Carga muito alta com movimento curto."),
    (66.20, 71.12, M, M + 0.04, "Erro número 4, trocar de exercício, trocar tudo, toda semana,"),
    (72.96, 76.55, A, A + 0.04, "sem respeitar a progressão de carga, a progressão do treino."),
    (77.78, 80.50, C, C + 0.05, "Você não troca de treino, você progride o treino."),
    (83.88, 85.32, M, M + 0.03, "Erro número 5,"),
    (87.14, 88.62, A, A + 0.03, "falta de consistência."),
    (108.80, 111.86, C, C + 0.05, "Treinar bem uma semana e sumir na outra, falta demais."),
    (136.50, 136.90, A, A + 0.01, "E pra"),
    (140.24, 142.36, A + 0.01, A + 0.08, "definir abdômen, pernas"),
    (142.96, 147.72, None, None, "e glúteos, comente método que eu te mando direct como funciona."),
]
COMENTE = 145.08
AUD = SAIDA + ".wav"
fa = []
for k, (a, b, *_ ) in enumerate(SEG):
    fa.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={b - a - 0.03:.3f}:d=0.03[a{k}]")
fa.append("".join(f"[a{k}]" for k in range(len(SEG))) + f"concat=n={len(SEG)}:v=0:a=1[ac]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", F, "-filter_complex", ";".join(fa), "-map", "[ac]", "-c:a", "pcm_s16le", AUD], check=True)
t0 = 0; INI = []
for a, b, *_ in SEG: INI.append(t0); t0 += b - a
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", "1080x1920", "-r", "30", "-i", "-",
       "-i", AUD, "-map", "0:v", "-map", "1:a",
       "-c:v", "libx265", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1",
       "-x265-params", "colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:range=limited:log-level=error:pools=4",
       "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-color_range", "tv",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", SAIDA], stdin=subprocess.PIPE)
for k, (a, b, z0, z1, _) in enumerate(SEG):
    d = b - a
    if z0 is None:  # CTA: aproxima aos poucos e "soco" no "comente método"
        tc = COMENTE - a
        Z = f"(1.38+0.22*clip(t/{tc:.3f},0,1)+0.35*clip((t-{tc:.3f})/0.2,0,1)+0.05*clip((t-{tc:.3f})/{d - tc:.3f},0,1))"
    else:
        Z = f"({z0}+({z1}-{z0})*clip(t/{d:.3f},0,1))"
    ox, oy = ROSTO
    nfr = round((INI[k] + d) * 30) - round(INI[k] * 30)
    Zt = Z.replace("t", "(on/30)")
    vf = (f"setpts=PTS-STARTPTS,fps=30,scale=2160:3840:flags=lanczos,"
          f"zoompan=z='{Zt}':x='{2*ox}-{2*ox}/zoom':y='{2*oy}-{2*oy}/zoom':d=1:s=1080x1920:fps=30,format=yuv420p10le")
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-i", F, "-t", f"{d}", "-an", "-vf", vf,
                        "-frames:v", str(nfr), "-f", "rawvideo", "-"], stdout=subprocess.PIPE, check=True)
    enc.stdin.write(r.stdout)
    print(k, nfr, len(r.stdout) // (1080 * 1920 * 3), flush=True)
enc.stdin.close(); enc.wait()
json.dump({"SEG": SEG, "INI": INI, "D": t0}, open(SAIDA + ".json", "w"), ensure_ascii=False)
print("ok", round(t0, 2), "s,", len(SEG), "cortes")
