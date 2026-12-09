"""定时关闭的界面逻辑：勾选、方式切换、控件可用状态。

真正的计时与到点关停在 engine.RenderEngine 里，这里只管界面表现。
"""


def on_timer_toggle(app, _value=None):
    """勾选/取消「定时关闭面板」：整块的单选与数字框跟着变灰。"""
    for r in (app.rb_abs, app.rb_rel):
        r.set_enabled(app.chk_timer.value)
    apply_mode_state(app)


def on_mode_change(app, _mode=None):
    """绝对 / 相对切换。"""
    apply_mode_state(app)


def apply_mode_state(app):
    """按「是否勾选 + 哪种方式」决定哪些控件可用、哪些变灰。"""
    T = app.T
    enabled = bool(app.chk_timer.value)
    mode = app.radio_group.value
    abs_on = enabled and mode == "absolute"
    rel_on = enabled and mode == "relative"
    app.spin_abs.set_enabled(abs_on)
    app.spin_rel.set_enabled(rel_on)
    app.lbl_mode.configure(fg=T.MUTED if enabled else T.DIM)
    for lbl in app.abs_labels:
        lbl.configure(fg=T.MUTED if abs_on else T.DIM)
    for lbl in app.rel_labels:
        lbl.configure(fg=T.MUTED if rel_on else T.DIM)
