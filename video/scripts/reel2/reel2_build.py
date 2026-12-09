import json, subprocess, sys
O, F, SAIDA = sys.argv[1], sys.argv[2], sys.argv[3]
D = 25.076; T1, T2 = 7.3, 17.83
caps = json.load(open(O + "/caps.json"))
M = "scale=out_color_matrix=bt709:out_range=tv"  # RGB -> YUV com a mesma matriz do vídeo (sem mexer no vídeo)
inp = ["-i", F, "-i", O + "/topo.mov", "-loop", "1", "-framerate", "30", "-t", str(D), "-i", O + "/mascara.png"]
for c in caps:
    inp += ["-loop", "1", "-framerate", "30", "-t", str(D), "-i", c["png"]]
fc = [
    f"color=c=black:s=1080x1920:r=30:d={D},format=yuv420p[base]",
    # vídeo: só reduz para 30 fps, sem conversão de cor
    "[0:v]fps=30,setsar=1,split=2[va][vc]",
    "[va]crop=1080:1020:0:410[baixo]",
    f"[vc]scale=w='1080*(1+0.25*clip((t-{T2})/({D}-{T2}),0,1))':h='1920*(1+0.25*clip((t-{T2})/({D}-{T2}),0,1))':eval=frame:flags=lanczos,"
    "crop=1080:1920:'375*(iw/1080-1)':'1000*(ih/1920-1)'[cheio]",
    # degradê: a parte de cima some suavemente por cima do vídeo (sem linha)
    "[2:v]format=gray[mask]",
    f"[1:v]{M},format=yuv420p[topo0]",
    "[topo0][mask]alphamerge,format=yuva420p[topo]",
    f"[base][baixo]overlay=0:900:enable='lt(t,{T2})'[s1]",
    f"[s1][topo]overlay=0:0:shortest=0:enable='lt(t,{T2})'[s5]",
    f"[s5][cheio]overlay=0:0:enable='gte(t,{T2})'[s6]",
]
last = "s6"
for i, c in enumerate(caps):
    cy = 960 if c["a"] < T2 else 1480
    x, y = (1080 - c["w"]) // 2, int(cy - c["h"] / 2)
    fc.append(f"[{i+3}:v]{M},format=yuva420p[c{i}]")
    fc.append(f"[{last}][c{i}]overlay={x}:{y}:enable='between(t,{c['a']},{c['b']-0.001})'[o{i}]")
    last = f"o{i}"
fc.append(f"[{last}]format=yuv420p[out]")
cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[out]", "-map", "0:a",
       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
       "-c:a", "copy", "-movflags", "+faststart", "-t", str(D), SAIDA]
subprocess.run(cmd, check=True)
