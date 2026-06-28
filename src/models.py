"""数据模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProductInput:
    sku_code: str
    sale_price: Optional[float] = None
    cost_price: Optional[float] = None
    stock: int = 99
    category: str = ""
    brand: str = ""
    material: str = ""
    keywords: str = ""
    notes: str = ""
    image_paths: list[str] = field(default_factory=list)
    source_row: int = 0


@dataclass
class ProductListing:
    """AI 生成后的上架材料。"""

    input: ProductInput
    title: str = ""
    selling_points: list[str] = field(default_factory=list)
    description: str = ""
    suggested_category: str = ""
    sale_price: float = 0.0
    stock: int = 99
    exported_image_paths: list[str] = field(default_factory=list)
    status: str = "pending"
    error: str = ""

    @property
    def sku_code(self) -> str:
        return self.input.sku_code
