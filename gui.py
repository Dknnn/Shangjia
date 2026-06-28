"""图形界面：中文菜单 + 选择 Excel 和主图文件夹。"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import config
from scripts.create_template import create_import_template
from src.dpi_win import enable_win_dpi_awareness, get_win_scale_factor, scaled
from src.exporter import cleanup_history_batches, count_history_batches
from src.pipeline import run_pipeline
from src.settings import get_image_root, get_last_excel, load_settings, save_settings

FONT_FAMILY = "Microsoft YaHei UI"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.scale = get_win_scale_factor()
        # 让 Tk 按物理像素渲染，避免系统位图拉伸
        try:
            self.tk.call("tk", "scaling", self.scale)
        except tk.TclError:
            pass

        self.title("淘宝半自动上架助手")
        w, h = scaled(680, self.scale), scaled(500, self.scale)
        self.geometry(f"{w}x{h}")
        self.minsize(w, h)
        self.resizable(True, True)

        settings = load_settings()
        self.excel_var = tk.StringVar(value=settings.get("excel_file", ""))
        self.image_root_var = tk.StringVar(value=settings.get("image_root", ""))
        self.dry_run_var = tk.BooleanVar(value=False)
        self.keep_history_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="请选择 Excel 和主图根目录，然后点击「开始生成」")
        self._running = False
        self._run_btn: ttk.Button | None = None

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        if sys.platform == "win32":
            try:
                style.theme_use("vista")
            except tk.TclError:
                pass
        base = scaled(10, self.scale)
        title = scaled(14, self.scale)
        style.configure(".", font=(FONT_FAMILY, base))
        style.configure("Title.TLabel", font=(FONT_FAMILY, title, "bold"))
        style.configure("Hint.TLabel", font=(FONT_FAMILY, base), foreground="#666")
        style.configure("Status.TLabel", font=(FONT_FAMILY, base))

    def _build_ui(self) -> None:
        pad = {"padx": scaled(12, self.scale), "pady": scaled(6, self.scale)}
        wrap = scaled(600, self.scale)
        entry_width = scaled(52, self.scale)

        frm = ttk.Frame(self, padding=scaled(12, self.scale))
        frm.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frm, text="淘宝半自动上架助手", style="Title.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, scaled(8, self.scale))
        )
        ttk.Label(
            frm,
            text="生成可复制到千牛的上架文案，并整理主图到输出文件夹。",
            wraplength=wrap,
        ).grid(row=1, column=0, columnspan=3, sticky="w")

        ttk.Label(frm, text="商品 Excel：").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.excel_var, width=entry_width).grid(row=2, column=1, **pad)
        ttk.Button(frm, text="选择文件", command=self._pick_excel).grid(row=2, column=2, **pad)

        ttk.Label(frm, text="主图根目录：").grid(row=3, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.image_root_var, width=entry_width).grid(row=3, column=1, **pad)
        ttk.Button(frm, text="选择文件夹", command=self._pick_image_root).grid(row=3, column=2, **pad)

        hint = (
            "主图根目录示例：F:\\XnCode\\抓取图片\n"
            "Excel「主图文件夹」填子文件夹名即可，如：小红书_01_某款\n"
            "也可留空主图列，程序会按「材质」列名在根目录下找同名文件夹"
        )
        ttk.Label(frm, text=hint, style="Hint.TLabel", wraplength=wrap, justify="left").grid(
            row=4, column=0, columnspan=3, sticky="w", padx=scaled(12, self.scale)
        )

        ttk.Checkbutton(frm, text="仅测试（不调用 AI，不花钱）", variable=self.dry_run_var).grid(
            row=5, column=0, columnspan=3, sticky="w", padx=scaled(12, self.scale), pady=(scaled(8, self.scale), 0)
        )
        ttk.Checkbutton(
            frm,
            text="保留历史副本（另存一份带时间的文件夹，一般不勾选）",
            variable=self.keep_history_var,
        ).grid(row=6, column=0, columnspan=3, sticky="w", padx=scaled(12, self.scale), pady=(0, scaled(8, self.scale)))

        btns = ttk.Frame(frm)
        btns.grid(row=7, column=0, columnspan=3, sticky="w", padx=scaled(12, self.scale))
        self._run_btn = ttk.Button(btns, text="开始生成", command=self._run)
        self._run_btn.pack(side=tk.LEFT, padx=(0, scaled(8, self.scale)))
        ttk.Button(btns, text="打开汇总表", command=self._open_summary).pack(
            side=tk.LEFT, padx=scaled(8, self.scale)
        )
        ttk.Button(btns, text="清理历史上架包", command=self._cleanup_history).pack(
            side=tk.LEFT, padx=scaled(8, self.scale)
        )
        ttk.Button(btns, text="打开导入模板", command=self._open_template).pack(side=tk.LEFT, padx=scaled(8, self.scale))
        ttk.Button(btns, text="编辑 AI 配置", command=self._open_env).pack(side=tk.LEFT, padx=scaled(8, self.scale))

        ttk.Label(frm, textvariable=self.status_var, style="Status.TLabel", wraplength=wrap, justify="left").grid(
            row=8, column=0, columnspan=3, sticky="w", padx=scaled(12, self.scale), pady=scaled(12, self.scale)
        )

    def _pick_excel(self) -> None:
        initial = self.excel_var.get() or str(config.TEMPLATE_DIR)
        path = filedialog.askopenfilename(
            title="选择商品 Excel",
            initialdir=str(Path(initial).parent) if initial else str(config.ROOT_DIR),
            filetypes=[("Excel", "*.xlsx *.xls"), ("CSV", "*.csv"), ("所有文件", "*.*")],
        )
        if path:
            self.excel_var.set(path)
            save_settings(excel_file=path)

    def _pick_image_root(self) -> None:
        initial = self.image_root_var.get() or str(config.ROOT_DIR.parent)
        path = filedialog.askdirectory(title="选择主图根目录（里面放各商品子文件夹）", initialdir=initial)
        if path:
            self.image_root_var.set(path)
            save_settings(image_root=path)

    def _open_template(self) -> None:
        path = create_import_template()
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except OSError:
            messagebox.showinfo("模板已生成", str(path))

    def _open_summary(self) -> None:
        config.ensure_dirs()
        summary = config.CURRENT_BATCH_DIR / config.BATCH_SUMMARY_DIR
        if not summary.is_dir():
            messagebox.showinfo("提示", "还没有生成过上架包，请先点击「开始生成」")
            return
        try:
            os.startfile(summary)  # type: ignore[attr-defined]
        except OSError:
            messagebox.showinfo("汇总表目录", str(summary))

    def _open_current_output(self) -> None:
        config.ensure_dirs()
        target = config.CURRENT_BATCH_DIR
        if not target.is_dir():
            messagebox.showinfo("提示", "还没有生成过上架包，请先点击「开始生成」")
            return
        try:
            os.startfile(target)  # type: ignore[attr-defined]
        except OSError:
            messagebox.showinfo("当前上架包", str(target))

    def _cleanup_history(self) -> None:
        count = count_history_batches()
        if count == 0:
            messagebox.showinfo("清理完成", "没有需要清理的历史上架包。")
            return
        if not messagebox.askyesno(
            "确认清理",
            f"将删除 {count} 个「上架包_日期时间」文件夹，\n保留「当前上架包」。\n\n确定继续？",
        ):
            return
        removed = cleanup_history_batches()
        messagebox.showinfo("清理完成", f"已删除 {removed} 个历史上架包。")
        self.status_var.set(f"已清理 {removed} 个历史上架包")

    def _open_env(self) -> None:
        env_path = config.ROOT_DIR / ".env"
        if not env_path.exists():
            example = config.ROOT_DIR / ".env.example"
            if example.exists():
                env_path.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        try:
            subprocess.Popen(["notepad.exe", str(env_path)])
        except OSError:
            messagebox.showinfo("配置文件", str(env_path))

    def _run(self) -> None:
        if self._running:
            return

        excel = self.excel_var.get().strip()
        image_root = self.image_root_var.get().strip()

        if not excel:
            messagebox.showwarning("提示", "请先选择商品 Excel 文件")
            return
        if not Path(excel).is_file():
            messagebox.showerror("错误", f"找不到 Excel 文件：\n{excel}")
            return
        if not image_root:
            messagebox.showwarning("提示", "请先选择主图根目录\n\n例如：F:\\XnCode\\抓取图片")
            return
        if not Path(image_root).is_dir():
            messagebox.showerror("错误", f"主图根目录不存在：\n{image_root}")
            return

        save_settings(excel_file=excel, image_root=image_root)
        self._running = True
        if self._run_btn:
            self._run_btn.config(state=tk.DISABLED)
        self.status_var.set("正在生成，请稍候…（商品多时要等几分钟，属正常）")
        self.update_idletasks()

        def on_progress(current: int, total: int, sku: str) -> None:
            text = f"正在处理 {current}/{total}：{sku}"
            if sku == "正在整理文件…":
                text = "正在整理文件到上架包…"
            self.after(0, lambda t=text: self.status_var.set(t))

        def task() -> None:
            try:
                result = run_pipeline(
                    excel,
                    dry_run=self.dry_run_var.get(),
                    image_root=image_root,
                    keep_history=self.keep_history_var.get(),
                    on_progress=on_progress,
                )
                msg = (
                    f"完成！共 {result.total} 个商品，"
                    f"含主图 {result.with_images} 个，"
                    f"缺图 {len(result.missing_images)} 个，"
                    f"AI 失败 {result.ai_errors} 个。\n"
                    f"请打开：{result.batch_dir}\\{config.BATCH_SUMMARY_DIR}"
                )
                if result.missing_images:
                    msg += f"\n缺图货号：{', '.join(result.missing_images[:10])}"
                self.after(0, lambda: self._on_done(msg, result.missing_images, result.ai_errors))
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: messagebox.showerror("生成失败", str(exc)))
                self.after(0, lambda: self.status_var.set("生成失败，请检查 Excel 和主图路径"))
            finally:
                self.after(0, self._finish_run)

        threading.Thread(target=task, daemon=True).start()

    def _finish_run(self) -> None:
        self._running = False
        if self._run_btn:
            self._run_btn.config(state=tk.NORMAL)

    def _on_done(self, msg: str, missing: list[str], ai_errors: int) -> None:
        self.status_var.set(msg.replace("\n", " "))
        if ai_errors and ai_errors > 0:
            messagebox.showwarning("生成完成（有 AI 失败）", msg)
        elif missing:
            messagebox.showwarning("生成完成（部分缺图）", msg)
        else:
            messagebox.showinfo("生成完成", msg)


def main() -> None:
    enable_win_dpi_awareness()
    config.ensure_dirs()
    app = App()

    last_excel = get_last_excel()
    if last_excel and not app.excel_var.get():
        app.excel_var.set(str(last_excel))

    last_root = get_image_root()
    if last_root and not app.image_root_var.get():
        app.image_root_var.set(str(last_root))

    app.mainloop()


if __name__ == "__main__":
    main()
