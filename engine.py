"""渲染引擎：找 Blender、顺序渲染、任务间隔、定时关闭。

对外只暴露 RenderEngine：start() 开跑，stop() 中止，事件通过 events 队列回传
（app 侧用 after 轮询，避免在子线程里碰 Tk）。
"""
import os
import queue as pyqueue
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field

INTERVAL_S = 10.0          # 两个任务之间的间隔
RELATIVE_DELAY_S = 600.0   # 相对模式：到达指定序号后延迟 10 分钟
CREATE_NO_WINDOW = 0x08000000

_RANGE_RE = re.compile(r"DSHRANGE\s+(-?\d+)\s+(-?\d+)")
_FRA_RE = re.compile(r"^DSHFRAME\s+(\d+)|^Fra:(\d+)|\|\s*Rendering frame\s+(\d+)")
_SAVED_RE = re.compile(r"^Saved:\s+'([^']+)'")
_DEV_RE = re.compile(r"^DSHDEV\s+(CPU|GPU|GPU-ONLY|FALLBACK)\s*(\S*)")

from core.state import Task
from core.finder import (  # noqa: F401  （对 app 保持原有接口）
    CONFIG_PATH, STORAGE_DIR, find_blender, save_blender_path, discover_blenders,
    _exe_version, _version_from_path, _registry_dirs, _steam_and_program_dirs,
    _desktop_dirs, _lnk_target, _url_target, _start_menu_dirs, _app_paths_exe,
)

