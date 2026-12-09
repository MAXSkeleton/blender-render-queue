"""界面装配：把五个折叠框各自拆成一个函数。

约定：每个函数只负责「造控件 + 挂到父容器 + 在 app 上留下属性」，
不处理状态，也不读引擎。装配完由 App._build_ui 统一收尾。
"""

import tkinter as tk

import skins


def build_outer(app):
    """最外层容器（左右 8px 留白）。"""
    T = app.T
    outer = tk.Frame(app.root, bg=T.BG)
    outer.pack(fill="both", expand=True, padx=8, pady=(8, 0))
    app._outer = outer          # 换皮肤时要靠它把旧的一整块拆掉
    return outer


def build_queue(app, outer):
    """渲染队列：工具条 + 可拖拽的卡片列表。"""
    T, W = app.T, app.W
    sec = W.Section(outer, "渲染队列", opened=True, on_toggle=app._fit_height)
    sec.pack(fill="x")
    app.sec_queue = sec
    body = sec.body

    bar = tk.Frame(body, bg=T.PANEL)
    bar.pack(fill="x", pady=(0, 8))
    app.btn_add = W.TextButton(bar, "添加任务", command=app.add_task, icon="plus")
    app.btn_add.pack(side="left")
    app.btn_clear = W.TextButton(bar, "删除全部", command=app.clear_all, icon="trash")
    app.btn_clear.pack(side="left", padx=(6, 0))
    app.btn_start = W.TextButton(bar, "开始渲染", command=app.toggle_render,
                                 primary=True, icon="play")
    app.btn_start.pack(side="right")

    app.queue = W.QueueView(body, on_delete=app.delete_task,
                            on_change_output=app.change_output,
                            on_reorder=app.reorder_tasks)
    app.queue.pack(fill="x")


def build_where(app, outer):
    """默认位置：默认运行程序下拉框 + 扫描按钮 + 兜底入口。"""
    T, W = app.T, app.W
    sec = W.Section(outer, "默认位置", opened=False, on_toggle=app._fit_height)
    sec.pack(fill="x", pady=(6, 0))
    app.sec_where = sec
    body = sec.body

    tk.Label(body, text="默认运行程序", bg=T.PANEL, fg=T.TEXT, font=T.F_BOLD,
             anchor="w").pack(fill="x")

    row = tk.Frame(body, bg=T.PANEL)
    row.pack(fill="x", pady=(6, 0))
    app.drop_blender = W.Dropdown(
        row, placeholder="点击选择本机 Blender",
        on_open=app.scan_blenders, on_select=app._on_blender_pick)
    app.drop_blender.pack(side="left", fill="x", expand=True)
    app.btn_rescan = W.IconButton(row, "refresh",
                                  command=lambda: app.scan_blenders(force=True),
                                  bg=T.PANEL,
                                  tip="重新扫描本机已经安装的 Blender")
    app.btn_rescan.pack(side="left", padx=(6, 0))

    app.lbl_where = tk.Label(body, text="", bg=T.PANEL, fg=T.DIM,
                             font=T.F_SMALL, anchor="w", justify="left")
    app.lbl_where.pack(fill="x", pady=(6, 0))

    # 自动扫描找不到时的人工兜底：点这行选 blender.exe
    app.lbl_pick = tk.Label(
        body, text="找不到 Blender？点这里手动指定 blender.exe",
        bg=T.PANEL, fg=T.ACCENT, font=T.F_SMALL, anchor="w", cursor="hand2")
    app.lbl_pick.pack(fill="x", pady=(3, 0))
    app.lbl_pick.bind("<Button-1>", lambda _e: app.pick_blender_exe())
    app.lbl_pick.bind("<Enter>", lambda _e: app.lbl_pick.configure(fg=T.ACCENT_HOVER))
    app.lbl_pick.bind("<Leave>", lambda _e: app.lbl_pick.configure(fg=T.ACCENT))

    app._show_current_blender()


