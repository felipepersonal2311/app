# Recorte da pessoa (Robust Video Matting, ONNX, CPU). Saída: alfa em vídeo cinza sem perdas (ffv1), 30 fps.
import subprocess, sys, numpy as np, onnxruntime as ort
SRC, OUT = sys.argv[1], sys.argv[2]
W, H = 720, 1280
sess = ort.InferenceSession(sys.argv[3], providers=["CPUExecutionProvider"])
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "ffv1", OUT], stdin=subprocess.PIPE)
rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
dr = np.array([0.4], np.float32); n = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    x = np.frombuffer(b, np.uint8).reshape(H, W, 3).transpose(2, 0, 1)[None].astype(np.float32) / 255
    fgr, pha, *rec = sess.run(None, {"src": x, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": dr})
    enc.stdin.write((pha[0, 0] * 255).clip(0, 255).astype(np.uint8).tobytes()); n += 1
    if n % 300 == 0: print(n, flush=True)
enc.stdin.close(); enc.wait(); print("ok", n)
