"""找 Blender：环境变量 → 配置文件 → 注册表 → 常见安装位 → PATH，
以及扫描本机所有已安装版本（桌面快捷方式优先）。只做纯查询，不碰 Tk。"""

import os
import re
import shutil
import sys
import tempfile

if getattr(sys, "frozen", False):
    # 打包成 exe 后，配置落在 exe 旁边，而不是 PyInstaller 的临时解包目录
    PROJECT_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _try_writable(path):
    """真写一个探针文件，确认这个目录能落盘（只读/受保护目录会失败）。"""
    if not path:
        return False
    try:
        os.makedirs(path, exist_ok=True)
        probe = os.path.join(path, ".write_probe")
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def _storage_dir():
    """按可写性挑一个存配置的地方：程序目录 → LOCALAPPDATA → APPDATA → 临时目录。"""
    local = os.environ.get("LOCALAPPDATA")
    roaming = os.environ.get("APPDATA")
    home = os.path.expanduser("~")
    candidates = [
        PROJECT_DIR,
        os.path.join(local, "BlenderRenderQueue") if local else "",
        os.path.join(roaming, "BlenderRenderQueue") if roaming else "",
        os.path.join(home, ".blender-render-queue"),
        os.path.join(tempfile.gettempdir(), "BlenderRenderQueue"),
    ]
    for path in candidates:
        if _try_writable(path):
            return path
    return PROJECT_DIR


STORAGE_DIR = _storage_dir()
CONFIG_PATH = os.path.join(STORAGE_DIR, "blender_path.txt")


# --------------------------------------------------------------------------
# 找 Blender
# --------------------------------------------------------------------------
def _steam_and_program_dirs():
    out = []
    drives = [f"{d}:\\" for d in "CDEFGHIJ" if os.path.isdir(f"{d}:\\")]
    for d in drives:
        out.append(os.path.join(d, "SteamLibrary", "steamapps", "common", "Blender", "blender.exe"))
        out.append(os.path.join(d, "steam", "steamapps", "common", "Blender", "blender.exe"))
        out.append(os.path.join(d, "Program Files", "Blender Foundation", "Blender", "blender.exe"))
        base = os.path.join(d, "Program Files", "Blender Foundation")
        try:
            if os.path.isdir(base):
                for sub in sorted(os.listdir(base), reverse=True):
                    out.append(os.path.join(base, sub, "blender.exe"))
        except OSError:          # 权限受限的目录直接跳过，别让扫描把启动带崩
            pass
    return out


def _registry_dirs():
    found = []
    try:
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\BlenderFoundation\Blender") as key:
                    i = 0
                    while True:
                        try:
                            name = winreg.EnumKey(key, i)
                        except OSError:
                            break
                        with winreg.OpenKey(key, name) as sub:
                            try:
                                folder, _ = winreg.QueryValueEx(sub, "Install_Dir")
                                found.append(os.path.join(folder, "blender.exe"))
                            except OSError:
                                pass
                        i += 1
            except OSError:
                continue
    except Exception:
        pass
    return found


def find_blender():
    """按 环境变量 → 配置文件 → 注册表 → 常见安装位 → PATH 的顺序找。"""
    env = os.environ.get("BLENDER_EXE")
    if env and os.path.isfile(env):
        return env

    cfg = CONFIG_PATH
    if os.path.isfile(cfg):
        try:
            with open(cfg, "r", encoding="utf-8") as fh:
                line = fh.read().strip().strip('"')
            if line and os.path.isfile(line):
                return line
        except OSError:
            pass

    for path in _registry_dirs() + _steam_and_program_dirs():
        if path and os.path.isfile(path):
            return path

    which = shutil.which("blender")
    if which:
        return which
    return None


def _exe_version(path):
    """直接读 Windows 文件版本信息拿 Blender 版本号，不启动进程。"""
    try:
        import ctypes
        from ctypes import wintypes

        ver = ctypes.WinDLL("version")
        ver.GetFileVersionInfoSizeW.restype = wintypes.DWORD
        size = ver.GetFileVersionInfoSizeW(path, None)
        if not size:
            return ""
        buf = ctypes.create_string_buffer(size)
        if not ver.GetFileVersionInfoW(path, 0, size, buf):
            return ""
        ptr = ctypes.c_void_p()
        length = wintypes.UINT()
        if not ver.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(length)):
            return ""
        raw = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_uint32 * 4)).contents
        ms, ls = raw[2], raw[3]
        if not ms:
            return ""
        return f"{ms >> 16}.{ms & 0xffff}.{ls >> 16}"
    except Exception:
        return ""


def _version_from_path(path):
    m = re.search(r"Blender[ _-]?(\d+\.\d+(?:\.\d+)?)", path, re.I)
    if m:
        return m.group(1)
    return ""


