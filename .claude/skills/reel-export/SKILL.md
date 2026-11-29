---
name: reel-export
description: Final polish and export of a vertical video for TikTok, Instagram Reels, YouTube Shorts and WhatsApp Status - loudness levelled to -14 LUFS, a light colour and sharpness pop, the right size and bitrate per app, and WhatsApp Status split into parts of up to 60 seconds. Use as the last step of an edit, or when someone asks to export, compress, make it ready for TikTok/Instagram/WhatsApp, or says the file is too big to download.
---

# Export for TikTok, Reels and WhatsApp Status

`python3 scripts/export.py <video> [--words <words.json>] [--targets tiktok,whatsapp] [--look pop|none] [--outdir <dir>]`

| File | For | Size and quality |
|---|---|---|
| `<name>_tiktok.mp4` | TikTok, Instagram Reels, YouTube Shorts, Facebook | 1080x1920, H.264 High, CRF 20 (max 12 Mbps), AAC 192k, faststart |
| `<name>_whatsapp.mp4` or `_wa1.mp4`, `_wa2.mp4` ... | WhatsApp Status | 720x1280, up to 3 Mbps, AAC 128k; each part 60s or shorter, split in a pause between words when `--words` is given |

- **Loudness:** two-pass loudnorm to -14 LUFS with a -1 dBTP ceiling, which is what these apps play at. Quiet phone audio comes up and nothing clips.
- **`--look pop`** (default) adds a little contrast, saturation and sharpening. Use `none` if the video is already graded or has strong effects.
- **Not 9:16?** The video goes onto a blurred copy of itself, so nothing is cropped.
- **Sending files:** send the person the `_tiktok` file for TikTok and Instagram, and the `_wa` parts in order for Status. Large files can fail to download in the app, and the `_whatsapp` files are always small.
