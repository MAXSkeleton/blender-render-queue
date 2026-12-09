# Blender 渲染队列

一个 Blender 风格的小面板，用来把多个 `.blend` 排成队列、逐个用 Blender 后台渲染、渲完自动出队，并且可以在全部/指定任务之后定时关掉。

不需要装任何第三方库：只用 Windows 自带的 Python + Tkinter，界面全部自绘。

## 启动

双击 `启动.bat`（无黑框），或者：

```bat
cd /d D:\DSH\work\剪辑\blender-render-queue
python app.py
```

## 四个折叠框

### 渲染队列（默认展开）

- 按钮：`添加任务` / `删除全部`（运行中会变灰），右侧 `开始渲染`（运行中变成 `停止`）。
- `添加任务` 会连续弹两次文件浏览器：先选 `.blend`，再选渲染输出目录；然后队列里出现一张任务卡。
- 任务卡三行：第一行是删除图标、`.blend` 文件名、队列序号（自动重排）；第二行是 `.blend` 的灰字路径；第三行是渲染输出位置——点一下就能重新选目录。
- 队列区固定只显示 2.5 张卡，多出来的用滚轮滚。
- **卡片可以拖着换顺序**：按住卡片往上下拖，拖到哪就插到哪，序号当场跟着重排；拖到列表上下边缘会自动滚动。松手即生效，状态栏提示「顺序已调整」。渲染进行中不允许拖（这一轮顺序在开始时已经定好了）。
- 渲染按队列顺序逐个来，**每个任务之间间隔 10 秒**。
- 渲染中的任务卡会变成橙色，底部出现橙色进度条，状态栏显示「渲染中 1/2：xxx · 帧 3（66%）」。
- 渲完的任务自动从队列里消失，剩下的重新从 1 开始编号；**失败的任务会留在队列里**（红色 + `失败`），方便你改完再渲。

### 默认位置

**默认运行程序**：一行下拉框，显示当前在用的 Blender 版本 + 路径；右侧的刷新图标可以重新扫描。

- 点下拉框会自动扫本机装过的 Blender，**优先收桌面上的快捷方式**，其次开始菜单、注册表、Steam / Program Files 常规安装位、`PATH`。
  桌面上的 `.lnk` 快捷方式和 `.url` 都认，扫到就是 `blender.exe` 的真实路径。
- 点某一项即选中：方框里换成那个版本，同时写进 `blender_path.txt`，**下次开程序继续用它**。
- 扫描结果按「桌面 → 开始菜单/注册表 → 安装目录 → PATH」排，同来源里新版本在前；超过 8 个时列表内部滚动。
- 下游的定时关闭、外观切换都不影响这个选择（切换外观会保留已选版本）。

### 设置

面板从上到下是三块，**上面两块互不影响**：

- `渲染方式`：CPU / GPU，默认 GPU。它单独占一行、在定时面板**之上**，不受「定时关闭面板」开关影响；
  选完立刻写进 `device.txt`，下次打开还是这个选择。具体怎么切设备见上文「渲染是怎么跑的」。
- `定时关闭面板`：整块**用边框框起来**，和上面的渲染方式区分开；默认**不打勾**，即一直渲到队列跑完为止。
- 打勾后框内二选一：
  - **绝对**：从开始渲染那一刻起算 10 分钟，到点停止渲染并关闭 Blender（“绝对”指开始时刻是固定的）。
  - **相对**：以开始渲染前那一版的队列顺序为准，第 N 个（用 `−` / `+` 或直接输入）任务渲完之后，再过 10 分钟关闭。
- 鼠标停在「绝对」/「相对」上会出提示，说明各自怎么算。
- 数字框：**左右箭头常驻**（`‹ 10 ›`），点箭头加减、滚轮也能加减，点中间直接输入（回车确认、Esc 取消）。（「原生」外观下是 `−` / `+` 两个独立按钮夹着输入框，行为完全一样。）

### 外观

两个按钮，点哪个就整套换成哪个，立即生效：

