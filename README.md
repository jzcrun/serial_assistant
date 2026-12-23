# 串口收发助手

基于 Python + PyQt5 + pyserial 的串口调试工具，单文件程序 `serial_assistant.py`，提供两种工作模式，并内置 Modbus 指令生成器。

## 一、基本功能

### 两种工作模式

| | 框模式（接收框 / 发送框） | 终端模式（单界面命令行） |
|---|---|---|
| 布局 | 上方接收区、下方发送区，分区显示 | 单一深色终端，收发同屏交错 |
| 输入方式 | 编辑内容后点「发送」或 Ctrl+Enter | 键盘敲入即逐字符发送 |
| 换行处理 | 发送可选无 / CR / LF / CRLF | Enter 发送 CR / LF / CRLF 序列 |
| 主要选项 | HEX 显示、时间戳、自动滚动、暂停显示、分行间隔、HEX 发送、定时发送、清空 / 保存接收 | 本地回显、退格序列（DEL 0x7F / BS 0x08）、`\r` 视为换行、字号、清屏、保存日志 |
| 快捷操作 | Ctrl+Enter 发送 | Ctrl+V 粘贴发送；Ctrl+C 无选中时发送 0x03，有选中时复制；Tab / Esc 直接发送对应字节 |

两种模式**共用同一串口连接与配置栏**，切换模式无需重新打开串口。

### 公共配置栏

端口（带设备描述、悬停显示完整描述、支持刷新）、可编辑波特率、数据位（5–8）、停止位（1 / 1.5 / 2）、校验（None / Even / Odd / Mark / Space）、流控（None / RTS/CTS / XON/XOFF）、编码（UTF-8 / GBK / GB2312 / ASCII / Latin-1）。

状态栏显示连接状态、端口参数摘要与 RX / TX 字节计数（支持清零）。配置与窗口尺寸通过 QSettings 自动记忆，下次启动无需重填。

### 特色功能

- **Modbus 指令生成**：发送工具条的「Modbus 指令」按钮打开对话框，支持 RTU / ASCII / TCP 三种形式；可设置通讯设备 ID、功能码、操作数据地址、操作数据数量、写入值 / 数据、TCP 事务 ID。功能码覆盖 01 / 02 / 03 / 04 / 05 / 06 / 0F / 10。数值输入框默认十进制，带 `0x` 或 `0X` 前缀时按十六进制处理；0F / 10 的数据框为 HEX 字节序列（空格分隔，支持 `0x` 前缀）。对话框实时预览完整帧，点「确定」后以空格分隔的 HEX 字节回填发送框，并自动勾选「HEX 发送」、把换行设为「无」。
- **HEX 接收分行**：接收区按窗口宽度自动折行；同一「分行间隔」（默认 100 ms，可调 10–5000 ms）内到达的数据合为一行，超过间隔后到达的数据另起一行；HEX 模式下同样可开启时间戳，每个时间段行的行首带 `[HH:MM:SS.mmm]`。
- **ANSI 前景色**：终端模式解析 `ESC[<n>m` 序列，支持 30–37 / 90–97 前景色、粗体、复位，彩色日志与默认色混排。保存日志时写入原始字节流。
- **收发稳定性**：后台线程读串口、主线程写；两级缓冲合并高频数据；拔线等异常自动关闭连接并在状态栏报错。取消勾选「自动滚动」后严格保持当前阅读位置。

## 二、依赖内容

- Python 3.8 及以上（已在 Python 3.13 上验证）
- `PyQt5>=5.15.11,<6`：界面框架，上限 `<6` 排除 API 不兼容的 PyQt6
- `pyserial>=3.5,<4`：串口访问与端口枚举

以上为**运行依赖**，已列在 `requirements.txt` 中：

```
PyQt5>=5.15.11,<6
pyserial>=3.5,<4
```

`PyInstaller` 仅用于打包 exe，属于可选构建依赖，未写入 `requirements.txt`。

## 三、如何安装依赖

在项目目录下执行：

```
python -m pip install -r requirements.txt -i https://pypi.org/simple
```

说明：

