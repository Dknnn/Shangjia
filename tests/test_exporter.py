"""导出模块测试。"""

from pathlib import Path

from openpyxl import load_workbook

from src.exporter import export_batch
from src.models import ProductInput, ProductListing


def test_export_batch_creates_excel_and_txt(tmp_path: Path):
    listing = ProductListing(
        input=ProductInput(sku_code="A100", sale_price=99.0, stock=10, category="测试类目"),
        title="测试标题",
        selling_points=["卖点一", "卖点二"],
        description="详情内容",
        suggested_category="测试类目",
        sale_price=99.0,
        stock=10,
        status="dry_run",
    )

    batch_dir = export_batch([listing], output_root=tmp_path)
    assert batch_dir.is_dir()
    assert (batch_dir / "1-汇总表" / "千牛上架清单.xlsx").is_file()
    assert (batch_dir / "2-各商品" / "A100" / "上架说明.txt").is_file()

    wb = load_workbook(batch_dir / "1-汇总表" / "千牛上架清单.xlsx")
    ws = wb.active
    assert ws.cell(row=2, column=2).value == "A100"
    assert ws.cell(row=2, column=3).value == "测试标题"
