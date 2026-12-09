import subprocess, sys
O, F, SAIDA, SFX = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
D = 25.076; T2 = 17.83; COMENTA = 22.23
M = "scale=out_color_matrix=bt709:out_range=tv"  # RGB -> YUV com a mesma matriz do vídeo (o vídeo não é convertido)

# zoom do painel de baixo: muda a cada frase (corte rápido de 0,15 s)
PASSOS = [(2.79, 1.08), (4.63, 1.0), (7.47, 1.07), (9.35, 1.0), (10.65, 1.08), (12.63, 1.0), (14.33, 1.07), (16.13, 1.0)]
def degraus(passos, base=1.0):
    expr, ant = f"{base}", base
    for t, z in passos:
        expr += f"+({z - ant})*clip((t-{t})/0.15,0,1)"; ant = z
    return expr
zb = degraus(PASSOS)
# CTA: zoom gradual + "soco" extra em "comenta método"
zc = f"(1+0.18*clip((t-{T2})/({COMENTA}-{T2}),0,1)+0.12*clip((t-{COMENTA})/0.2,0,1)+0.04*clip((t-{COMENTA})/({D}-{COMENTA}),0,1))"

inp = ["-i", F, "-i", O + "/topo.mov", "-loop", "1", "-framerate", "30", "-t", str(D), "-i", O + "/mascara.png",
       "-i", O + "/textos.mov"]
SONS = [(0.9, "pop.wav", 0.18), (7.25, "whoosh.wav", 0.22), (9.3, "pop.wav", 0.18), (16.08, "whoosh.wav", 0.22),
        (17.78, "whoosh.wav", 0.2), (22.2, "thump.wav", 0.3)]
for _, f, _ in SONS:
    inp += ["-i", f"{SFX}/{f}"]
fc = [
    f"color=c=black:s=1080x1920:r=30:d={D},format=yuv420p[base]",
    "[0:v]fps=30,setsar=1,split=2[va][vc]",
    # painel de baixo: ponto fixo no rosto (375, 900); mostra a faixa y 410..1430 do original
    f"[va]scale=w='1080*({zb})':h='1920*({zb})':eval=frame:flags=lanczos,"
    "crop=1080:1320:'375*(iw/1080-1)':'900*(ih/1920)-790'[baixo]",
    f"[vc]scale=w='1080*{zc}':h='1920*{zc}':eval=frame:flags=lanczos,"
    "crop=1080:1920:'375*(iw/1080-1)':'1000*(ih/1920-1)'[cheio]",
    "[2:v]format=gray[mask]",
    f"[1:v]{M},format=yuv420p[topo0]",
    "[topo0][mask]alphamerge,format=yuva420p[topo]",
    f"[3:v]{M},format=yuva420p[txt]",
    f"[base][baixo]overlay=0:600:enable='lt(t,{T2})'[s1]",
    f"[s1][topo]overlay=0:0:enable='lt(t,{T2})'[s2]",
    f"[s2][cheio]overlay=0:0:enable='gte(t,{T2})'[s3]",
    "[s3][txt]overlay=0:0,format=yuv420p[out]",
]
mix = ["[0:a]aresample=44100[voz]"]
for i, (t, _, vol) in enumerate(SONS):
    mix.append(f"[{4 + i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={vol},adelay={int(t * 1000)}:all=1[sx{i}]")
mix.append("[voz]" + "".join(f"[sx{i}]" for i in range(len(SONS))) + f"amix=inputs={1 + len(SONS)}:duration=first:normalize=0[aout]")
cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc + mix), "-map", "[out]", "-map", "[aout]",
       "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(D), SAIDA]
subprocess.run(cmd, check=True)
