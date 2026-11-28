"""将处理后的 LST COG 发布为 Web 叠加 PNG 与元数据。

流程：EPSG:4326 重投影 -> P2/P98 拉伸 -> 蓝-青-黄-橙-红色带 -> RGBA PNG。
NoData 像元输出为透明，遵循开发文档 7.3 颜色与图例要求。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from PIL import Image
from rasterio.warp import Resampling, calculate_default_transform, reproject

# 蓝-青-黄-橙-红 五级色带（位置 0-1）
COLOR_STOPS = (
    (0.00, (43, 131, 186)),
    (0.25, (171, 221, 164)),
    (0.50, (255, 255, 191)),
    (0.75, (253, 174, 97)),
    (1.00, (215, 25, 28)),
)
MAX_WIDTH = 2048


def _interpolate(stops, t):
    for (p0, c0), (p1, c1) in zip(stops[:-1], stops[1:]):
        if p0 <= t <= p1:
            f = (t - p0) / (p1 - p0) if p1 > p0 else 0.0
            return tuple(int(round(c0[i] + (c1[i] - c0[i]) * f)) for i in range(3))
    return stops[-1][1]


def colorize(values: np.ndarray, vmin: float, vmax: float) -> np.ndarray:
    """按 vmin/vmax 归一化并映射色带，NaN 输出全透明。"""
    t = np.clip((values - vmin) / (vmax - vmin), 0, 1)
    rgba = np.zeros((*values.shape, 4), dtype=np.uint8)
    valid = ~np.isnan(values)
    if valid.any():
        flat = t[valid]
        lut = np.array([_interpolate(COLOR_STOPS, x / 255.0) for x in range(256)], dtype=np.uint8)
        rgb = lut[(flat * 255).astype(np.uint8)]
        rgba[valid, :3] = rgb
        rgba[valid, 3] = 255
    return rgba


def publish_lst(lst_tif: Path, out_dir: Path, date_label: str) -> dict:
    """重投影到 EPSG:4326，输出叠加 PNG 与 meta.json。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(lst_tif) as src:
        data = src.read(1)
        transform, width, height = calculate_default_transform(
            src.crs, "EPSG:4326", src.width, src.height, *src.bounds
        )
        scale = min(1.0, MAX_WIDTH / width)
        orig_width, orig_height = width, height
        width = int(width * scale)
        height = int(height * scale)
        # 像素数减少 scale 倍，像素尺寸需反向放大以保持地理范围不变
        transform *= Affine.scale(orig_width / width, orig_height / height)
        dst = np.full((height, width), np.nan, dtype=np.float32)
        reproject(
            data,
            dst,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs="EPSG:4326",
            resampling=Resampling.bilinear,
            src_nodata=np.nan,
            dst_nodata=np.nan,
        )

    valid = dst[~np.isnan(dst)]
    if valid.size == 0:
        raise RuntimeError("重投影后无有效像元")
    vmin, vmax = (float(x) for x in np.nanpercentile(valid, (2, 98)))
    rgba = colorize(dst, vmin, vmax)
    png_path = out_dir / "lst_overlay.png"
    Image.fromarray(rgba, "RGBA").save(png_path)

    west = float(transform.c)
    north = float(transform.f)
    east = float(west + width * transform.a)
    south = float(north + height * transform.e)
    meta = {
        "id": f"lst_{date_label}",
        "name": f"地表温度 {date_label}",
        "type": "singleTile",
        "date": date_label,
        "unit": "celsius",
        "url": f"/data/lst/{date_label}/lst_overlay.png",
        "rectangle": [west, south, east, north],
        "alpha": 0.85,
        "legend": {
            "vmin": round(vmin, 2),
            "vmax": round(vmax, 2),
            "stretch": "P2-P98",
            "stops": [
                {"position": p, "color": "#{:02x}{:02x}{:02x}".format(*c)}
                for p, c in COLOR_STOPS
            ],
        },
        "stats": {
            "min": round(float(valid.min()), 4),
            "max": round(float(valid.max()), 4),
            "mean": round(float(valid.mean()), 4),
            "valid_pixels": int(valid.size),
        },
        "nodata": "透明",
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="LST COG 发布为 Web 叠加 PNG")
    parser.add_argument("--lst-tif", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    meta = publish_lst(args.lst_tif, args.out_dir, args.date)
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
