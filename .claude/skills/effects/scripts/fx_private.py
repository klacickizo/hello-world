# Extra effects for this repo, loaded by fx.py (it execs fx_private.py into its own namespace, so its helpers are in scope).

@effect('studio', 'studio look: you pop, the room goes soft, dim and calm, with a clean contrast grade and crisp detail')
def fx_studio(c, e):
    """Put it first in a plan, over the whole clip. Options:
    blur (0.010)   background blur, as a share of the frame width
    dim (0.72)     background brightness
    desat (0.65)   background colour (1 = unchanged)
    sharp (0.70)   detail boost on you
    warm (0.03)    warmth on skin tones; negative = cooler
    vig (0.35)     vignette strength"""
    img, W = c.img, c.W
    m = cv2.GaussianBlur(c.m, (0, 0), W * 0.003)
    m3 = m[..., None]
    # background: normalised blur of the room only, so you don't bleed into it as a halo
    s = max(1.0, float(e.o.get('blur', 0.010)) * W)
    inv = (1 - m3)
    bg = cv2.GaussianBlur(img * inv, (0, 0), s) / np.maximum(cv2.GaussianBlur(inv, (0, 0), s)[..., None], 1e-3)
    lum = (bg @ np.float32([0.299, 0.587, 0.114]))[..., None]
    bg = (lum + (bg - lum) * float(e.o.get('desat', 0.65))) * float(e.o.get('dim', 0.72))
    bg = bg + (1 - lum) * np.float32([-0.01, 0.0, 0.02])  # a hint of cool in the room's shadows
    # you: local contrast and detail, a soft S-curve, a little colour and warmth
    det = img + (img - cv2.GaussianBlur(img, (0, 0), 1.6)) * float(e.o.get('sharp', 0.70))
    det = det + (det - cv2.GaussianBlur(det, (0, 0), W * 0.012)) * 0.18
    l2 = (det @ np.float32([0.299, 0.587, 0.114]))[..., None]
    sub = l2 + (det - l2) * 1.12
    wv = float(e.o.get('warm', 0.03)); sub = sub * np.float32([1 + wv, 1.0, 1 - wv])
    sub = np.clip(sub, 0, 1); sub = sub + 0.16 * (sub - 0.5) * (1 - np.abs(2 * sub - 1))  # S-curve that leaves blacks and whites alone
    c.img = np.clip(bg * (1 - m3) + sub * m3, 0, 1)
    vignette(c, float(e.o.get('vig', 0.35)))