def build_settings(app, outer):
    """设置：渲染方式 + 定时关闭（两块互不影响）。"""
    W = app.W
    sec = W.Section(outer, "设置", opened=False, on_toggle=app._fit_height)
    sec.pack(fill="x", pady=(6, 0))
    app.sec_set = sec
    body = sec.body
    build_device_block(app, body)
    build_timer_box(app, body)


def build_device_block(app, parent):
    """渲染方式：独立一块，放在定时面板之上，不受定时开关影响。"""
    T, W = app.T, app.W
    block = tk.Frame(parent, bg=T.PANEL)
    block.pack(fill="x")
    app.lbl_device = tk.Label(block, text="渲染方式", bg=T.PANEL, fg=T.MUTED,
                              font=T.F_BODY, anchor="e")
    app.lbl_device.pack(side="left", padx=(0, 8))
    app.dev_group = W.RadioGroup(app.render_mode)
    app.dev_group.on_change = app._on_device_change
    app.rb_cpu = app.dev_group.add(W.Radio(block, "CPU", app.dev_group, "CPU"))
    app.rb_cpu.pack(side="left")
    app.rb_gpu = app.dev_group.add(W.Radio(block, "GPU", app.dev_group, "GPU"))
    app.rb_gpu.pack(side="left", padx=(14, 0))
    W.Tooltip(app.rb_cpu, "CPU：用处理器算，最稳，速度看核心数")
    W.Tooltip(app.rb_gpu,
              "GPU：用显卡算（默认）\n"
              "需要 Blender 偏好设置里启用 CUDA / OptiX / HIP 等后端；\n"
              "检测不到可用后端会自动退回 CPU 并提示。EEVEE 本来就只用 GPU。")


def build_timer_box(app, parent):
    """定时关闭：整块框起来，勾选框只控制框内的「方式 / 时间」。"""
    T, W = app.T, app.W
    box_bg = T.mix(T.PANEL, T.BG, 0.45)
    app.timer_box = tk.Frame(parent, bg=box_bg, highlightbackground=T.BORDER,
                             highlightcolor=T.BORDER, highlightthickness=1)
    app.timer_box.pack(fill="x", pady=(10, 0))
    inner = tk.Frame(app.timer_box, bg=box_bg)
    inner.pack(fill="x", padx=10, pady=(7, 9))

    app.chk_timer = W.CheckBox(inner, "定时关闭面板", value=False,
                               command=app._on_timer_toggle, bg=box_bg)
    app.chk_timer.pack(anchor="w")

    grid = tk.Frame(inner, bg=box_bg)
    grid.pack(fill="x", pady=(8, 0))
    grid.columnconfigure(0, minsize=64)
    grid.columnconfigure(1, weight=1)

    app.lbl_mode = _prop_label(app, grid, 0, "方式", box_bg)
    build_mode_row(app, grid, 0, box_bg)
    build_abs_row(app, grid, 1, box_bg)
    build_rel_row(app, grid, 2, box_bg)


def _prop_label(app, grid, row, text, bg):
    lbl = tk.Label(grid, text=text, bg=bg, fg=app.T.MUTED, font=app.T.F_BODY,
                   anchor="e")
    lbl.grid(row=row, column=0, sticky="e", padx=(0, 8))
    return lbl


def build_mode_row(app, grid, row, bg):
    T, W = app.T, app.W
    app.radio_row = tk.Frame(grid, bg=bg)
    app.radio_row.grid(row=row, column=1, sticky="w")
    app.radio_group = W.RadioGroup("absolute")
    app.radio_group.on_change = app._on_mode_change
    app.rb_abs = app.radio_group.add(
        W.Radio(app.radio_row, "绝对", app.radio_group, "absolute", bg=bg))
    app.rb_abs.pack(side="left")
    app.rb_rel = app.radio_group.add(
        W.Radio(app.radio_row, "相对", app.radio_group, "relative", bg=bg))
    app.rb_rel.pack(side="left", padx=(14, 0))
    W.Tooltip(app.rb_abs,
              "绝对：以开始渲染的时刻为基准\n到点自动停止渲染并关闭 Blender（邻近的时间＝10 分钟）")
    W.Tooltip(app.rb_rel,
              "相对：以开始渲染前排好的队列为基准\n第 N 个任务渲染完成后再过 10 分钟，自动关闭 Blender")


