#!/usr/bin/env python3
"""Chroma-key & edge-despill RGBA sprite extractor for Edition No. 8 (Mande Karato).

Converts generated studio chroma-green (#00FF00) character renders into crisp,
transparent RGBA PNGs (512x512) with smooth feathered edges and green-spill removal.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage


def chroma_to_rgba(src_path: Path, dst_path: Path, size: int = 512, key_green: bool = True) -> None:
    im = Image.open(src_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)

    if not key_green:
        # Portrait mode: resize cleanly to square PNG
        im_out = im.resize((size, size), Image.Resampling.LANCZOS)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        im_out.save(dst_path, "PNG", optimize=True)
        return

    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    # Green dominance metric: high when pixel is bright chroma green
    green_excess = g - np.maximum(r, b)
    # Border-connected flood mask so interior warm/ochre tones are never punched out
    bg_seed = (green_excess > 32.0) & (g > 95.0)
    # Keep only regions connected to image borders
    labeled, _ = ndimage.label(bg_seed)
    border_labels = set(np.unique(labeled[0, :])) | set(np.unique(labeled[-1, :])) | set(np.unique(labeled[:, 0])) | set(np.unique(labeled[:, -1]))
    border_labels.discard(0)
    bg_mask = np.isin(labeled, list(border_labels))

    # Soft feather 1px around boundary + despill green fringe
    dist_fg = ndimage.distance_transform_edt(~bg_mask)
    alpha = np.clip((dist_fg - 0.6) / 1.8, 0.0, 1.0)
    alpha[bg_mask] = 0.0

    # Despill green channel on edge pixels
    fringe = (alpha > 0.0) & (alpha < 0.99) & (green_excess > 8.0)
    arr_out = arr.copy()
    arr_out[fringe, 1] = np.minimum(arr_out[fringe, 1], np.maximum(arr_out[fringe, 0], arr_out[fringe, 2]) + 4.0)

    rgba = np.dstack([arr_out.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    out_im = Image.fromarray(rgba, "RGBA")

    # Tight vertical crop to non-empty alpha with 4% breathing margin, then square pad
    bbox = out_im.getbbox()
    if bbox:
        cropped = out_im.crop(bbox)
        cw, ch = cropped.size
        side = int(max(cw, ch) * 1.08)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(cropped, ((side - cw) // 2, side - ch - int(side * 0.02)))
        out_im = canvas

    out_im = out_im.resize((size, size), Image.Resampling.LANCZOS)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(dst_path, "PNG", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True)
    parser.add_argument("--dst", required=True)
    parser.add_argument("--size", type=int, default=512)
    parser.add_argument("--portrait", action="store_true")
    args = parser.parse_args()
    chroma_to_rgba(Path(args.src), Path(args.dst), size=args.size, key_green=not args.portrait)
    print(f"Extracted {args.dst}")


if __name__ == "__main__":
    main()
