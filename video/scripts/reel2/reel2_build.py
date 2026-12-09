import json, subprocess, sys
O, F, SAIDA = sys.argv[1], sys.argv[2], sys.argv[3]
D = 25.076; T1, T2 = 7.3, 17.83
caps = json.load(open(O + "/caps.json"))
M = "scale=out_color_matrix=bt709:out_range=tv"  # RGB -> YUV com a mesma matriz do vídeo (sem mexer no vídeo)
inp = ["-i", F, "-loop", "1", "-framerate", "30", "-t", str(D), "-i", O + "/foto_960.png",
       "-loop", "1", "-framerate", "30", "-t", str(D), "-i", O + "/fundo.png"]
for c in caps:
    inp += ["-loop", "1", "-framerate", "30", "-t", str(D), "-i", c["png"]]
fc = [
    f"color=c=black:s=1080x1920:r=30:d={D},format=yuv420p[base]",
    # vídeo: só reduz para 30 fps, sem conversão de cor
    "[0:v]fps=30,setsar=1,split=2[va][vc]",
    "[va]crop=1080:960:0:470[baixo]",
    f"[vc]scale=w='1080*(1+0.25*clip((t-{T2})/({D}-{T2}),0,1))':h='1920*(1+0.25*clip((t-{T2})/({D}-{T2}),0,1))':eval=frame:flags=lanczos,"
    "crop=1080:1920:'375*(iw/1080-1)':'1000*(ih/1920-1)'[cheio]",
    f"[1:v]split=2[f1][f2]",
    f"[f1]{M},format=yuv420p[fotoA]",
    f"[f2]scale=w='1080*(1+0.08*clip((t-{T1})/({T2}-{T1}),0,1))':h='960*(1+0.08*clip((t-{T1})/({T2}-{T1}),0,1))':eval=frame:flags=lanczos,"
    f"crop=1080:960:'(iw-1080)/2':'(ih-960)/2',{M},format=yuv420p[fotoB]",
    f"[2:v]{M},format=yuv420p[fundo]",
    f"[base][fotoA]overlay=0:0:enable='lt(t,{T1})'[s1]",
    f"[s1][baixo]overlay=0:960:enable='lt(t,{T1})'[s2]",
    f"[s2]drawbox=x=0:y=957:w=1080:h=6:color=white@0.9:t=fill:enable='lt(t,{T1})'[s3]",
    f"[s3][fundo]overlay=0:0:enable='between(t,{T1},{T2})'[s4]",
    f"[s4][fotoB]overlay=0:120:enable='between(t,{T1},{T2})'[s5]",
    f"[s5][cheio]overlay=0:0:enable='gte(t,{T2})'[s6]",
]
last = "s6"
for i, c in enumerate(caps):
    cy = 960 if c["a"] < T1 else (1200 if c["a"] < T2 else 1480)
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