| 按钮 | 说明 |
| --- | --- |
| `原版` | Blender 4.x/5.x 实测配色：平涂控件、亮底勾选、选中蓝主按钮、悬停出箭头的数字框 |
| `原生` | 最初那一版：深色底 + 橙色强调、描边卡片、常驻 `−` / `+` 数字框 |

- 切换时只换外观：队列里的任务、设置里的勾选与数字、面板的展开状态、状态栏和倒计时都原样保留，渲染也不会被打断。
- 当前用的是哪个，按钮本身会高亮，下方有一行「当前：xxx」提示。
- 选择会记在同目录的 `skin.txt` 里，下次启动直接用上次那套。
- 面板展开后如果窗口装不下，会自动把窗口撑高一点（只撑高，不缩回去）。

## 外观

「原版」的配色不是凭感觉调的，是从 Blender 4.x/5.x 深色界面截图里逐个取样出来的：

| 层 | 色值 | 用在哪 |
| --- | --- | --- |
| 编辑器底 | `#303030` | 窗口底、面板之间的缝 |
| 面板 | `#3d3d3d` | 四个折叠框（圆角 4） |
| 控件 | `#545454` | 按钮、数字框、任务卡 |
| 内嵌输入 | `#1d1d1d` | 数字框进入输入态 |
| 选中蓝 | `#4772b3` | 「开始渲染」主按钮 |
| 活动橙 | `#e19658` | 渲染中的任务卡左侧色条、进度条、倒计时 |
| 打开态 | `#e6e6e6` | 勾选框 / 单选打开时的亮填充 + 深色勾 |
| 文字 | `#e4e4e4` / `#b4b4b4` / `#8a8a8a` | 正文 / 次级 / 禁用 |

折叠框标题条与面板同色，悬停才变亮；右侧那排小点是 Blender 面板头的拖动 grip（纯装饰）。

**两套皮肤只改外观，不改功能。** 判定标准是：任何操作在两套皮肤下都必须走同一条代码路径、得到同一个结果。现成的例子是数字步进器 ——「原生」是 `[−][10][+]` 三格，「原版」是 `‹ 10 ›` 一格，但两者都支持：加减按钮常驻可直接点（不用先悬停）、滚轮步进、点中间手输、上下限夹紧、禁用后不可改。回归测试 `test_stepper_parity.py` 就是拿这条规则卡两套皮肤的。

## Blender 路径

启动时自动找 `blender.exe`，顺序是：环境变量 `BLENDER_EXE` → 本目录 `blender_path.txt` → 注册表 → 各盘 `SteamLibrary` / `Program Files` → `PATH`。
找不到会弹框让你手动选一次，选完记到 `blender_path.txt`，下次直接用。

换机器时不必手改配置：打开「默认位置 → 默认运行程序」，点下拉框扫描本机，选中哪个就用哪个。
（`engine.discover_blenders()` 负责扫描：桌面快捷方式 → 开始菜单 → 注册表 / App Paths → 安装目录 → `PATH`，
版本号直接读 exe 的文件版本信息，不启动进程。）

## 渲染是怎么跑的

```
blender.exe -b <任务>.blend -noaudio \
            --python-expr "import bpy; print('DSHRANGE', frame_start, frame_end)" \
            -o "<输出目录>\<文件名>_####" -a
```

后台渲染，不开 Blender 窗口；每帧输出到 `<输出目录>\<文件名>_0001.png` 这样的序列。
`停止` / 定时关闭会 `taskkill /F /T` 掉整个渲染进程树，所以不会留下后台 Blender。

**渲染方式可以选（CPU / GPU，默认 GPU）**：Cycles 的「计算设备」是存在 `.blend` 里的，别人的工程常常保存成
`GPU Compute`、而自己机器上又是 CPU，所以渲染前的那段 `--python-expr` 会按「设置 → 渲染方式」改写一遍：

