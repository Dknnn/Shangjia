"""简易 Web 界面。"""

from __future__ import annotations

import logging
import tempfile
import uuid
import zipfile
from pathlib import Path

from flask import Flask, flash, redirect, render_template_string, request, send_file, url_for

import config
from scripts.create_template import create_import_template
from src.pipeline import PipelineResult, run_pipeline
from src.settings import get_image_root, save_settings

config.ensure_dirs()

app = Flask(__name__)
app.secret_key = "zidongshangjia-dev-change-me"

EXCEL_SUFFIXES = {".xlsx", ".xls", ".csv"}
UPLOAD_SUFFIXES = EXCEL_SUFFIXES | {".zip"}

PAGE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>淘宝半自动上架助手</title>
  <style>
    :root { font-family: "Segoe UI", sans-serif; color: #1a1a1a; }
    body { max-width: 720px; margin: 40px auto; padding: 0 16px; }
    h1 { font-size: 1.5rem; }
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 16px 0; }
    label { display: block; margin: 12px 0 6px; font-weight: 600; }
    input[type=file] { width: 100%; }
    button { background: #1677ff; color: #fff; border: 0; padding: 10px 18px; border-radius: 6px; cursor: pointer; }
    button:hover { background: #0958d9; }
    .msg { padding: 10px; border-radius: 6px; margin: 12px 0; }
    .ok { background: #f6ffed; border: 1px solid #b7eb8f; }
    .err { background: #fff2f0; border: 1px solid #ffccc7; }
    code { background: #f5f5f5; padding: 2px 6px; border-radius: 4px; }
    ol { line-height: 1.8; }
    .tip { color: #666; font-size: 0.9rem; margin-top: 8px; line-height: 1.6; }
  </style>
</head>
<body>
  <h1>淘宝半自动上架助手</h1>
  <p>上传 Excel → AI 生成标题/卖点/详情 → 导出千牛手动上架包（含主图）</p>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for cat, msg in messages %}
      <div class="msg {{ cat }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}

  <div class="card">
    <form method="post" enctype="multipart/form-data">
      <label>商品 Excel（.xlsx / .zip）</label>
      <input type="file" name="file" accept=".xlsx,.xls,.csv,.zip" required />
      <label style="margin-top:16px">主图根目录（本机文件夹路径）</label>
      <input type="text" name="image_root" value="{{ image_root }}" placeholder="例如 F:\XnCode\抓取图片" style="width:100%;padding:8px;box-sizing:border-box" />
      <p class="tip">
        推荐双击「运行.bat」用图形界面选文件夹，更简单。<br>
        主图根目录下每个子文件夹对应一个商品；Excel 可只填子文件夹名。
      </p>
      <label style="margin-top:16px">
        <input type="checkbox" name="dry_run" value="1" /> 仅测试（不调用 AI）
      </label>
      <div style="margin-top:16px">
        <button type="submit">生成上架包</button>
      </div>
    </form>
  </div>

  <div class="card">
    <h3>说明</h3>
    <ol>
      <li><a href="/download-template">下载导入模板</a></li>
      <li>主图根目录选 <code>F:\XnCode\抓取图片</code> 这类文件夹</li>
      <li>生成结果在 <code>data/output/</code></li>
    </ol>
  </div>
</body>
</html>
"""


def _upload_suffix(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in UPLOAD_SUFFIXES:
        return suffix
    lower = filename.lower()
    for ext in UPLOAD_SUFFIXES:
        if lower.endswith(ext):
            return ext
    return ""


def _find_excel_in_dir(directory: Path) -> Path:
    files = [
        p
        for p in directory.rglob("*")
        if p.is_file() and p.suffix.lower() in EXCEL_SUFFIXES and not p.name.startswith("~$")
    ]
    if not files:
        raise ValueError("压缩包内未找到 Excel 文件（.xlsx / .xls / .csv）")
    files.sort(key=lambda p: (p.name != "商品导入模板.xlsx", len(str(p))))
    return files[0]


def _prepare_upload(tmp: Path, saved_path: Path, suffix: str) -> Path:
    if suffix == ".zip":
        with zipfile.ZipFile(saved_path, "r") as zf:
            zf.extractall(tmp)
        saved_path.unlink(missing_ok=True)
        return _find_excel_in_dir(tmp)
    return saved_path


def _flash_result(result: PipelineResult) -> None:
    parts = [
        f"已生成 {result.total} 个商品",
        f"含主图 {result.with_images} 个",
        f"输出: {result.batch_dir}",
    ]
    if result.ai_errors:
        sample = next((x.error for x in result.listings if x.error), "")
        parts.append(f"AI 失败 {result.ai_errors} 个" + (f"（{sample[:120]}）" if sample else ""))
    if result.missing_images:
        missing = ", ".join(result.missing_images[:8])
        if len(result.missing_images) > 8:
            missing += " ..."
        parts.append(f"缺图 {len(result.missing_images)} 个: {missing}")

    category = "ok"
    if result.ai_errors == result.total:
        category = "err"
    elif result.missing_images or result.ai_errors:
        category = "ok"

    flash("；".join(parts), category)


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("请选择文件", "err")
            return redirect(url_for("index"))

        dry_run = request.form.get("dry_run") == "1"
        image_root = request.form.get("image_root", "").strip()
        if image_root:
            save_settings(image_root=image_root)

        suffix = _upload_suffix(file.filename)
        if not suffix:
            flash("仅支持 .xlsx / .xls / .csv / .zip 文件", "err")
            return redirect(url_for("index"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp) / f"upload_{uuid.uuid4().hex[:8]}{suffix}"
            file.save(tmp_path)
            try:
                excel_path = _prepare_upload(Path(tmp), tmp_path, suffix)
                result = run_pipeline(
                    excel_path,
                    dry_run=dry_run,
                    image_root=image_root or None,
                )
            except Exception as exc:  # noqa: BLE001
                flash(f"处理失败: {exc}", "err")
                return redirect(url_for("index"))

        _flash_result(result)
        return redirect(url_for("index"))

    image_root = get_image_root()
    return render_template_string(
        PAGE,
        image_root=str(image_root) if image_root else "",
    )


@app.route("/download-template")
def download_template():
    path = create_import_template()
    return send_file(path, as_attachment=True, download_name="商品导入模板.xlsx")


def main() -> None:
    host = "127.0.0.1"
    port = 5050
    url = f"http://{host}:{port}"
    print(f"淘宝半自动上架助手已启动: {url}")
    print("关闭本窗口即可停止服务。")

    try:
        from waitress import serve

        serve(app, host=host, port=port, threads=4)
    except ImportError:
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        app.run(host=host, port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