def build_abs_row(app, grid, row, bg):
    T, W = app.T, app.W
    app.abs_row = tk.Frame(grid, bg=bg)
    app.abs_row.grid(row=row, column=1, sticky="w", pady=(6, 0))
    left = tk.Label(app.abs_row, text="渲染开始后", bg=bg, fg=T.MUTED,
                    font=T.F_BODY)
    right = tk.Label(app.abs_row, text="分钟停止渲染并关闭 Blender", bg=bg,
                     fg=T.MUTED, font=T.F_BODY)
    app.abs_labels = [left, right]
    left.pack(side="left")
    app.spin_abs = W.Stepper(app.abs_row, value=10, minimum=1, maximum=600, bg=bg)
    app.spin_abs.pack(side="left", padx=6)
    right.pack(side="left")


def build_rel_row(app, grid, row, bg):
    T, W = app.T, app.W
    app.rel_row = tk.Frame(grid, bg=bg)
    app.rel_row.grid(row=row, column=1, sticky="w", pady=(6, 0))
    left = tk.Label(app.rel_row, text="第", bg=bg, fg=T.MUTED, font=T.F_BODY)
    right = tk.Label(app.rel_row, text="个任务完成后，10 分钟关闭", bg=bg,
                     fg=T.MUTED, font=T.F_BODY)
    app.rel_labels = [left, right]
    left.pack(side="left")
    app.spin_rel = W.Stepper(app.rel_row, value=1, minimum=1, maximum=99, bg=bg)
    app.spin_rel.pack(side="left", padx=6)
    right.pack(side="left")


def build_skin(app, outer):
    """外观：每个皮肤一个按钮，点了立即套用。"""
    T, W = app.T, app.W
    sec = W.Section(outer, "外观", opened=False, on_toggle=app._fit_height)
    sec.pack(fill="x", pady=(6, 0))
    app.sec_skin = sec
    body = sec.body

    row = tk.Frame(body, bg=T.PANEL)
    row.pack(fill="x")
    app.btn_skin = {}
    for key, (label, desc) in skins.SKINS.items():
        btn = W.TextButton(row, label, primary=(key == app.skin),
                           command=lambda k=key: app._request_skin(k), tip=desc)
        btn.pack(side="left", padx=(0, 6))
        app.btn_skin[key] = btn
    app.lbl_skin = tk.Label(
        body, text=f"当前：{skins.SKINS[app.skin][0]} · 点按钮立即套用",
        bg=T.PANEL, fg=T.DIM, font=T.F_SMALL, anchor="w")
    app.lbl_skin.pack(fill="x", pady=(6, 0))


def build_status(app):
    """底部状态栏：左边一句话，右边倒计时。"""
    T = app.T
    app._status_wrap = tk.Frame(app.root, bg=T.STATUS_BG, highlightthickness=1,
                                highlightbackground=T.BORDER_SOFT)
    app._status_wrap.pack(fill="x", side="bottom")
    app.status = tk.Label(app._status_wrap, text="就绪", bg=T.STATUS_BG, fg=T.MUTED,
                          font=T.F_SMALL, anchor="w")
    app.status.pack(side="left", padx=10, pady=4)
    app.timer_lbl = tk.Label(app._status_wrap, text="", bg=T.STATUS_BG, fg=T.ORANGE,
                             font=T.F_SMALL, anchor="e")
    app.timer_lbl.pack(side="right", padx=10, pady=4)


def build_all(app):
    """一次装完所有面板（App._build_ui 调用）。"""
    outer = build_outer(app)
    build_queue(app, outer)
    build_where(app, outer)
    build_settings(app, outer)
    build_skin(app, outer)
    build_status(app)