def _desktop_dirs():
    """用户桌面 + 公共桌面。OneDrive 接管桌面的情况也照顾到。"""
    home = os.path.expanduser("~")
    out = []
    for name in ("Desktop", os.path.join("OneDrive", "Desktop"),
                 os.path.join("OneDrive", "桌面"), "桌面"):
        d = os.path.join(home, name)
        if os.path.isdir(d) and d not in out:
            out.append(d)
    public = os.path.join(os.environ.get("PUBLIC", r"C:\Users\Public"), "Desktop")
    if os.path.isdir(public) and public not in out:
        out.append(public)
    return out


def _lnk_target(lnk):
    """.lnk 里的目标路径没有公开 API：把二进制按几种编码解一遍，抓 xxx\blender.exe。"""
    try:
        with open(lnk, "rb") as fh:
            data = fh.read()
    except OSError:
        return ""
    for enc in ("utf-16-le", "mbcs", "cp936", "latin-1"):
        try:
            text = data.decode(enc, "ignore")
        except Exception:
            continue
        hits = re.findall(r"([A-Za-z]:\\[^\"'<>\x00\r\n]{0,240}?blender\.exe)", text, re.I)
        if hits:
            return os.path.normpath(hits[-1])
    return ""


def _url_target(url_file):
    """.url：URL=file:///E:/.../blender.exe 这种写法也认。"""
    try:
        with open(url_file, "r", encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
    except OSError:
        return ""
    for line in text.splitlines():
        if line.lower().startswith("url="):
            value = line[4:].strip()
            if value.lower().startswith("file:///"):
                value = value[8:]
            return os.path.normpath(value.replace("/", os.sep))
    return ""


def _start_menu_dirs():
    out = []
    for base in (os.environ.get("ProgramData", r"C:\ProgramData"),
                 os.environ.get("APPDATA", "")):
        if not base:
            continue
        d = os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs")
        if os.path.isdir(d):
            out.append(d)
    return out


def _app_paths_exe():
    """注册表 App Paths 里登记过的 blender.exe。"""
    found = []
    try:
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\blender.exe"
            try:
                with winreg.OpenKey(hive, key_path) as key:
                    value, _ = winreg.QueryValueEx(key, "")
                    if value:
                        found.append(value.strip('"'))
            except OSError:
                pass
    except Exception:
        pass
    return found


def discover_blenders():
    """扫出本机所有 Blender：桌面快捷方式优先，其次注册表 / Steam / 程序目录 / PATH。

    返回 [{"path", "version", "source"}]，已去重、按「找到的优先级 + 版本新到旧」排好。
    """
    seen = set()
    items = []

    def add(path, source, rank):
        if not path:
            return
        path = os.path.normpath(os.path.abspath(path.strip().strip('"')))
        if not os.path.isfile(path):
            return
        key = os.path.normcase(path)
        if key in seen:
            return
        seen.add(key)
        items.append({"path": path,
                      "version": _exe_version(path) or _version_from_path(path) or "未知版本",
                      "source": source,
                      "rank": rank})

    # 1) 桌面：快捷方式 + 直接放在桌面上的 Blender 文件夹
    for d in _desktop_dirs():
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for name in names:
            full = os.path.join(d, name)
            low = name.lower()
            if low.endswith(".lnk"):
                target = _lnk_target(full)
                if target.lower().endswith("blender.exe"):
                    add(target, "桌面快捷方式", 0)
            elif low.endswith("blender.exe"):
                add(full, "桌面", 0)
            elif low.endswith(".url"):
                target = _url_target(full)
                if target.lower().endswith("blender.exe"):
                    add(target, "桌面快捷方式", 0)
            elif os.path.isdir(full) and "blender" in low:
                add(os.path.join(full, "blender.exe"), "桌面", 0)

    # 2) 开始菜单快捷方式
    for d in _start_menu_dirs():
        for root, dirs, files in os.walk(d):
            for name in files:
                if name.lower().endswith(".lnk") and "blender" in name.lower():
                    target = _lnk_target(os.path.join(root, name))
                    if target.lower().endswith("blender.exe"):
                        add(target, "开始菜单", 1)
            if root.count(os.sep) - d.count(os.sep) >= 3:
                dirs[:] = []

    # 3) 注册表 / App Paths
    for path in _registry_dirs():
        add(path, "注册表", 1)
    for path in _app_paths_exe():
        add(path, "注册表", 1)

    # 4) Steam 库 / Program Files 常规安装位
    for path in _steam_and_program_dirs():
        add(path, "安装目录", 2)

    # 5) PATH
    which = shutil.which("blender")
    if which:
        add(which, "PATH", 3)

    def sort_key(item):
        ver = item["version"]
        parts = []
        for chunk in ver.split("."):
            parts.append(int(chunk) if chunk.isdigit() else 0)
        while len(parts) < 3:
            parts.append(0)
        return (item["rank"], -parts[0], -parts[1], -parts[2], item["path"].lower())

    items.sort(key=sort_key)
    for item in items:
        item.pop("rank", None)
    return items


def save_blender_path(path):
    cfg = CONFIG_PATH
    try:
        with open(cfg, "w", encoding="utf-8") as fh:
            fh.write(path)
    except OSError:
        pass
