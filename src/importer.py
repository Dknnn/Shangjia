"""从 Excel/CSV 读取商品基础信息。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import config
from src.models import ProductInput


def _normalize_columns(df: pd.DataFrame) -> dict[str, str]:
    """将表头映射到标准字段名。"""
    mapping: dict[str, str] = {}
    normalized = {str(col).strip(): str(col).strip() for col in df.columns}

    for field_name, aliases in config.IMPORT_COLUMNS.items():
        for alias in aliases:
            for col in normalized:
                if col.lower() == alias.lower():
                    mapping[field_name] = col
                    break
            if field_name in mapping:
                break
    return mapping


def _parse_float(value) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text:
        return None
    return float(text.replace("¥", "").replace(",", ""))


def _parse_int(value, default: int = 99) -> int:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    text = str(value).strip()
    if not text:
        return default
    return int(float(text))


def _resolve_resource_path(
    raw_path: str,
    base_dir: Path,
    image_root: Path | None = None,
) -> Path | None:
    """解析图片/文件夹路径。优先使用用户在界面选择的主图根目录。"""
    text = str(raw_path).strip()
    if not text:
        return None

    path = Path(text)
    if path.is_absolute():
        return path if path.exists() else None

    normalized = text.replace("\\", "/").lstrip("./")
    while normalized.startswith("../"):
        normalized = normalized[3:]
    folder_name = Path(normalized).name if normalized else text

    candidates: list[Path] = []

    if image_root and image_root.is_dir():
        candidates.extend(
            [
                image_root / text,
                image_root / normalized,
                image_root / folder_name,
            ]
        )

    candidates.extend(
        [
            base_dir / path,
            (base_dir / path).resolve(),
        ]
    )

    if normalized:
        candidates.extend(
            [
                config.ROOT_DIR / normalized,
                config.ROOT_DIR.parent / normalized,
                config.DATA_DIR / normalized,
            ]
        )
        for anchor in (
            config.ROOT_DIR.parent / "抓取图片",
            config.ROOT_DIR / "images",
            config.DATA_DIR / "images",
            config.INPUT_DIR,
        ):
            candidates.append(anchor / folder_name)
            candidates.append(anchor / normalized)

    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.exists():
            return resolved
    return None


def _collect_images(
    row: pd.Series,
    col_map: dict[str, str],
    base_dir: Path,
    image_root: Path | None = None,
) -> list[str]:
    paths: list[str] = []

    folder_col = col_map.get("image_folder")
    if folder_col:
        folder_value = row.get(folder_col)
        if folder_value is not None and not pd.isna(folder_value):
            folder = _resolve_resource_path(str(folder_value).strip(), base_dir, image_root)
            if folder and folder.is_dir():
                for p in sorted(folder.iterdir()):
                    if p.suffix.lower() in config.SUPPORTED_IMAGE_SUFFIXES:
                        paths.append(str(p.resolve()))
                return paths[:5]

    # 未填主图文件夹时：用「材质」或「备注」列名在根目录下找同名文件夹
    if image_root and image_root.is_dir():
        for field in ("material", "notes", "sku_code"):
            col = col_map.get(field)
            if not col:
                continue
            val = row.get(col)
            if val is None or pd.isna(val):
                continue
            name = str(val).strip()
            if not name:
                continue
            folder = image_root / name
            if folder.is_dir():
                for p in sorted(folder.iterdir()):
                    if p.suffix.lower() in config.SUPPORTED_IMAGE_SUFFIXES:
                        paths.append(str(p.resolve()))
                if paths:
                    return paths[:5]

    for i in range(1, 6):
        col = col_map.get(f"image_{i}")
        if not col:
            continue
        value = row.get(col)
        if value is None or pd.isna(value):
            continue
        resolved = _resolve_resource_path(str(value).strip(), base_dir, image_root)
        if resolved and resolved.is_file():
            paths.append(str(resolved.resolve()))

    return paths[:5]


def load_products(
    file_path: str | Path,
    *,
    image_root: Path | str | None = None,
) -> list[ProductInput]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"找不到导入文件: {path}")

    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(path)
    elif suffix == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError("仅支持 .xlsx / .xls / .csv 文件")

    if df.empty:
        raise ValueError("导入文件没有数据行")

    col_map = _normalize_columns(df)
    if "sku_code" not in col_map:
        raise ValueError("缺少必填列「货号」（或 sku_code / 商家编码）")

    base_dir = path.parent
    root: Path | None = None
    if image_root:
        root = Path(image_root)
    products: list[ProductInput] = []

    for idx, row in df.iterrows():
        sku_raw = row.get(col_map["sku_code"])
        if sku_raw is None or pd.isna(sku_raw):
            continue
        sku_code = str(sku_raw).strip()
        if not sku_code:
            continue

        def get_text(field: str, default: str = "") -> str:
            col = col_map.get(field)
            if not col:
                return default
            val = row.get(col)
            if val is None or pd.isna(val):
                return default
            return str(val).strip()

        products.append(
            ProductInput(
                sku_code=sku_code,
                sale_price=_parse_float(row.get(col_map["sale_price"])) if "sale_price" in col_map else None,
                cost_price=_parse_float(row.get(col_map["cost_price"])) if "cost_price" in col_map else None,
                stock=_parse_int(row.get(col_map["stock"])) if "stock" in col_map else 99,
                category=get_text("category"),
                brand=get_text("brand"),
                material=get_text("material"),
                keywords=get_text("keywords"),
                notes=get_text("notes"),
                image_paths=_collect_images(row, col_map, base_dir, root),
                source_row=int(idx) + 2,
            )
        )

    if not products:
        raise ValueError("没有解析到有效商品行，请检查货号列是否填写")

    return products
