"""导出千牛手动上架材料包。"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import config
from src.image_processor import prepare_product_images
from src.models import ProductListing


EXPORT_HEADERS = [
    "序号",
    "货号",
    "建议标题",
    "售价",
    "库存",
    "商家编码",
    "类目建议",
    "卖点1",
    "卖点2",
    "卖点3",
    "卖点4",
    "卖点5",
    "详情描述",
    "主图1",
    "主图2",
    "主图3",
    "主图4",
    "主图5",
    "处理状态",
    "备注",
]


def _write_listing_txt(listing: ProductListing, product_dir: Path) -> Path:
    lines = [
        f"货号：{listing.sku_code}",
        f"建议标题：{listing.title}",
        f"售价：{listing.sale_price}",
        f"库存：{listing.stock}",
        f"类目建议：{listing.suggested_category}",
        "",
        "【卖点】",
    ]
    for i, point in enumerate(listing.selling_points, start=1):
        lines.append(f"{i}. {point}")
    lines.extend(["", "【详情描述】", listing.description, ""])

    if listing.exported_image_paths:
        lines.extend(["", "【主图路径】"])
        lines.extend(listing.exported_image_paths)
    else:
        lines.extend(["", "【主图】未找到图片，请检查 Excel「主图文件夹」路径是否正确"])

    txt_path = product_dir / "上架说明.txt"
    txt_path.write_text("\n".join(lines), encoding="utf-8")
    return txt_path


def export_batch(
    listings: list[ProductListing],
    output_root: Path | None = None,
    *,
    keep_history: bool = False,
) -> Path:
    """写入「当前上架包」，顶层只保留两个子文件夹，避免 SKU 散落一地。"""
    config.ensure_dirs()
    base = output_root or config.OUTPUT_DIR
    batch_dir = base / config.CURRENT_BATCH_DIR.name

    if batch_dir.exists():
        shutil.rmtree(batch_dir)

    summary_dir = batch_dir / config.BATCH_SUMMARY_DIR
    products_dir = batch_dir / config.BATCH_PRODUCTS_DIR
    summary_dir.mkdir(parents=True)
    products_dir.mkdir(parents=True)

    sorted_listings = sorted(listings, key=lambda x: x.sku_code)

    for listing in sorted_listings:
        product_dir = products_dir / _safe_dirname(listing.sku_code)
        product_dir.mkdir(parents=True, exist_ok=True)

        if listing.input.image_paths:
            listing.exported_image_paths = prepare_product_images(
                listing.sku_code,
                listing.input.image_paths,
                product_dir,
            )

        _write_listing_txt(listing, product_dir)

    excel_path = summary_dir / "千牛上架清单.xlsx"
    _write_excel(sorted_listings, excel_path)

    readme = summary_dir / "使用说明.txt"
    readme.write_text(
        "\n".join(
            [
                "淘宝半自动上架包",
                "================",
                "",
                "文件夹说明：",
                f"  {config.BATCH_SUMMARY_DIR}/  → 汇总 Excel 和本说明（先看这里）",
                f"  {config.BATCH_PRODUCTS_DIR}/  → 每个货号单独文件夹（文案 + 主图）",
                "",
                "发布步骤：",
                "1. 打开「千牛上架清单.xlsx」，按行发布",
                "2. 到「2-各商品」里找到对应货号，复制上架说明、上传主图",
                "3. 在千牛手动选择类目",
                "",
                f"共 {len(listings)} 个商品",
            ]
        ),
        encoding="utf-8",
    )

    if keep_history:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        history_dir = base / f"上架包_{stamp}"
        shutil.copytree(batch_dir, history_dir)

    return batch_dir


def cleanup_history_batches(output_root: Path | None = None) -> int:
    """删除所有「上架包_日期时间」历史文件夹，保留「当前上架包」。"""
    base = output_root or config.OUTPUT_DIR
    if not base.is_dir():
        return 0
    removed = 0
    for path in base.iterdir():
        if not path.is_dir():
            continue
        if path.name == config.CURRENT_BATCH_DIR.name:
            continue
        if path.name.startswith("上架包_"):
            shutil.rmtree(path, ignore_errors=True)
            removed += 1
    return removed


def count_history_batches(output_root: Path | None = None) -> int:
    base = output_root or config.OUTPUT_DIR
    if not base.is_dir():
        return 0
    return sum(
        1
        for p in base.iterdir()
        if p.is_dir() and p.name.startswith("上架包_")
    )


def _safe_dirname(name: str) -> str:
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "_")
    return name.strip() or "product"


def _write_excel(listings: list[ProductListing], path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "商品列表"

    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True)

    for col, header in enumerate(EXPORT_HEADERS, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_idx, listing in enumerate(listings, start=2):
        points = listing.selling_points + [""] * (5 - len(listing.selling_points))
        images = listing.exported_image_paths + [""] * (5 - len(listing.exported_image_paths))

        values = [
            row_idx - 1,
            listing.sku_code,
            listing.title,
            listing.sale_price,
            listing.stock,
            listing.sku_code,
            listing.suggested_category,
            points[0],
            points[1],
            points[2],
            points[3],
            points[4],
            listing.description,
            images[0],
            images[1],
            images[2],
            images[3],
            images[4],
            listing.status,
            listing.error,
        ]
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            if col in {3, 13}:
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    widths = [6, 14, 36, 8, 8, 14, 18, 14, 14, 14, 14, 14, 40, 28, 28, 28, 28, 28, 10, 20]
    for i, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.freeze_panes = "A2"
    wb.save(path)
