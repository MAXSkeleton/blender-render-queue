"""Blender 渲染队列 —— 主窗口。

外观由 skins 包提供：每套外观自带 theme（配色）和 widgets（自绘控件），
在「外观」面板里点按钮即可整套切换（切换时会重建界面，队列与设置保持不变）。
"""
import ctypes
import os
import sys
import threading
import time
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
except Exception as exc:      # 极少数精简版 Python 不带 Tkinter
    ctypes.windll.user32.MessageBoxW(
        None,
        "这个 Python 里没有 Tkinter，界面画不出来。\n"
        "请到 python.org 下载官方版 Python 3 安装（不要用精简版），再运行一次。\n\n"
        f"详细信息：{exc}",
        "Blender 渲染队列", 0x10)
    raise SystemExit(1)

import engine as E
import render_ctl
import sections
import skin_switch
import skins
import timer_logic

POLL_BUSY_MS = 60        # 渲染中/有事件时的轮询间隔
POLL_IDLE_MS = 200       # 空闲时降到 5Hz，少占 CPU
REDRAW_MIN_MS = 120      # 整表重绘的最小间隔
SCAN_TTL_S = 300         # 扫描结果缓存 5 分钟

SKIN_FILE = os.path.join(E.STORAGE_DIR, "skin.txt")


def load_skin_name():
    """读上次选的外观；读不到或名字不认识就用默认。"""
    try:
        with open(SKIN_FILE, encoding="utf-8") as f:
            name = f.read().strip()
    except Exception:
        return skins.DEFAULT
    return name if name in skins.SKINS else skins.DEFAULT


def save_skin_name(name):
    try:
        with open(SKIN_FILE, "w", encoding="utf-8") as f:
            f.write(name)
    except Exception:
        pass


DEVICE_FILE = os.path.join(E.STORAGE_DIR, "device.txt")
DEVICES = ("CPU", "GPU")


def load_device():
    """读上次选的渲染方式；没选过就是 GPU（默认）。"""
    try:
        with open(DEVICE_FILE, encoding="utf-8") as f:
            name = f.read().strip().upper()
    except Exception:
        return "GPU"
    return name if name in DEVICES else "GPU"


def save_device(name):
    try:
        with open(DEVICE_FILE, "w", encoding="utf-8") as f:
            f.write(name)
    except Exception:
        pass


def _enable_dark_titlebar(root):
    """Windows 10/11：把标题栏也压成深色，避免白条破坏整体观感。"""
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value),
                                                       ctypes.sizeof(value))
    except Exception:
        pass


def _fmt(seconds):
    seconds = max(0, int(seconds + 0.5))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def _set_icon(root, T):
    """画一个 32x32 的任务栏图标：强调色圆角方块 + 播放三角。"""
    try:
        img = tk.PhotoImage(width=32, height=32)
        img.put(T.BG, to=(0, 0, 32, 32))
        cx = cy = 0
        for y in range(32):
            for x in range(32):
                # 圆角方块
                if 3 <= x <= 28 and 3 <= y <= 28:
                    cx = min(max(x, 6), 25)
                    cy = min(max(y, 6), 25)
                if (x - cx) ** 2 + (y - cy) ** 2 <= 16:
                    img.put(T.ACCENT, (x, y))
        for y in range(10, 22):
            half = (y - 10) if y < 16 else (21 - y)
            for x in range(12, 12 + max(0, half + 3)):
                img.put(T.ON_MARK, (x, y))
        root.iconphoto(True, img)
        root._icon_ref = img
    except Exception:
        pass