```python
# 选了 GPU：逐个试 OPTIX / CUDA / HIP / ONEAPI / METAL，第一个能列出显卡的就用它
for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
    prefs.compute_device_type = t
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type != 'CPU']
    if gpus:
        break
for d in gpus: d.use = True
sc.cycles.device = 'GPU'

# 选了 CPU：把设备钉回 CPU，一个显卡都不用
sc.cycles.device = 'CPU'
prefs.compute_device_type = 'NONE'
for d in prefs.devices: d.use = False
```

选 GPU 但没有可用后端（驱动/偏好里没配 OptiX 之类），会自动退回 CPU 并在状态栏说明；
EEVEE 没有 CPU 实现，只能用 GPU，状态栏提示一句后任务照常渲染。状态栏渲染时会标出实际用的
`GPU` / `CPU`，不用猜。

## 代码结构

```
app.py            窗口与状态：加载配置、建 App、事件泵、任务增删改、界面状态快照/恢复
sections.py       界面装配：五个折叠框各一个函数（队列 / 默认位置 / 设置 / 外观 / 状态栏）
render_ctl.py     渲染控制：开始-停止、找 Blender、手动指定、设备切换、状态汇报
timer_logic.py    定时关闭的界面逻辑：勾选、绝对/相对切换、控件灰化
skin_switch.py    皮肤装配：换一套 theme/widgets 后重建界面并恢复原设置
engine.py         渲染引擎：起子进程、10 秒间隔、定时关闭、杀进程树（对外唯一入口）
core/
  finder.py       找 Blender：配置/注册表/Steam/安装目录/PATH + 扫描本机所有版本（纯查询）
  state.py        Task 数据模型（uid / 路径 / 状态 / 进度）
skins/
  __init__.py     外观注册表 load(name) -> (theme, widgets)
  controls.py     全部自绘控件的唯一实现（折叠框/提示/按钮/勾选/单选/步进/队列/下拉），
                  皮肤差异只通过 theme 的 token 与 STYLE 字典表达
  draw.py         绘图工具（圆角矩形、折线点、chevron、省略号截断）
  menu.py         下拉框与单选组的浮层实现
  blender/        「原版」：theme.py 只写配色 + STYLE；widgets.py 只做再导出
  native/         「原生」：同上
```

分层约定：

- **core 不 import tkinter**，可以脱离界面单独跑测试（引擎测试就是这么做的）。
- **theme 是唯一知道颜色的地方**，控件只读 `T.*` / `T.MENU_*` / `T.STYLE`。
- **同一类控件只有一份实现**：两套皮肤不再各写一遍控件，皮肤包里只剩配色与
  `STYLE`（几何、线宽、圆角、步进器画法），`widgets.py` 只负责把名字再导出。

## 性能取舍

| 事项 | 做法 | 结果 |
| --- | --- | --- |
| 渲染进度刷新 | 只 `coords()` 移动进度条那一条线，不再整表重绘 | 6.1 ms → 0.01 ms（约 600×） |
| 扫描本机 Blender | 后台线程扫，结果由事件泵取回；缓存 5 分钟 | 扫描 56 ms 不再卡住界面，重复点开零等待 |
| 事件轮询 | 忙时 60 ms、空闲 200 ms 自适应 | 空闲时 CPU 唤醒从 12.5 Hz 降到 5 Hz |
| 整表重绘 | 结构变化才重绘，且最多 8 次/秒 | 进度事件不再触发整表重绘 |

## 文件
| 文件 | 作用 |
| --- | --- |
| `app.py` | 主窗口、四个折叠框、状态栏、外观切换、事件循环 |
| `engine.py` | 渲染队列引擎：找 Blender、起子进程、10 秒间隔、定时关闭、杀进程 |
| `skins/__init__.py` | 外观注册表：`SKINS` 列出可选外观，`load(name)` 返回配套的 theme + widgets |
| `skins/blender/` | 「原版」外观：`theme.py` 实测配色与绘图工具、`widgets.py` 自绘控件 |
| `skins/native/` | 「原生」外观：同一套文件结构，最初那一版的配色与控件 |
| `skin.txt` | 上次选的外观（自动生成） |
| `启动.bat` | 无黑框启动 |

