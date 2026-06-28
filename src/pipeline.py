"""批处理流水线。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from src.ai_generator import generate_listing
from src.exporter import export_batch
from src.importer import load_products
from src.models import ProductListing

ProgressCallback = Callable[[int, int, str], None]


@dataclass
class PipelineResult:
    batch_dir: Path
    listings: list[ProductListing]
    missing_images: list[str]

    @property
    def total(self) -> int:
        return len(self.listings)

    @property
    def with_images(self) -> int:
        return sum(1 for item in self.listings if item.exported_image_paths)

    @property
    def ai_errors(self) -> int:
        return sum(1 for item in self.listings if item.status == "error")


def run_pipeline(
    input_file: str | Path,
    *,
    dry_run: bool = False,
    output_root: Path | None = None,
    image_root: Path | str | None = None,
    keep_history: bool = False,
    on_progress: ProgressCallback | None = None,
) -> PipelineResult:
    if image_root is None:
        from src.settings import get_image_root

        image_root = get_image_root()

    products = load_products(input_file, image_root=image_root)
    total = len(products)
    listings: list[ProductListing] = []
    missing_images: list[str] = []

    for index, product in enumerate(products, start=1):
        if on_progress:
            on_progress(index, total, product.sku_code)
        listing = generate_listing(product, dry_run=dry_run)
        listings.append(listing)
        if not product.image_paths:
            missing_images.append(product.sku_code)

    if on_progress:
        on_progress(total, total, "正在整理文件…")

    batch_dir = export_batch(listings, output_root=output_root, keep_history=keep_history)
    return PipelineResult(
        batch_dir=batch_dir,
        listings=listings,
        missing_images=missing_images,
    )