class App:
    def __init__(self, root):
        self.root = root
        self.tasks = []
        self.next_uid = 1
        self.dirty = False
        try:
            self.blender = E.find_blender()
        except Exception:      # 盘符/注册表枚举在某些机器上会抛，不能带崩启动
            self.blender = ""
        self.render_mode = load_device()          # "GPU"（默认）/ "CPU"
        self.engine = E.RenderEngine(self.blender, self.render_mode)
        self.device_cpu = True       # 喂给状态栏：上一次任务实际用的设备
        self.device_engine = ""
        self.device_tag = self.render_mode
        self._scan_cache = None      # (时间戳, 结果)
        self._scan_result = None     # 后台线程写、主线程取
        self._scanning = False
        self._last_redraw = 0.0
        self.skin = load_skin_name()
        self.T, self.W = skins.load(self.skin)
        self._status_font = self.T.font_obj(8)
        self.shown_once = False
        self._closing = False
        self._status_text = "就绪"

        root.title("Blender 渲染队列")
        root.configure(bg=self.T.BG)
        root.geometry("560x612")
        root.minsize(520, 560)
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        _set_icon(root, self.T)
        _enable_dark_titlebar(root)

        self._build_ui()
        self.root.after(80, self._pump)
        self._report_blender()

    # ------------------------------------------------------------------
    # 界面
    # ------------------------------------------------------------------
    def _build_ui(self):
        sections.build_all(self)
        self._sync_controls()
        self.queue.set_tasks(self._view_tasks())
        self._fit_height()

    def _fit_height(self, *_a):
        """面板展开后内容装不下时，自动把窗口撑高一点（只撑高，不缩回去）。"""
        try:
            self.root.update_idletasks()
            limit = max(560, min(int(self.root.winfo_screenheight() * 0.90),
                                 self.root.winfo_screenheight() - 140))
            need = min(self._outer.winfo_reqheight() +
                       self._status_wrap.winfo_reqheight() + 10, limit)
            if need > self.root.winfo_height():
                self.root.geometry(f"{self.root.winfo_width()}x{need}")
                # 撑完再量一次：Tk 的 reqheight 有时晚一个 idle 才更新
                self.root.update_idletasks()
                again = min(self._outer.winfo_reqheight() +
                            self._status_wrap.winfo_reqheight() + 10, limit)
                if again > self.root.winfo_height():
                    self.root.geometry(f"{self.root.winfo_width()}x{again}")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 默认运行程序
    # ------------------------------------------------------------------
    def _show_current_blender(self):
        """启动时先把配置里记住的版本显示出来，不必等用户点开。"""
        if self.blender and os.path.isfile(self.blender):
            ver = (E._exe_version(self.blender) or E._version_from_path(self.blender)
                   or "未知版本")
            self.drop_blender.set_preview(f"Blender {ver}", self.blender)
            self.lbl_where.configure(
                text="已记住这个版本（blender_path.txt），下次启动继续用；点下拉框可以换。",
                fg=self.T.DIM)
        else:
            self.drop_blender.set_preview("还没有选定 Blender", "",
                                          note="还没有选定 Blender")
            self.lbl_where.configure(text="没找到已安装的 Blender，点下拉框扫描本机。",
                                     fg=self.T.ERR)

    def scan_blenders(self, force=False):
        """扫本机安装的 Blender（桌面快捷方式优先）。

        磁盘/注册表扫描放到后台线程，界面不卡；结果缓存 5 分钟，
        重复点开下拉框直接复用。
        """
        now = time.monotonic()
        cached = self._scan_cache
        if cached and (now - cached[0] < SCAN_TTL_S) and not force:
            self._apply_scan(cached[1], quiet=True)
            return
        if cached:                      # 有旧结果先顶上，扫描完再换
            self._apply_scan(cached[1], quiet=True)
        if self._scanning:
            return
        self._scanning = True
        if not cached:
            self.lbl_where.configure(text="正在扫描本机安装的 Blender…", fg=self.T.MUTED)

        def work():
            try:
                found = E.discover_blenders()
            except Exception:
                found = []
            self._scan_result = found       # 只赋值，不碰 Tk；由 _pump 取走

        threading.Thread(target=work, daemon=True).start()

    def _finish_scan(self, found):
        self._scanning = False
        self._scan_cache = (time.monotonic(), found)
        self._apply_scan(found)

    def _apply_scan(self, found, quiet=False):
        items = [{"label": f"Blender {f['version']}", "sub": f["source"],
                  "path": f["path"], "value": f["path"]} for f in found]
        self.drop_blender.set_items(items)
        if self.blender:
            self.drop_blender.set_selected_path(self.blender)
        if found:
            if not quiet:
                self.lbl_where.configure(
                    text=f"扫到 {len(found)} 个 Blender；选中的会写进 blender_path.txt，"
                         f"下次启动继续用。", fg=self.T.DIM)
                self._status(f"扫到 {len(found)} 个 Blender，点下拉框选择默认运行程序")
        else:
            self.lbl_where.configure(
                text="没扫到 Blender。装好后点右侧刷新；开始渲染时也能手动指定一次。",
                fg=self.T.ERR)
            self._status("没有扫到 Blender，点右侧刷新重试")
        return items

    def _on_blender_pick(self, item):
        path = item.get("path")
        if not path:
            return
        self.blender = path
        self.engine.blender = path
        E.save_blender_path(path)
        self.lbl_where.configure(text=f"已设为默认：{path}", fg=self.T.DIM)
        if self.engine.running:
            self._status(f"默认运行程序：{item.get('label', path)}（下一轮生效）")
        else:
            self._status(f"默认运行程序：{item.get('label', path)}")

    # ------------------------------------------------------------------
    # 外观切换
    # ------------------------------------------------------------------
    def _request_skin(self, name):
        skin_switch.request(self, name)

    def apply_skin(self, name):
        skin_switch.apply(self, name)

    def _save_skin_name(self, name):
        try:
            with open(SKIN_FILE, "w", encoding="utf-8") as f:
                f.write(name)
        except OSError:
            pass

    def _persist_device(self, name):
        save_device(name)

    def _apply_icon(self):
        _set_icon(self.root, self.T)

    def _snapshot_ui(self):
        """记下当前界面上的设置，切换外观后原样恢复。"""
        return {
            "timer": bool(self.chk_timer.value),
            "mode": self.radio_group.value,
            "device": self.dev_group.value if hasattr(self, "dev_group") else self.render_mode,
            "abs": self.spin_abs.get(),
            "rel": self.spin_rel.get(),
            # 只记标题和状态：重建后 Section 都是新对象，不能直接拿旧引用
            "open": {s.title: s.opened for s in (self.sec_queue, self.sec_where,
                                                 self.sec_set, self.sec_skin)},
            "status": self._status_text,
            "timer_text": self.timer_lbl.cget("text"),
        }

    def _restore_ui(self, state):
        self.chk_timer.value = state["timer"]
        self.chk_timer._draw()
        self.radio_group.value = state["mode"]
        for r in (self.rb_abs, self.rb_rel):
            r._draw()
        if hasattr(self, "dev_group") and state.get("device"):
            self.dev_group.value = state["device"]
            self.render_mode = "GPU" if state["device"] == "GPU" else "CPU"
            self.engine.device = self.render_mode
            for r in (self.rb_cpu, self.rb_gpu):
                r._draw()
        self._force_set(self.spin_abs, state["abs"])
        self._force_set(self.spin_rel, state["rel"])
        self.spin_rel.set_max(max(1, len(self.tasks)))
        self._on_timer_toggle()
        for sec in (self.sec_queue, self.sec_where, self.sec_set, self.sec_skin):
            if sec.opened != state["open"].get(sec.title, sec.opened):
                sec.toggle()
        self.timer_lbl.configure(text=state["timer_text"])
        self._sync_controls()
        self.queue.set_tasks(self._view_tasks())
        self._status(state["status"])

    @staticmethod
    def _force_set(spin, value):
        """数字框被禁用时 set() 会直接返回，这里用控件自己的接口临时放开再写回去。"""
        was = spin.enabled
        if not was:
            spin.set_enabled(True)
        spin.set(value)
        if not was:
            spin.set_enabled(False)

    # ------------------------------------------------------------------
    # 数据
    # ------------------------------------------------------------------
    def _view_tasks(self):
        return [{"uid": t.uid, "name": t.name, "blend": t.blend, "out": t.out,
                 "status": t.status, "progress": t.progress} for t in self.tasks]

    def _refresh(self, keep_scroll=True):
        top = self.queue.canvas.yview()[0] if keep_scroll else 0.0
        self.queue.set_tasks(self._view_tasks())
        if keep_scroll:
            self.queue.canvas.yview_moveto(top)
        self.spin_rel.set_max(max(1, len(self.tasks)))
        self._sync_controls()

    def _sync_controls(self):
        running = self.engine.running
        self.queue.drag_enabled = not running      # 渲染中不允许改顺序（本轮顺序已快照）
        if running:
            self._set_start_text("停止", "stop")
            self.btn_start.set_primary(False)
        else:
            self._set_start_text("开始渲染", "play")
            self.btn_start.set_primary(True)
        if self.tasks or running:
            self.btn_start.pack(side="right")
        else:
            self.btn_start.pack_forget()
        self.btn_add.set_enabled(not running)
        self.btn_clear.set_enabled(not running and bool(self.tasks))
        self._apply_mode_state()

    def _set_start_text(self, text, icon):
        """只有「原版」的按钮支持换图标，「原生」那版保持纯文字。"""
        if hasattr(self.btn_start, "set_icon"):
            self.btn_start.set_text(text, icon=icon)
        else:
            self.btn_start.set_text(text)

    def _on_timer_toggle(self, _value=None):
        timer_logic.on_timer_toggle(self, _value)

    def _on_mode_change(self, _mode=None):
        timer_logic.on_mode_change(self, _mode)

    def _on_device_change(self, value=None):
        render_ctl.set_device(self, value)

    def _apply_mode_state(self):
        timer_logic.apply_mode_state(self)

    # ------------------------------------------------------------------
    # 任务操作
    # ------------------------------------------------------------------
    def add_task(self):
        if self.engine.running:
            return
        blend = filedialog.askopenfilename(
            parent=self.root, title="选择要渲染的 .blend 文件",
            filetypes=[("Blender 工程", "*.blend"), ("所有文件", "*.*")])
        if not blend:
            return
        out = filedialog.askdirectory(
            parent=self.root, title="选择这个任务的渲染输出位置",
            initialdir=os.path.dirname(blend))
        if not out:
            return
        self._append_task(blend, out)

    def _append_task(self, blend, out_dir):
        task = E.Task(uid=self.next_uid, blend=os.path.normpath(blend),
                      out=os.path.normpath(out_dir))
        self.next_uid += 1
        self.tasks.append(task)
        self._refresh(keep_scroll=False)
        self._status(f"已添加：{task.name}（第 {len(self.tasks)} 个）")

    def delete_task(self, uid):
        if self.engine.running:
            return
        self.tasks = [t for t in self.tasks if t.uid != uid]
        self._refresh()
        self._status("已删除 1 个任务" if self.tasks else "队列已清空")

    def reorder_tasks(self, uids):
        """列表里拖完顺序后回调：按新顺序重排 self.tasks（序号随之重算）。"""
        if self.engine.running:
            return
        rank = {uid: i for i, uid in enumerate(uids)}
        if len(rank) != len(self.tasks):
            return
        self.tasks.sort(key=lambda t: rank.get(t.uid, len(rank)))
        self._refresh()
        if self.tasks:
            self._status(f"顺序已调整 · 共 {len(self.tasks)} 个任务")

    def clear_all(self):
        if self.engine.running or not self.tasks:
            return
        if not messagebox.askyesno("删除全部", f"确定删除队列里的 {len(self.tasks)} 个任务吗？",
                                   parent=self.root):
            return
        self.tasks.clear()
        self._refresh(keep_scroll=False)
        self._status("队列已清空")

    def change_output(self, uid):
        if self.engine.running:
            return
        task = next((t for t in self.tasks if t.uid == uid), None)
        if not task:
            return
        out = filedialog.askdirectory(parent=self.root, title="更换渲染输出位置",
                                      initialdir=task.out or None)
        if out:
            task.out = os.path.normpath(out)
            self._refresh()
            self._status(f"{task.name} 的输出位置已更新")

    # ------------------------------------------------------------------
    # 渲染
    # ------------------------------------------------------------------
    def toggle_render(self):
        render_ctl.toggle(self)

    def pick_blender_exe(self):
        return render_ctl.pick_exe(self)

    def _ensure_blender(self):
        return render_ctl.ensure(self)

    def _report_blender(self):
        render_ctl.report(self)

    # ------------------------------------------------------------------
    # 事件泵
    # ------------------------------------------------------------------
    def _pump(self):
        if self._closing or not self.root.winfo_exists():
            return
        self.shown_once = True
        if self._scan_result is not None:
            found, self._scan_result = self._scan_result, None
            self._finish_scan(found)
        busy = self.engine.running
        try:
            while True:
                self._handle(self.engine.events.get_nowait())
                busy = True
        except Exception:
            pass
        if self.dirty:
            now = time.monotonic()
            if (now - self._last_redraw) * 1000 >= REDRAW_MIN_MS:
                self.dirty = False
                self._last_redraw = now
                self.queue.set_tasks(self._view_tasks())
            else:
                busy = True
        self.root.after(POLL_BUSY_MS if busy else POLL_IDLE_MS, self._pump)

    def _task(self, uid):
        return next((t for t in self.tasks if t.uid == uid), None)

    def _handle(self, ev):
        kind = ev.get("kind")
        if kind in ("started", "task_start", "device", "task_progress", "task_done"):
            self._handle_job(kind, ev)
        elif kind in ("interval", "timer", "shutdown", "finished"):
            self._handle_clock(kind, ev)

    # 单任务的生命周期
    def _handle_job(self, kind, ev):
        if kind == "started":
            self._status(f"开始渲染 · 共 {ev['total']} 个任务")
        elif kind == "task_start":
            self._on_task_start(ev)
        elif kind == "device":
            self._on_device_report(ev)
        elif kind == "task_progress":
            self._on_task_progress(ev)
        else:
            self._on_task_done(ev)

    def _on_task_start(self, ev):
        t = self._task(ev["uid"])
        if t:
            t.status = "rendering"
            t.progress = 0.0
        self._status(f"渲染中 {ev['index'] + 1}/{ev['total']}：{ev['name']}")
        self.dirty = True

    def _on_device_report(self, ev):
        # 引擎回报这次任务实际用的设备（渲染前按「渲染方式」改写并核对）
        mode = ev.get("mode") or ("cpu" if ev.get("cpu") else "gpu")
        self.device_cpu = mode == "cpu"
        self.device_engine = ev.get("engine") or ""
        if mode == "fallback":
            self.device_tag = "CPU"
            self._status("没检测到可用的 GPU 后端，已退回 CPU")
        elif mode == "gpu-only" and self.device_engine:
            self.device_tag = "GPU"
            self._status(f"{self.device_engine} 只能用 GPU，无法用 CPU")
        else:
            self.device_tag = "GPU" if mode == "gpu" else "CPU"

    def _on_task_progress(self, ev):
        t = self._task(ev["uid"])
        if t:
            t.progress = ev["progress"]
            t.frame = ev["frame"]
            total = len(self.tasks)
            idx = self.tasks.index(t) if t in self.tasks else 0
            self._status(f"渲染中 {idx + 1}/{total}：{t.name} · 帧 {ev['frame']}"
                         f"（{int(ev['progress'] * 100)}%）"
                         f" · {self.device_tag or 'CPU'}")
        if not self.queue.update_progress(ev["uid"], ev["progress"]):
            self.dirty = True

    def _on_task_done(self, ev):
        t = self._task(ev["uid"])
        if t and ev.get("ok"):
            name = t.name
            self.tasks = [x for x in self.tasks if x.uid != ev["uid"]]
            self._refresh()
            self._status(f"已完成并移出队列：{name}")
        elif t and ev.get("cancelled"):
            t.status = "pending"
            t.progress = 0.0
            self.dirty = True
        elif t:
            t.status = "failed"
            self.dirty = True
            msg = (ev.get("msg") or "").splitlines()[0][:80]
            self._status(f"失败：{t.name} · {msg}")

    # 间隔 / 倒计时 / 收尾
    def _handle_clock(self, kind, ev):
        if kind == "interval":
            self._status(f"任务间隔 · {ev['left']:.0f}s 后开始下一个")
        elif kind == "timer":
            self.timer_lbl.configure(text=f"定时关闭 {_fmt(ev['left'])}")
        elif kind == "shutdown":
            self._status("定时关闭：已停止渲染并关闭 Blender")
            self.timer_lbl.configure(text="已关闭")
        else:
            self._on_finished(ev)

    def _on_finished(self, ev):
        reason = ev.get("reason")
        if reason == "queue":
            self._status(f"队列完成 · 成功 {ev.get('completed', 0)} 个，"
                         f"失败 {ev.get('failed', 0)} 个")
        elif reason == "user":
            self._status("已停止")
        elif reason in ("absolute", "relative"):
            self._status("定时关闭：已停止渲染并关闭 Blender")
        self.timer_lbl.configure(text="")
        self.dirty = True
        self._refresh()
        self._sync_controls()

    def _status(self, text):
        self._status_text = text
        self.status.configure(text=self.T.ellipsis(self._status_font, text,
                                                   max(240, self.root.winfo_width() - 180)))

    # ------------------------------------------------------------------
    def _on_close(self):
        if self.engine.running:
            if not messagebox.askyesno("退出", "渲染还在进行，确定停止并退出吗？",
                                       parent=self.root):
                return
            self.engine.stop("user")
        self._closing = True
        self.root.destroy()


