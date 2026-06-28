"""整理主图到输出目录。"""

from __future__ import annotations

import shutil
from pathlib import Path

import config


def prepare_product_images(
    sku_code: str,
    image_paths: list[str],
    output_dir: Path,
) -> list[str]:
    """复制并重命名主图为 01.jpg 格式，返回新路径列表。"""
    img_dir = output_dir / "主图"
    img_dir.mkdir(parents=True, exist_ok=True)

    exported: list[str] = []
    for idx, src in enumerate(image_paths[:5], start=1):
        src_path = Path(src)
        if not src_path.is_file():
            continue
        suffix = src_path.suffix.lower()
        if suffix not in config.SUPPORTED_IMAGE_SUFFIXES:
            continue
        safe_sku = _safe_filename(sku_code)
        dest = img_dir / f"{safe_sku}_{idx:02d}{suffix}"
        shutil.copy2(src_path, dest)
        exported.append(str(dest.resolve()))

    return exported


def _safe_filename(name: str) -> str:
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    return name.strip() or "product"
