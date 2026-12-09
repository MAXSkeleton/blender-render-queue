"""皮肤装配：切换外观时重建界面但保留当前设置。

两套皮肤只差外观（配色 + STYLE），功能由 skins/controls.py 统一提供，
所以这里只负责「换一套 theme/widgets，然后把界面重建一遍」。
"""

import skins


def request(app, name):
    """延后一拍再换：避免在按钮自己的点击事件里把按钮销毁掉。"""
    if name == app.skin or name not in skins.SKINS:
        return
    app.root.after(1, lambda: apply(app, name))


def apply(app, name):
    if name == app.skin or name not in skins.SKINS:
        return
    state = app._snapshot_ui()
    app.skin = name
    app._save_skin_name(name)

    for w in (getattr(app, "_outer", None), getattr(app, "_status_wrap", None)):
        if w is not None:
            w.destroy()

    app.T, app.W = skins.load(name)
    app._status_font = app.T.font_obj(8)
    app.root.configure(bg=app.T.BG)
    app._apply_icon()
    app._build_ui()
    app._restore_ui(state)
    app._status(f"外观已切换为「{skins.SKINS[name][0]}」")