- 使用 `python -m pip` 可确保依赖装到当前解释器下，避免 PATH 指向其他 Python。
- `-i https://pypi.org/simple` 指定官方源。部分国内镜像缺少 PyQt5 的 abi3 wheel，会出现 `ERROR: Could not find a version that satisfies the requirement PyQt5`；此时指定官方源即可。
- 若使用 venv 隔离环境：

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt -i https://pypi.org/simple
```

验证依赖是否装齐：

```
python -c "import PyQt5, serial; print(PyQt5.__file__, serial.VERSION)"
```

## 四、如何启动

```
python serial_assistant.py
```

基本流程：选择串口 → 设置波特率等参数 → 点「打开串口」→ 选择工作模式 → 收发数据。未打开串口时「发送」按钮不可用，定时发送也会自动停止。

## 五、如何打包成 exe

先安装构建工具，再执行打包命令：

```
python -m pip install pyinstaller
python -m PyInstaller -F -w -y -n SerialAssistant --hidden-import=serial.tools.list_ports_windows --icon SerialAssistant.ico --add-data "SerialAssistant.ico;." serial_assistant.py
```

参数说明：

| 参数 | 作用 |
|---|---|
| `-F` | 打包为单个 exe 文件 |
| `-w` | 不显示控制台 / 调试窗口 |
| `-y` | 覆盖已有输出，不提示确认 |
| `-n SerialAssistant` | 指定产物名称 |
| `--hidden-import=serial.tools.list_ports_windows` | 显式包含 pyserial 的 Windows 端口枚举模块；该模块由 pyserial 动态导入，PyInstaller 静态分析无法发现，缺少时打包后枚举不到串口 |
| `--icon SerialAssistant.ico` | 设置 exe 文件在资源管理器中显示的图标 |
| `--add-data "SerialAssistant.ico;."` | 把 ico 一起打进 exe，供程序运行时显示窗口图标；Windows 用 `;` 分隔，Linux / macOS 改为 `:` |

### 图标相关说明

- `--icon` 在 Windows 上原生接受 `.ico`（也支持 `FILE.exe,ID` 从 exe 提取图标）。传入 PNG 等图像时
  PyInstaller 会调用 Pillow **自动转换**成 ico，但只能得到单尺寸；传 `.svg` 会直接报错（Pillow 不支持 SVG）。
- 因此推荐 `SerialAssistant.ico`：内含 7 个尺寸，资源管理器大图标与任务栏小图标都清晰。
  写成 `--icon assets/icon_256.png` 也能打包成功，但会转成单尺寸 ico，小尺寸由 Windows 拉伸，效果明显变差。
- `--icon` 只决定 **exe 文件图标**；`--add-data` 把 ico 打进包内，程序运行时由 `app_icon()` 读取，
  用于显示**窗口 / 任务栏图标**。两个参数缺一不可。
- ico 使用相对路径，需在**项目根目录**执行打包命令，或改写为绝对路径。
- 修改 `assets/*.svg` 后先执行 `python build_icon.py` 重建 ico，再打包。

产物位于 `dist/SerialAssistant.exe`，可直接双击运行，无需目标机器安装 Python 或依赖。

注意事项：

- 打包前**先关闭正在运行的旧 exe**。Windows 会锁定运行中的 exe，导致覆盖 / 删除失败（`ACCESS_DENIED`）。
- 源码更新后需重新执行打包命令，`dist/` 中的 exe 不会自动同步。
- `SerialAssistant.spec` 已由带 `-y` 的打包命令重新生成，现含 `datas=[('SerialAssistant.ico', '.')]`
  与 `icon=['SerialAssistant.ico']`，所以 `pyinstaller SerialAssistant.spec` 同样能产出带图标的 exe，且已纳入版本管理。
  注意：用 spec 打包时，命令行上的 `--icon` / `--add-data` 等参数**不会生效**，一律以 spec 内容为准。
- 若 Python 不在 PATH（例如本机安装版位于 `D:\Program Files\Python313\python.exe`），用绝对路径调用并在 Bash 中加引号：

```
"D:/Program Files/Python313/python.exe" -m PyInstaller -F -w -y -n SerialAssistant --hidden-import=serial.tools.list_ports_windows --icon SerialAssistant.ico --add-data "SerialAssistant.ico;." serial_assistant.py
```

## 六、应用图标

`SerialAssistant.ico` 内含 16 / 24 / 32 / 48 / 64 / 128 / 256 px 共 7 个尺寸，16–32 px 使用加粗的简化版 glyph，保证任务栏与小图标视图下依然清晰。把它作为 exe / 窗口图标打包的方法见第五节「图标相关说明」。

设计概念：**端口外框 + 上下相向箭头**，分别对应 TX 发送与 RX 接收；底部三点代表串口针脚 / 状态灯。底板为深靛蓝到青色的对角渐变（`#1E3A8A → #2F6BFF → #22D3EE`），呼应界面主色与终端 ANSI 色板。

`assets/` 下提供可编辑源文件与预览：

| 文件 | 说明 |
|---|---|
| `assets/icon.svg` | 彩色主图标（512×512 矢量） |
| `assets/icon_light.svg` | 浅色模式变体（白底 + 深蓝 glyph） |
| `assets/icon_compact.svg` | 小尺寸简化版（去针脚、加粗描边） |
| `assets/icon_256.png` / `icon_preview.png` | 256 px 预览与展示板 |
| `build_icon.py` | 由 SVG 重新生成 PNG / ICO 的脚本 |

修改 SVG 后执行 `python build_icon.py` 即可重建全部资产（依赖 PyQt5 的 QtSvg 与 Pillow）。

## 七、文件说明

| 文件 | 说明 |
|---|---|
| `serial_assistant.py` | 主程序，单文件包含界面、串口读写、ANSI 渲染与 Modbus 指令生成 |
| `requirements.txt` | 运行依赖清单 |
| `SerialAssistant.ico` | 应用图标（多尺寸，用于打包与窗口图标） |
| `build_icon.py` / `assets/` | 图标生成脚本与矢量源、预览图 |
| `SerialAssistant.spec` | PyInstaller 打包配置（由打包命令生成） |
| `dist/` | 打包产物目录 |