# --------------------------------------------------------------------------
# 引擎
# --------------------------------------------------------------------------
class RenderEngine:
    def __init__(self, blender_exe, device="GPU"):
        self.blender = blender_exe
        self.device = "GPU" if str(device).upper() == "GPU" else "CPU"
        self.events = pyqueue.Queue()
        self._stop = threading.Event()
        self._thread = None
        self._proc = None
        self._mode = "off"           # off / absolute / relative
        self._abs_minutes = 10
        self._rel_index = 0
        self._deadline = None
        self._shutdown_reason = None

    # -- 状态 ---------------------------------------------------------
    @property
    def running(self):
        return bool(self._thread and self._thread.is_alive())

    def _emit(self, kind, **kw):
        kw["kind"] = kind
        self.events.put(kw)

    # -- 启停 ---------------------------------------------------------
    def start(self, tasks, mode="off", abs_minutes=10, rel_index=0):
        if self.running:
            return False
        self._stop.clear()
        self._mode = mode
        self._abs_minutes = max(0.05, float(abs_minutes))
        self._rel_index = int(rel_index)
        self._deadline = None
        self._shutdown_reason = None
        snapshot = [(t.uid, t.blend, t.out, t.name) for t in tasks]
        self._thread = threading.Thread(target=self._run, args=(snapshot,), daemon=True)
        self._thread.start()
        return True

    def stop(self, reason="user"):
        self._shutdown_reason = reason
        self._stop.set()
        self._kill()

    # -- 进程 ---------------------------------------------------------
    def _kill(self):
        proc = self._proc
        if not proc or proc.poll() is not None:
            return
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, creationflags=CREATE_NO_WINDOW)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def _build_cmd(self, blend, out_dir, stem):
        prefix = os.path.join(out_dir, stem + "_####")
        # 帧进度走 stderr（无缓冲），避免 Blender 把 stdout 攒成 4KB 才吐。
        # 渲染设备是「设置 → 渲染方式」选的：.blend 里存的是作者那台机器的选择，
        # 别人的工程常常是 GPU Compute，所以每次渲染前按我们的选择改一遍。
        want = "GPU" if self.device == "GPU" else "CPU"
        expr = "\n".join([
            "import bpy, sys",
            "_sc = bpy.context.scene",
            "print('DSHRANGE', _sc.frame_start, _sc.frame_end, flush=True)",
            "_eng = str(getattr(_sc.render, 'engine', '') or '')",
            "_want = %r" % want,
            "if _eng == 'CYCLES':",
            "    _prefs = None",
            "    _gpus = []",
            "    _types = ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL')",
            "    try:",
            "        _prefs = bpy.context.preferences.addons['cycles'].preferences",
            "    except Exception:",
            "        _prefs = None",
            "    if _want == 'GPU' and _prefs is not None:",
            "        for _t in _types:",        # 没配置过后端时逐个试，能用哪个算哪个
            "            try:",
            "                _prefs.compute_device_type = _t",
            "                _prefs.get_devices()",
            "                _gpus = [d for d in _prefs.devices if d.type != 'CPU']",
            "            except Exception:",
            "                _gpus = []",
            "            if _gpus:",
            "                break",
            "    if _gpus:",
            "        for _d in _gpus: _d.use = True",
            "        _sc.cycles.device = 'GPU'",
            "        print('DSHDEV GPU', _prefs.compute_device_type, flush=True)",
            "    else:",
            "        try:",
            "            _sc.cycles.device = 'CPU'",
            "            if _prefs is not None:",
            "                _prefs.compute_device_type = 'NONE'",
            "                _prefs.get_devices()",
            "                for _d in _prefs.devices: _d.use = False",
            "        except Exception as _exc:",
            "            print('DSHDEVWARN', repr(_exc), flush=True)",
            "        print('DSHDEV FALLBACK' if _want == 'GPU' else 'DSHDEV CPU',",
            "              flush=True)",
            "elif _eng:",
            "    print('DSHDEV GPU-ONLY', _eng, flush=True)",
            "def _dsh_frame(scene, layer=None):",
            "    sys.stderr.write('DSHFRAME %d\\n' % scene.frame_current)",
            "    sys.stderr.flush()",
            "bpy.app.handlers.render_write.append(_dsh_frame)",
        ])
        return [self.blender, "-b", blend, "-noaudio",
                "--python-expr", expr, "-o", prefix, "-a"]

    # -- 主循环 -------------------------------------------------------
    def _run(self, snapshot):
        total = len(snapshot)
        self._emit("started", total=total)
        started_at = time.time()
        if self._mode == "absolute":
            self._deadline = started_at + self._abs_minutes * 60.0
            self._emit("timer", mode="absolute", left=self._abs_minutes * 60.0,
                       note=f"绝对模式：{self._abs_minutes:g} 分钟后停止渲染并关闭 Blender")

        completed = failed = 0
        for i, (uid, blend, out_dir, name) in enumerate(snapshot):
            if self._stop.is_set():
                break
            if i > 0 and not self._wait(INTERVAL_S, "interval"):
                break
            if self._gate():
                break
            ok = self._render_one(i, uid, blend, out_dir, name, total)
            if self._stop.is_set():
                break
            if ok:
                completed += 1
            else:
                failed += 1
            if self._mode == "relative" and self._rel_index == i + 1:
                self._deadline = time.time() + RELATIVE_DELAY_S
                self._emit("timer", mode="relative", left=RELATIVE_DELAY_S,
                           note=f"第 {i + 1} 个任务已完成，10 分钟后停止渲染并关闭 Blender")

        # 队列正常结束（不是因为定时/手停）
        if not self._stop.is_set():
            self._wait_for_deadline_if_any()
            if not self._stop.is_set():
                self._emit("finished", completed=completed, failed=failed,
                           elapsed=time.time() - started_at, reason="queue")
                return
        self._emit("finished", completed=completed, failed=failed,
                   elapsed=time.time() - started_at,
                   reason=self._shutdown_reason or "user")

    def _wait_for_deadline_if_any(self):
        """队列提前跑完，但还有定时关闭的截止时间在走 —— 等到点再关。"""
        if self._deadline is None:
            return
        while not self._stop.is_set():
            left = self._deadline - time.time()
            if left <= 0:
                self._shutdown_reason = self._mode
                self._emit("shutdown", reason=self._mode)
                self._stop.set()
                return
            self._emit("timer", mode=self._mode, left=left, note="队列已完成，等待定时关闭")
            time.sleep(min(1.0, left))

    def _gate(self):
        """检查是否到点关 Blender。"""
        if self._deadline is None:
            return False
        left = self._deadline - time.time()
        if left <= 0:
            self._shutdown_reason = self._mode
            self._emit("shutdown", reason=self._mode)
            self._stop.set()
            self._kill()
            return True
        self._emit("timer", mode=self._mode, left=left, note=None)
        return False

    def _wait(self, seconds, kind):
        end = time.time() + seconds
        while time.time() < end:
            if self._stop.is_set():
                return False
            if self._gate():
                return False
            left = end - time.time()
            self._emit(kind, left=left, total=seconds)
            time.sleep(min(0.25, max(0.02, left)))
        return True

    def _render_one(self, index, uid, blend, out_dir, name, total):
        self._emit("task_start", uid=uid, index=index, total=total, name=name)
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as exc:
            self._emit("task_done", uid=uid, ok=False, msg=f"输出目录不可用：{exc}")
            return False

        cmd = self._build_cmd(blend, out_dir, name)
        try:
            proc = subprocess.Popen(
                cmd, cwd=os.path.dirname(blend) or None,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=CREATE_NO_WINDOW)
        except Exception as exc:
            self._emit("task_done", uid=uid, ok=False, msg=f"启动 Blender 失败：{exc}")
            return False

        self._proc = proc
        line_q = pyqueue.Queue()

        def reader():
            # Blender 的进度是 "\r" 刷新、不是换行，必须按字符切，否则收不到帧进度
            buf = []
            try:
                while True:
                    ch = proc.stdout.read(1)
                    if not ch:
                        break
                    if ch in "\r\n":
                        if buf:
                            line_q.put("".join(buf))
                            buf = []
                        continue
                    buf.append(ch)
            except Exception:
                pass
            if buf:
                line_q.put("".join(buf))
            line_q.put(None)

        threading.Thread(target=reader, daemon=True).start()

        start_f = end_f = 0
        done_lines = []
        cancelled = False
        while True:
            if self._stop.is_set():
                cancelled = True
                self._kill()
                break
            if self._gate():
                cancelled = True
                break
            try:
                line = line_q.get(timeout=0.1)
            except pyqueue.Empty:
                if proc.poll() is not None and line_q.empty():
                    break
                continue
            if line is None:
                break
            line = line.rstrip("\r\n")
            done_lines.append(line)
            if len(done_lines) > 4000:
                del done_lines[:1000]
            m = _RANGE_RE.search(line)
            if m:
                start_f, end_f = int(m.group(1)), int(m.group(2))
                self._emit("task_range", uid=uid, start=start_f, end=end_f)
                continue
            m = _DEV_RE.match(line)
            if m:
                mode = m.group(1).lower()
                self._emit("device", uid=uid, mode=mode,
                           cpu=(mode == "cpu"), engine=m.group(2))
                continue
            m = _FRA_RE.search(line)
            if m and end_f:
                frame = int(m.group(1) or m.group(2) or m.group(3))
                span = max(1, end_f - start_f + 1)
                prog = max(0.0, min(1.0, (frame - start_f + 1) / span))
                self._emit("task_progress", uid=uid, frame=frame, progress=prog)
            m = _SAVED_RE.match(line)
            if m:
                self._emit("task_saved", uid=uid, path=m.group(1))

        try:
            code = proc.wait(timeout=20)
        except Exception:
            code = -1
        self._proc = None

        if cancelled:
            self._emit("task_done", uid=uid, ok=False, cancelled=True)
            return False
        if code == 0:
            self._emit("task_done", uid=uid, ok=True)
            return True
        tail = "\n".join(done_lines[-6:])
        self._emit("task_done", uid=uid, ok=False, msg=f"Blender 退出码 {code}\n{tail}")
        return False
