"""渲染控制：开始/停止、找 Blender、手动指定、状态汇报。

这里只放「按下开始渲染之后发生什么」，界面长什么样归 sections.py。
"""

import os
from tkinter import filedialog, messagebox

import engine as E


def toggle(app):
    """开始渲染 / 停止渲染（同一个按钮）。"""
    if app.engine.running:
        app.engine.stop("user")
        app._status("正在停止…")
        return
    if not app.tasks:
        return
    if not ensure(app):
        return

    mode = "off"
    abs_min = app.spin_abs.get()
    rel_idx = app.spin_rel.get()
    if app.chk_timer.value:
        mode = app.radio_group.value
        if mode == "relative":
            rel_idx = max(1, min(rel_idx, len(app.tasks)))

    for t in app.tasks:
        t.status = "pending"
        t.progress = 0.0
    app.engine.device = app.render_mode
    app.device_tag = app.render_mode
    app._refresh(keep_scroll=False)
    if app.engine.start(app.tasks, mode=mode, abs_minutes=abs_min, rel_index=rel_idx):
        app._sync_controls()
        app._status("开始渲染…")
        app.timer_lbl.configure(text="")


def set_device(app, value=None):
    """设置 → 渲染方式：CPU / GPU。切换立刻生效（下一个任务就用新设置）。"""
    app.render_mode = "GPU" if str(value or "").upper() == "GPU" else "CPU"
    app.engine.device = app.render_mode
    app._persist_device(app.render_mode)
    if app.engine.running:
        app._status(f"渲染方式改为 {app.render_mode}（下一轮生效）")
    else:
        app._status(f"渲染方式：{app.render_mode}")


def pick_exe(app):
    """手动指定 blender.exe —— 自动扫描找不到时的兜底入口。"""
    path = filedialog.askopenfilename(
        parent=app.root, title="选择 blender.exe",
        filetypes=[("Blender 主程序", "blender.exe"),
                   ("可执行文件", "*.exe"),
                   ("所有文件", "*.*")])
    if not path:
        return False
    if os.path.basename(path).lower() != "blender.exe":
        if not messagebox.askyesno(
                "确认",
                f"这个文件不叫 blender.exe：\n{path}\n\n仍然要用它来渲染吗？",
                parent=app.root):
            return False
    app.blender = path
    app.engine.blender = path
    try:
        E.save_blender_path(path)
    except Exception:
        pass
    ver = ""
    try:
        ver = E._exe_version(path) or ""
    except Exception:
        pass
    label = f"Blender {ver}" if ver else "手动指定的 Blender"
    app.drop_blender.set_items(
        [{"label": label, "sub": "手动指定", "path": path, "value": path}], keep=False)
    app.drop_blender.set_selected_path(path)
    app.lbl_where.configure(text=f"已设为默认：{path}", fg=app.T.DIM)
    report(app)
    app._status(f"默认运行程序：{label}")
    return True


def ensure(app):
    """确保有可用的 blender.exe，没有就弹一次手动选择。"""
    if app.blender and os.path.isfile(app.blender):
        app.engine.blender = app.blender
        return True
    messagebox.showwarning(
        "找不到 Blender",
        "没能自动找到 blender.exe。\n请手动选择一次，之后会记住。", parent=app.root)
    return pick_exe(app)


def report(app):
    """状态栏汇报当前 Blender 路径。"""
    if app.blender and os.path.isfile(app.blender):
        app._status(f"就绪 · Blender：{app.blender}")
    else:
        app._status("就绪 · 未找到 Blender，开始渲染时会提示手动指定")
