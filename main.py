"""命令行入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import config
from scripts.create_template import create_import_template
from src.pipeline import run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="淘宝半自动上架助手")
    sub = parser.add_subparsers(dest="command")

    run_parser = sub.add_parser("run", help="读取 Excel 并生成上架包")
    run_parser.add_argument("input", type=Path, help="导入 Excel/CSV 路径")
    run_parser.add_argument("--dry-run", action="store_true", help="不调用 AI，用占位文案")
    run_parser.add_argument("-o", "--output", type=Path, help="输出目录（默认 data/output）")
    run_parser.add_argument("-i", "--image-root", type=Path, help="主图根目录，如 F:\\XnCode\\抓取图片")
    run_parser.add_argument("--keep-history", action="store_true", help="另存一份带时间戳的历史副本")

    sub.add_parser("template", help="生成 Excel 导入模板")

    args = parser.parse_args(argv)
    config.ensure_dirs()

    if args.command == "template":
        path = create_import_template()
        print(f"模板已生成: {path}")
        return 0

    if args.command == "run":
        if not args.input.exists():
            print(f"错误: 文件不存在 {args.input}", file=sys.stderr)
            return 1
        if not args.dry_run and not config.AI_API_KEY:
            print("提示: 未配置 AI_API_KEY，将使用占位文案。可在 .env 中配置，或加 --dry-run")

        result = run_pipeline(
            args.input,
            dry_run=args.dry_run,
            output_root=args.output,
            image_root=args.image_root,
            keep_history=args.keep_history,
        )
        ok = sum(1 for x in result.listings if x.status in {"ok", "dry_run", "no_api_key"})
        err = result.ai_errors
        print(f"完成: {result.total} 个商品，文案成功 {ok}，AI 失败 {err}")
        print(f"含主图: {result.with_images} 个，缺图: {len(result.missing_images)} 个")
        if result.missing_images:
            print(f"缺图货号: {', '.join(result.missing_images[:10])}" + (
                " ..." if len(result.missing_images) > 10 else ""
            ))
        print(f"输出目录: {result.batch_dir}")
        return 0 if err == 0 else 2

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