def _log_note(text):
    """只记一行诊断，不打扰用户。"""
    path = os.path.join(E.STORAGE_DIR, "crash.log")
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} 提示 =====\n"
                     f"frozen: {getattr(sys, 'frozen', False)}  exe: {sys.executable}\n"
                     f"{text}\n")
    except Exception:
        pass


def _log_crash(exc):
    """pythonw 没有控制台，出事先落盘再弹窗，不然用户只看到「什么都没发生」。"""
    import platform
    import traceback
    tb = traceback.format_exc()
    detail = "".join(traceback.format_exception_only(type(exc), exc)).strip() \
        or type(exc).__name__
    head = [
        f"time  : {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"frozen: {getattr(sys, 'frozen', False)}",
        f"exe   : {sys.executable}",
        f"cwd   : {os.getcwd()}",
        f"store : {E.STORAGE_DIR}",
        f"python: {sys.version.split()[0]} / {platform.platform()}",
    ]
    path = os.path.join(E.STORAGE_DIR, "crash.log")
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("===== 启动失败 =====\n" + "\n".join(head) + "\n" + tb + "\n")
    except Exception:
        path = "（日志没写成功）"
    try:
        ctypes.windll.user32.MessageBoxW(
            None,
            f"程序启动失败：\n{detail}\n\n详细信息已记到：\n{path}",
            "Blender 渲染队列", 0x10)
    except Exception:
        pass


def main():
    # 故意不声明 DPI 感知：让 Windows 整体缩放窗口，布局按 560x612 恒定，
    # 免得 125% 缩放下字体变大把面板撑破。
    root = tk.Tk()
    ui = App(root)
    started = time.time()
    root.mainloop()
    # 正常关窗也会走到这里；只在「几乎没显示过就退出」时记一笔，方便排查别人机器
    if not ui.shown_once and time.time() - started < 3:
        _log_note("窗口没能正常显示就退出了（用户没点关闭）")


if __name__ == "__main__":
    try:
        _code = main()
    except SystemExit:
        # 正常关窗（或 --help 之类）走 SystemExit，不是崩溃，绝不能弹「启动失败」
        raise
    except BaseException as exc:   # noqa: BLE001  —— 兜底，坏在别人电脑上也要说出原因
        _log_crash(exc)
        raise
    sys.exit(_code)
