#!/usr/bin/env python3
"""Prepare a clean transparent spot illustration (from Engine B image-generator) for Hybrid A+B+C compositing.

Removes pure/near-white exterior background via border-connected BFS flood fill (preserving interior white
highlights on physical objects), applies soft edge anti-aliasing, crops tightly to the non-transparent ink
bounding box, and reports pixel dimensions so Engine C can embed it cleanly at >=300 PPI.

Usage:
  python3 prep_spot_asset.py --in raw_canopy.png --out clean_canopy.png --threshold 242 --pad 8
"""
import argparse
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image


def remove_white_bg_floodfill(img: Image.Image, threshold: int = 242, feather: int = 16) -> Image.Image:
    """Flood-fill background connected to outer border, keeping interior white highlights intact."""
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)

    # Distance from pure white (max channel deficit)
    white_dist = 255 - rgb.min(axis=2)
    is_bg_cand = white_dist <= (255 - threshold)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    # Seed from all 4 border edges
    for x in range(w):
        if is_bg_cand[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_cand[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = arr[:, :, 3].copy()
    alpha[visited] = 0

    # Soft feather 1-2px halo pixels directly bordering removed background
    if feather > 0:
        padded = np.pad(visited, 1, mode="constant", constant_values=False)
        adj_bg = (
            padded[:-2, 1:-1]
            | padded[2:, 1:-1]
            | padded[1:-1, :-2]
            | padded[1:-1, 2:]
        ) & (~visited)
        near_white = adj_bg & (white_dist <= (255 - threshold + feather))
        if np.any(near_white):
            ratio = np.clip((white_dist[near_white] - (255 - threshold)) / max(1.0, float(feather)), 0.0, 1.0)
            alpha[near_white] = (alpha[near_white].astype(np.float32) * ratio).astype(np.uint8)

    arr[:, :, 3] = alpha
    return Image.fromarray(arr)


def crop_tight(img: Image.Image, pad: int = 8) -> Image.Image:
    arr = np.array(img)
    ys, xs = np.where(arr[:, :, 3] > 12)
    if len(xs) == 0:
        raise RuntimeError("No foreground pixels remained after background removal. Try raising --threshold.")
    h, w = arr.shape[:2]
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    return img.crop((x0, y0, x1, y1))


def main():
    ap = argparse.ArgumentParser(description="Remove white background & tightly crop spot illustration for Hybrid Engine C.")
    ap.add_argument("--in", dest="inp", required=True, help="Input raster image (PNG/JPG/WEBP)")
    ap.add_argument("--out", required=True, help="Output transparent PNG path")
    ap.add_argument("--threshold", type=int, default=240, help="White threshold 0-255 (default: 240)")
    ap.add_argument("--feather", type=int, default=18, help="Edge feather band for anti-aliasing (default: 18)")
    ap.add_argument("--pad", type=int, default=6, help="Transparent padding pixels around tight crop (default: 6)")
    ap.add_argument("--max-width", type=int, default=None, help="Optional max width in pixels (LANCZOS downsample)")
    args = ap.parse_args()

    inp = Path(args.inp).resolve()
    out = Path(args.out).resolve()
    img = Image.open(inp)
    clean = remove_white_bg_floodfill(img, threshold=args.threshold, feather=args.feather)
    cropped = crop_tight(clean, pad=args.pad)

    if args.max_width and cropped.width > args.max_width:
        nh = int(round(cropped.height * args.max_width / cropped.width))
        cropped = cropped.resize((args.max_width, nh), Image.Resampling.LANCZOS)

    out.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(out, format="PNG", optimize=True)
    max_w_mm_300 = cropped.width / 300.0 * 25.4
    print(f"Prepared spot asset: {out} ({cropped.width} x {cropped.height} px; safe up to {max_w_mm_300:.1f} mm @ 300 PPI)")


if __name__ == "__main__":
    main()
