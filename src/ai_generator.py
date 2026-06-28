"""调用大模型生成淘宝上架文案。"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

import config
from src.models import ProductInput, ProductListing


SYSTEM_PROMPT = """你是资深淘宝运营，帮商家撰写合规、高转化的商品文案。
要求：
1. 标题不超过指定字数，不要堆砌无关词，不要违禁词（最好、第一、全网最低等）
2. 卖点简洁有力，每条 8-18 字
3. 详情描述分段清晰，适合粘贴到宝贝详情
4. 输出必须是合法 JSON，不要 markdown 代码块"""


def _build_user_prompt(product: ProductInput, title_max: int) -> str:
    price_hint = ""
    if product.sale_price:
        price_hint = f"售价：{product.sale_price} 元"
    elif product.cost_price:
        price_hint = f"成本价：{product.cost_price} 元（请结合类目给出合理售价建议）"

    parts = [
        f"货号：{product.sku_code}",
        price_hint,
        f"库存：{product.stock}",
        f"类目提示：{product.category or '未指定，请根据备注推断'}",
        f"品牌：{product.brand or '无'}",
        f"材质：{product.material or '无'}",
        f"关键词：{product.keywords or '无'}",
        f"备注：{product.notes or '无'}",
        f"标题最多 {title_max} 个汉字。",
        "",
        "请返回 JSON：",
        "{",
        '  "title": "宝贝标题",',
        '  "selling_points": ["卖点1", "卖点2", "卖点3", "卖点4", "卖点5"],',
        '  "description": "详情描述正文，可多段",',
        '  "suggested_category": "建议类目文字",',
        '  "suggested_price": 0',
        "}",
        "suggested_price 为建议售价数字，若已有售价可返回相同数字。",
    ]
    return "\n".join(parts)


def _truncate_title(title: str, max_chars: int) -> str:
    title = title.strip()
    if len(title) <= max_chars:
        return title
    return title[:max_chars]


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    return json.loads(text)


def _resolve_sale_price(product: ProductInput, suggested: Any) -> float:
    if product.sale_price is not None:
        return round(float(product.sale_price), 2)
    if suggested is not None:
        try:
            return round(float(suggested), 2)
        except (TypeError, ValueError):
            pass
    if product.cost_price is not None:
        return round(float(product.cost_price) * config.DEFAULT_MARKUP, 2)
    return 0.0


def generate_listing(product: ProductInput, *, dry_run: bool = False) -> ProductListing:
    listing = ProductListing(
        input=product,
        sale_price=_resolve_sale_price(product, None),
        stock=product.stock,
        suggested_category=product.category,
    )

    if dry_run or not config.AI_API_KEY:
        listing.title = _truncate_title(
            f"{product.brand} {product.material} {product.keywords or product.category or product.sku_code}".strip(),
            config.TITLE_MAX_CHARS,
        )
        listing.selling_points = [
            "品质可靠，放心选购",
            "支持七天无理由退换",
            "现货发售，尽快发货",
            "详情见图，实物拍摄",
            "客服在线，随时咨询",
        ]
        listing.description = (
            f"【商品货号】{product.sku_code}\n\n"
            f"【商品说明】{product.notes or '详见图片与参数'}\n\n"
            f"【温馨提示】下单前请核对规格，如有疑问请联系客服。"
        )
        listing.status = "dry_run" if dry_run else "no_api_key"
        return listing

    url = f"{config.AI_API_BASE.rstrip('/')}/chat/completions"
    payload = {
        "model": config.AI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(product, config.TITLE_MAX_CHARS)},
        ],
        "temperature": 0.7,
    }
    headers = {
        "Authorization": f"Bearer {config.AI_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=90)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        data = _extract_json(content)

        listing.title = _truncate_title(str(data.get("title", "")), config.TITLE_MAX_CHARS)
        points = data.get("selling_points") or []
        listing.selling_points = [str(p).strip() for p in points if str(p).strip()][:5]
        listing.description = str(data.get("description", "")).strip()
        listing.suggested_category = str(data.get("suggested_category", product.category)).strip()
        listing.sale_price = _resolve_sale_price(product, data.get("suggested_price"))
        listing.status = "ok"
    except Exception as exc:  # noqa: BLE001 - 保留原始错误给用户
        listing.status = "error"
        listing.error = str(exc)
        listing.title = _truncate_title(product.sku_code, config.TITLE_MAX_CHARS)
        listing.description = product.notes or ""
        listing.selling_points = []

    return listing