要加新外观：在 `skins/` 下新建一个包，放 `theme.py` + `widgets.py`（控件里用 `from . import theme as T`），
再把名字和显示名登记到 `skins/__init__.py` 的 `SKINS` 里，「外观」面板就会自动多出一个按钮。

## 换机器时的两个真实反馈（已修）

1. **关窗弹「程序启动失败」**：`__main__` 里写过 `try: sys.exit(main())`，正常关窗时 `main()` 返回 `None`，
   `sys.exit(None)` 抛出的 `SystemExit` 被同一个 `except BaseException` 接住 → 每次关窗都弹"启动失败"、
   异常文本还是空的。现在 `SystemExit` 直接放行，只有真异常才落 `crash.log` + 弹窗；弹窗里也改成显示
   `异常类型: 消息`（而不是空白），日志头部带上 frozen / exe / cwd / 存储目录 / Python 版本。
   另外加了"早退"诊断：窗口没显示就退出时只在 `crash.log` 记一行，不打扰用户。
2. **别人机器扫不到 Blender**：绿色版、装在自定义目录、只拖了个快捷方式的机器都扫不到。
   「默认位置」面板在下拉框下面加了一行小字 **「找不到 Blender？点这里手动指定 blender.exe」**，
   点开就是文件浏览器（默认筛选 `blender.exe`，选错名字会二次确认），选完立刻写进配置、同步给渲染引擎，
   下次启动直接用。`_ensure_blender()` 也改成复用这套逻辑。

## 打包成 exe

开发态依赖 Python + Tk；要发给没装 Python 的人，用 PyInstaller 打两种形态（都已产出）：

| 形态 | 产物 | 体积 | 启动 | 说明 |
| --- | --- | --- | --- | --- |
| 单文件 | `BlenderRenderQueue.exe` | ≈11 MB | 首次 2~3 s | 启动时解压到 `%TEMP%\_MEIxxxx`，退出自动清理；杀软/临时目录策略可能拦截 |
| 文件夹 | `便携版\BlenderRenderQueue.exe` + `_internal\` | ≈30 MB | <1 s | 不解压、不碰临时目录；必须整目录一起拷 |

重新打包（本机实测可用的写法）：

```bash
export PYTHONPATH="_drafts/pyi"          # 离线解包的 PyInstaller 6.9.0
python -m PyInstaller --noconfirm --clean --onefile --noconsole \
  --name BlenderRenderQueue --icon "D:\...\_drafts\build\app.ico" \
  --distpath dist --workpath work --specpath spec --paths ../blender-render-queue \
  ../blender-render-queue/app.py
