"""生成 Excel 导入模板。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

import config


TEMPLATE_HEADERS = [
    "货号",
    "售价",
    "成本价",
    "库存",
    "类目",
    "品牌",
    "材质",
    "关键词",
    "备注",
    "主图文件夹",
    "主图1",
    "主图2",
    "主图3",
    "主图4",
    "主图5",
]

SAMPLE_ROW = [
    "SKU001",
    99.0,
    45.0,
    100,
    "女装/连衣裙",
    "自有品牌",
    "棉",
    "夏季 显瘦",
    "示例商品，可删除",
    "images/SKU001",
    "",
    "",
    "",
    "",
    "",
]


def create_import_template(path: Path | None = None) -> Path:
    config.ensure_dirs()
    target = path or config.TEMPLATE_XLSX

    wb = Workbook()
    ws = wb.active
    ws.title = "商品导入"

    fill = PatternFill("solid", fgColor="2E75B6")
    font = Font(color="FFFFFF", bold=True)

    for col, header in enumerate(TEMPLATE_HEADERS, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = fill
        cell.font = font

    for col, value in enumerate(SAMPLE_ROW, start=1):
        ws.cell(row=2, column=col, value=value)

    note = wb.create_sheet("填写说明")
    note["A1"] = "填写说明"
    instructions = [
        "1. 「货号」必填，作为商家编码",
        "2. 「售价」和「成本价」至少填一个；只填成本价时 AI 会按倍率建议售价",
        "3. 主图：在程序里点「选择文件夹」选主图根目录（如 F:\\XnCode\\抓取图片）",
        "4. Excel「主图文件夹」可只填子文件夹名；或留空，按「材质」列名自动匹配",
        "5. 生成结果在 data/output/ 目录",
    ]
    for i, line in enumerate(instructions, start=2):
        note[f"A{i}"] = line

    wb.save(target)
    return target


if __name__ == "__main__":
    p = create_import_template()
    print(f"已生成模板: {p}")
