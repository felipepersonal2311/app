import numpy as np
# sRGB (bt709) RGBA uint8 -> Y'CbCr bt2020nc HLG 10-bit limitado (branco SDR no nível de referência 75%)
M709_2020 = np.array([[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0114], [0.0164, 0.0880, 0.8956]], np.float32)
A, B, C = 0.17883277, 0.28466892, 0.55991073
ESCALA = 0.2647  # E de cena que dá 75% no HLG
def srgb_lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def hlg_oetf(e):
    e = np.clip(e, 0, 1)
    return np.where(e <= 1 / 12, np.sqrt(3 * e), A * np.log(np.maximum(12 * e - B, 1e-6)) + C)
def rgba_para_yuva10(rgba):
    rgb = rgba[..., :3].astype(np.float32) / 255
    lin = srgb_lin(rgb) @ M709_2020.T
    p = hlg_oetf(lin * ESCALA)
    y = 0.2627 * p[..., 0] + 0.6780 * p[..., 1] + 0.0593 * p[..., 2]
    cb = (p[..., 2] - y) / 1.8814; cr = (p[..., 0] - y) / 1.4746
    Y = np.round(64 + 876 * y); Cb = np.round(512 + 896 * cb); Cr = np.round(512 + 896 * cr)
    Aa = np.round(rgba[..., 3].astype(np.float32) * 1023 / 255)
    return np.stack([Y, Cb, Cr, Aa]).clip(0, 1023).astype("<u2")
if __name__ == "__main__":
    t = np.array([[[255, 255, 255, 255], [255, 212, 0, 255], [0, 0, 0, 255]]], np.uint8)
    print(rgba_para_yuva10(t)[:, 0, :].T)
