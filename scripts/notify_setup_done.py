"""安装完成后的中文提示（供 setup.bat 调用）。"""

import tkinter as tk
from tkinter import messagebox

from src.dpi_win import enable_win_dpi_awareness

enable_win_dpi_awareness()

root = tk.Tk()
root.withdraw()
messagebox.showinfo("安装完成", "请双击「运行.bat」打开图形界面")
root.destroy()
