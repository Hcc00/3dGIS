"""Landsat Collection 2 Level-2 ST_B10 地表温度处理。

流程：QA_PIXEL 掩膜 -> 比例因子转换摄氏度 -> 行政区裁剪 -> 统计 -> 输出 COG。
依据 USGS C2 L2 公式：LST_C = DN * 0.00341802 + 149.0 - 273.15
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.mask import mask as rio_mask

SCALE_FACTOR = 0.00341802
OFFSET = 149.0
KELVIN_OFFSET = 273.15
ALGORITHM_VERSION = "lst-c2l2-v0.1.0"

# Landsat Collection 2 QA_PIXEL 位定义（无效标记）
BAD_QA_BITS = (1, 2, 3, 4)  # 膨胀云、卷云、云、云影


def dn_to_celsius(dn: np.ndarray) -> np.ndarray:
    """DN 转摄氏度，填充值 0 置为 NaN。"""
    lst = dn.astype(np.float32) * SCALE_FACTOR + OFFSET - KELVIN_OFFSET
    lst[dn == 0] = np.nan
    return lst


def qa_valid_mask(qa: np.ndarray) -> np.ndarray:
    """QA_PIXEL 有效像元标记，剔除云/卷云/云影/膨胀云。"""
    bad = np.zeros(qa.shape, dtype=bool)
    for bit in BAD_QA_BITS:
        bad |= (qa & np.uint16(1 << bit)) != 0
    return ~bad


def process_lst(
    st_b10_path: Path,
    qa_pixel_path: Path,
    out_tif: Path,
    stats_json: Path,
    boundary_path: Path | None = None,
    bbox: tuple[float, float, float, float] | None = None,
) -> dict:
    """处理单景 Landsat LST，输出裁剪后的 COG 与统计 JSON。"""
    geometries = None
    if boundary_path:
        import geopandas as gpd

        gdf = gpd.read_file(boundary_path)
        with rasterio.open(st_b10_path) as src:
            target_crs = src.crs
        gdf = gdf.to_crs(target_crs)
        geometries = [gdf.union_all()]

    with rasterio.open(st_b10_path) as st_src:
        profile = st_src.profile.copy()
        if geometries:
            dn, transform = rio_mask(st_src, geometries, crop=True, nodata=0)
            dn = dn[0]
        else:
            dn = st_src.read(1)
            transform = st_src.transform
        crs = st_src.crs

    with rasterio.open(qa_pixel_path) as qa_src:
        if geometries:
            qa, _ = rio_mask(qa_src, geometries, crop=True, nodata=0)
            qa = qa[0].astype(np.uint16)
        else:
            qa = qa_src.read(1)

    lst = dn_to_celsius(dn)
    valid = qa_valid_mask(qa) & ~np.isnan(lst)
    lst[~valid] = np.nan

    vals = lst[valid]
    total = int(lst.size)
    valid_count = int(vals.size)
    stats = {
        "image": Path(st_b10_path).name,
        "algorithm_version": ALGORITHM_VERSION,
        "unit": "celsius",
        "scale_factor": SCALE_FACTOR,
        "offset": OFFSET,
        "crs": str(crs),
        "pixel_count_total": total,
        "valid_pixel_count": valid_count,
        "valid_ratio": round(valid_count / total, 6) if total else 0,
        "mean_temp": round(float(vals.mean()), 4) if valid_count else None,
        "min_temp": round(float(vals.min()), 4) if valid_count else None,
        "max_temp": round(float(vals.max()), 4) if valid_count else None,
        "std_temp": round(float(vals.std()), 4) if valid_count else None,
        "clip_region": Path(boundary_path).name if boundary_path else (bbox or "full_scene"),
    }

    out_tif.parent.mkdir(parents=True, exist_ok=True)
    profile.update(
        driver="GTiff",
        dtype="float32",
        count=1,
        width=lst.shape[1],
        height=lst.shape[0],
        transform=transform,
        nodata=np.nan,
        compress="deflate",
        predictor=3,
        tiled=True,
    )
    with rasterio.open(out_tif, "w", **profile) as dst:
        dst.write(lst.astype(np.float32), 1)
        dst.set_band_description(1, "Land Surface Temperature (Celsius)")

    stats_json.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Landsat C2 L2 ST_B10 LST 处理")
    parser.add_argument("--st-b10", required=True, type=Path)
    parser.add_argument("--qa-pixel", required=True, type=Path)
    parser.add_argument("--out-tif", required=True, type=Path)
    parser.add_argument("--stats-json", required=True, type=Path)
    parser.add_argument("--boundary", type=Path, default=None)
    args = parser.parse_args()
    stats = process_lst(args.st_b10, args.qa_pixel, args.out_tif, args.stats_json, args.boundary)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
