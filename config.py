"""项目配置。"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
INPUT_DIR = DATA_DIR / "input"
OUTPUT_DIR = DATA_DIR / "output"
CURRENT_BATCH_DIR = OUTPUT_DIR / "当前上架包"
BATCH_SUMMARY_DIR = "1-汇总表"
BATCH_PRODUCTS_DIR = "2-各商品"
TEMPLATE_DIR = ROOT_DIR / "templates"
TEMPLATE_XLSX = TEMPLATE_DIR / "import_template.xlsx"

load_dotenv(ROOT_DIR / ".env")

AI_API_BASE = os.getenv("AI_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1")
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "qwen-plus")

TITLE_MAX_CHARS = int(os.getenv("TITLE_MAX_CHARS", "30"))
DEFAULT_MARKUP = float(os.getenv("DEFAULT_MARKUP", "2.0"))

# 主图根目录（可在图形界面选择，会覆盖此默认值）
IMAGE_ROOT_DIR = os.getenv("IMAGE_ROOT_DIR", "").strip()

# Excel 导入列名（支持中英文别名，见 importer）
IMPORT_COLUMNS = {
    "sku_code": ["货号", "商家编码", "sku", "SKU", "sku_code"],
    "sale_price": ["售价", "价格", "sale_price", "price"],
    "cost_price": ["成本", "成本价", "cost_price", "cost"],
    "stock": ["库存", "stock", "数量"],
    "category": ["类目", "类目建议", "category"],
    "brand": ["品牌", "brand"],
    "material": ["材质", "material"],
    "keywords": ["关键词", "keywords"],
    "notes": ["备注", "notes", "说明"],
    "image_folder": ["主图文件夹", "图片文件夹", "image_folder", "images"],
    "image_1": ["主图1", "image_1"],
    "image_2": ["主图2", "image_2"],
    "image_3": ["主图3", "image_3"],
    "image_4": ["主图4", "image_4"],
    "image_5": ["主图5", "image_5"],
}

SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def ensure_dirs() -> None:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
