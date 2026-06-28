"""导入模块测试。"""

from pathlib import Path

import pytest
from openpyxl import Workbook

from src.importer import load_products


def _write_sample_xlsx(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(["货号", "售价", "库存", "类目", "备注"])
    ws.append(["T001", 88, 50, "家居", "测试商品"])
    wb.save(path)


def test_load_products_from_xlsx(tmp_path: Path):
    xlsx = tmp_path / "sample.xlsx"
    _write_sample_xlsx(xlsx)
    products = load_products(xlsx)
    assert len(products) == 1
    assert products[0].sku_code == "T001"
    assert products[0].sale_price == 88.0
    assert products[0].stock == 50


def test_load_products_missing_sku_column(tmp_path: Path):
    xlsx = tmp_path / "bad.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(["价格"])
    ws.append([99])
    wb.save(xlsx)
    with pytest.raises(ValueError, match="货号"):
        load_products(xlsx)