```

打包相关的三个坑（都已修好，改代码时别踩回去）：

1. **皮肤要静态导入**：`skins/__init__.py` 里必须 `from .blender import theme as _bt, widgets as _bw` 这样写死。原来纯 `importlib.import_module` 动态加载，PyInstaller 静态分析看不到，打出来的包启动即 `No module named 'skins.blender'`。`skins/blender/__init__.py`、`skins/native/__init__.py` 也要存在（空文件即可）。
2. **图标给绝对路径**：`--icon build/app.ico` 会被按 `--specpath` 解析成 `spec\build\app.ico`，报 `Icon input file ... not found`。
3. **配置目录按 frozen 判断**：`core/finder.py` 里 `getattr(sys, "frozen", False)` 时用 `os.path.dirname(sys.executable)`；否则单文件模式下配置会写进 `_MEIPASS` 临时目录，退出就丢。

图标是自己画的：`_drafts/build/app.ico`（16/32/48/256 四尺寸，橙色圆角方块 + 深色播放三角，3~4 倍超采样）。

## 拷到别人的电脑上用

整个文件夹直接拷过去（U 盘 / 压缩包都行），对方机器需要：

| 需要 | 说明 |
| --- | --- |
| Windows 10 / 11 | 只用系统自带的 Python + Tkinter，不需要装任何第三方库 |
| Python 3.8+ | python.org 的官方安装包默认带 Tkinter；安装时勾「Add python.exe to PATH」 |
| Blender | 装在默认位置就行，装在 Steam 里也能认出来 |

`启动.bat` 会自己找 Python，顺序是：PATH 里的 `pythonw` → PATH 里 `python` 旁边那个 `pythonw` → `%LOCALAPPDATA%\Programs\Python\Python3*` → `C:\Program Files\Python3*` → `C:\Python3*` → **各盘根目录下的 `X:\Python`、`X:\Python3*`（绿色版/没加 PATH 的安装）** → `pyw -3`；一个都没有就弹一段说明让你去装，不会一闪而过。

几个「换机器」时的细节：

- **`blender_path.txt` 里的旧路径不会坑人**：打开时先看这个路径还在不在，不在了就重新扫一遍注册表 / Steam / Program Files，扫到就用扫到的。
- **存配置的位置**：程序目录可写就写在旁边（绿色便携）；如果放进了 Program Files 这种只读目录，自动改存 `%LOCALAPPDATA%\BlenderRenderQueue`（`blender_path.txt`、`skin.txt`、`crash.log` 都在那儿）。
- **`skin.txt`** 记的是上次选的外观，没有就用默认的「原版」。
- **崩了也不会静默**：异常会写进 `crash.log` 并弹窗告诉你路径，不会出现「双击了但什么都没发生」。
- **对方不想装 Python**：这台机器上可以用 `pyinstaller --noconsole --onefile app.py` 打成单个 exe（约 15–20 MB），拷过去直接双击。要不要打，说一声。

## 已知边界

- 只做“排队 + 渲染 + 出图”，不合成视频、不做重试策略；失败任务留在队列里等你处理。
- 定时关闭里的 10 分钟是写死的（和你描述的一致），要改就动 `engine.py` 里的 `RELATIVE_DELAY_S` / `_abs_minutes`。
- 面板窗口按 560×612 设计，可以拉伸，展开面板装不下时会自动撑高；队列区始终只露 2.5 张卡。
- 故意没做 DPI 感知：125% 缩放下由 Windows 整体放大窗口，布局不会因为字体变大被撑破（代价是文字略微变软）。

## 自测

`_drafts/render-queue/` 下（草稿区，不在成品里）：

| 脚本 | 覆盖 |
| --- | --- |
| `test_ui_logic.py` | 界面逻辑 19 项：对话框顺序、删除、折叠、定时模式联动、步进上下限 |
| `test_where.py` | 默认运行程序 10 项：扫描、候选字段、选中写入、引擎同步、重启读回 |
| `test_progress.py` | 进度条就地更新：两套外观各 4 项（快路径 / 拉长 / 回退重绘） |
| `test_engine.py` | 引擎 4 组：顺序+间隔、绝对到点、相对提前关、队列跑完后等待 |
| `test_reorder.py` | 拖拽排序 + 渲染方式 37 项：两套外观的按下/阈值/落点/高亮/渲染中禁用/序号重排，`reorder_tasks`，CPU / GPU 两种命令文本，真跑一次 Cycles（CPU）确认 `device=cpu` |
| `test_device.py` | 「设置 → 渲染方式」52 项：默认 GPU、读写与回落、三套外观的单选状态与排布、切换落盘/同步引擎/状态栏提示、渲染中提示「下一轮生效」、开始渲染前灌进引擎 |
| `test_skin_switch.py` | 外观切换 56 项：三套皮肤两两互切后只剩一块界面区（不叠层）、旧容器真被销毁、按钮主次状态、任务与队列条目不丢 |
| `test_stepper_parity.py` | 两套外观步进器行为一致 22 项 |
| `test_manual_pick.py` | 手动指定 blender.exe 12 项 |
| `bench.py` | 整表重绘 vs 就地更新、扫描耗时 |
