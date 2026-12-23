# -*- coding: utf-8 -*-
"""
串口收发助手 (Python + PyQt5 + pyserial)

两种工作模式：
  1. 框模式  —— 上下两个文本框，接收区 / 发送区分离，类似野人家园串口调试助手
  2. 终端模式 —— 单界面字符终端，键盘输入即时发送，收发同屏交错显示，类似 MobaXterm 串口会话

两种模式共用同一个串口连接与配置栏，切换模式不需要重新打开串口。

运行: python serial_assistant.py
依赖: pip install PyQt5 pyserial
"""

import os
import re
import sys
import time
from datetime import datetime

import serial
from serial.tools import list_ports
from PyQt5.QtCore import QEvent, QObject, QSettings, Qt, QThread, QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont, QIcon, QTextCharFormat, QTextCursor
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPlainTextEdit,
    QPushButton, QRadioButton, QSpinBox, QSplitter, QStackedWidget, QStatusBar,
    QVBoxLayout, QWidget,
)

APP_NAME = "PySerialAssistant"
MONO_FONT = 'Consolas, "Cascadia Mono", "Courier New", "Microsoft YaHei", monospace'
ENCODINGS = ["UTF-8", "GBK", "GB2312", "ASCII", "Latin-1"]
BAUDRATES = ["300", "1200", "2400", "4800", "9600", "19200", "38400",
             "57600", "115200", "230400", "460800", "921600", "1000000"]

STYLE = r"""
/* ---------- 基础与层次 ---------- */
QWidget {
    font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif;
    font-size: 12px; color: #26344d;
}
QMainWindow, QWidget#central { background: #edf2f9; }
QWidget#card { background: #ffffff; border: 1px solid #dde6f2; border-radius: 10px; }
QWidget#toolbar { background: #f6f9fd; border: 1px solid #e6ecf6; border-radius: 8px; }
QWidget#modeSeg { background: #e4ebf6; border-radius: 9px; }
QLabel#sectionTitle { color: #1e293b; font-size: 13px; font-weight: 600; }
QLabel#fieldLabel { color: #8a97ab; font-size: 11px; padding-left: 2px; }
QLabel#hint { color: #94a3b8; }
QLabel#chip { color: #64748b; background: #eef2f8; border-radius: 9px; padding: 2px 9px; font-size: 11px; }
QLabel#rxLabel { color: #15803d; background: #e9f7ef; border-radius: 10px; padding: 3px 10px; font-weight: 600; }
QLabel#txLabel { color: #b45309; background: #fdf3e3; border-radius: 10px; padding: 3px 10px; font-weight: 600; }
QLabel#statusLabel { color: #64748b; font-weight: 600; }

/* ---------- 输入控件 ---------- */
QComboBox, QSpinBox, QPlainTextEdit {
    background: #ffffff; border: 1px solid #dbe3ee; border-radius: 6px;
    padding: 5px 8px; color: #26344d;
    selection-background-color: #cfe0ff; selection-color: #16233b;
}
QComboBox, QSpinBox { min-height: 20px; }
QComboBox:hover, QSpinBox:hover, QPlainTextEdit:hover { border-color: #b9cbe4; }
QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus { border-color: #2f6bff; }
QComboBox:disabled, QSpinBox:disabled { background: #f2f5f9; color: #a6b0bf; border-color: #e3e9f2; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: right center; width: 22px; border: none; }
QComboBox::down-arrow {
    image: none; width: 0; height: 0; margin-right: 8px;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 5px solid #7c8ca5;
}
QComboBox QAbstractItemView {
    background: #ffffff; border: 1px solid #dbe3ee; border-radius: 6px;
    outline: none; padding: 3px;
    selection-background-color: #e8f0ff; selection-color: #1d4ed8;
}
QComboBox QAbstractItemView::item { min-height: 24px; padding: 2px 6px; }
QSpinBox::up-button, QSpinBox::down-button { width: 16px; border: none; background: transparent; }

/* ---------- 按钮 ---------- */
QPushButton {
    background: #ffffff; border: 1px solid #dbe3ee; border-radius: 6px;
    color: #3a4a63; padding: 6px 13px; min-height: 18px;
}
QPushButton:hover { background: #f0f5ff; border-color: #a9c2f5; color: #1d4ed8; }
QPushButton:pressed { background: #e2ecff; }
QPushButton:disabled { background: #f4f6fa; color: #b3bdca; border-color: #e6ebf2; }
QPushButton:flat { background: transparent; border: none; color: #7c8ca5; padding: 4px 8px; }
QPushButton:flat:hover { color: #1d4ed8; background: #eef3ff; }
QPushButton#refreshBtn { padding: 6px 8px; }
QPushButton#openBtn { background: #2f6bff; border: 1px solid #2f6bff; color: #ffffff; font-weight: 600; padding: 6px 18px; }
QPushButton#openBtn:hover { background: #4a80ff; border-color: #4a80ff; }
QPushButton#closeBtn { background: #fdecec; border: 1px solid #f3c6c6; color: #c62828; font-weight: 600; padding: 6px 18px; }
QPushButton#closeBtn:hover { background: #fbdcdc; }
QPushButton#sendBtn { background: #2f6bff; border: 1px solid #2f6bff; color: #ffffff; font-weight: 600; padding: 7px 26px; }
QPushButton#sendBtn:hover { background: #4a80ff; border-color: #4a80ff; }
QPushButton#sendBtn:disabled { background: #dbe5f5; border-color: #dbe5f5; color: #94a3b8; }

/* ---------- 勾选项与模式分段控件 ---------- */
QCheckBox { spacing: 7px; color: #50607a; }
QCheckBox::indicator { width: 15px; height: 15px; border-radius: 4px; border: 1.5px solid #c8d3e3; background: #ffffff; }
QCheckBox::indicator:hover { border-color: #2f6bff; }
QCheckBox::indicator:checked { background: #2f6bff; border: 1.5px solid #2f6bff; }
QCheckBox::indicator:checked:hover { background: #1d55e0; border-color: #1d55e0; }
QCheckBox:disabled { color: #b3bdca; }
QRadioButton#modeTab {
    background: transparent; border: 1px solid transparent; border-radius: 7px;
    padding: 7px 18px; color: #6b7b93; spacing: 0;
}
QRadioButton#modeTab::indicator { width: 0; height: 0; border: none; background: transparent; }
QRadioButton#modeTab:hover { color: #1d4ed8; }
QRadioButton#modeTab:checked { background: #ffffff; border-color: #dbe3ee; color: #1d4ed8; font-weight: 600; }

/* ---------- 文本区 ---------- */
QPlainTextEdit#recvBox, QPlainTextEdit#sendBox, QPlainTextEdit#terminal { padding: 9px 10px; }
QPlainTextEdit#recvBox {
    background: #ffffff; color: #33445e; border-radius: 8px;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace; font-size: 12px;
}
QPlainTextEdit#sendBox {
    background: #fcfdff; color: #33445e; border-radius: 8px;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace; font-size: 12px;
}
QPlainTextEdit#terminal {
    background: #0f172a; color: #cbd5e1; border: 1px solid #22304a; border-radius: 8px;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
    selection-background-color: #264a8f;
}

/* ---------- 滚动条 / 分割条 / 状态栏 ---------- */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 2px 2px 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0 2px 2px 2px; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #cbd6e6; border-radius: 5px; min-height: 30px; min-width: 30px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: #9db1cd; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSplitter::handle { background: #e6ecf5; border-radius: 3px; }
QSplitter::handle:vertical { height: 7px; margin: 3px 0; }
QSplitter::handle:hover { background: #b9cdf0; }
QStatusBar { background: #ffffff; border-top: 1px solid #e3e9f2; }
QStatusBar QLabel { padding: 0 6px; }
QStatusBar::item { border: none; }
QToolTip {
    background: #ffffff; border: 1px solid #dbe3ee; border-radius: 6px;
    color: #33445e; padding: 4px 8px;
}
QPushButton#modbusBtn {
    background: #eef3ff; border: 1px solid #b9cdf5; color: #1d4ed8;
    font-weight: 600; padding: 6px 12px;
}
QPushButton#modbusBtn:hover { background: #e0ebff; border-color: #8fb2f0; }

/* ---------- Modbus 对话框 ---------- */
QDialog { background: #f4f7fc; }
QWidget#dlgCard { background: #ffffff; border: 1px solid #dde6f2; border-radius: 10px; }
QLineEdit {
    background: #ffffff; border: 1px solid #dbe3ee; border-radius: 6px;
    padding: 5px 8px; color: #26344d; min-height: 20px;
    selection-background-color: #cfe0ff;
}
QLineEdit:hover { border-color: #b9cbe4; }
QLineEdit:focus { border-color: #2f6bff; }
QLineEdit:disabled { background: #f2f5f9; color: #a6b0bf; border-color: #e3e9f2; }
QPlainTextEdit#hexPreview {
    background: #0f172a; color: #7dd3fc; border: 1px solid #22304a; border-radius: 8px;
    font-family: Consolas, "Cascadia Mono", "Courier New", monospace; font-size: 12px;
    padding: 9px 10px;
}
QPushButton#primaryBtn { background: #2f6bff; border: 1px solid #2f6bff; color: #ffffff; font-weight: 600; padding: 7px 24px; }
QPushButton#primaryBtn:hover { background: #4a80ff; }
QPushButton#primaryBtn:disabled { background: #dbe5f5; border-color: #dbe5f5; color: #94a3b8; }
"""


def section_title(text):
    lab = QLabel(text)
    lab.setObjectName("sectionTitle")
    return lab


def field_label(text):
    lab = QLabel(text)
    lab.setObjectName("fieldLabel")
    return lab


def vline():
    line = QFrame()
    line.setFixedWidth(1)
    line.setMinimumHeight(18)
    line.setStyleSheet("background: #e3e9f2; border: none;")
    return line


def append_segments(edit, segments, auto_scroll):
    """按 (文本, QTextCharFormat) 片段向 QPlainTextEdit 末尾追加富文本。

    auto_scroll=False 时使用独立文档游标插入，并在插入后恢复滚动条值，
    不触碰视图光标、不调用 ensureCursorVisible，从而严格保持当前阅读位置。
    """
    if not segments:
        return
    cur = QTextCursor(edit.document())
    cur.movePosition(QTextCursor.End)
    if auto_scroll:
        for s, fmt in segments:
            if s:
                cur.insertText(s, fmt)
        edit.setTextCursor(cur)
        edit.ensureCursorVisible()
    else:
        bar = edit.verticalScrollBar()
        pos = bar.value()
        for s, fmt in segments:
            if s:
                cur.insertText(s, fmt)
        bar.setValue(pos)


def append_text(edit, text, auto_scroll):
    """追加单一段落的纯文本（默认字符格式）。"""
    if text:
        append_segments(edit, [(text, QTextCharFormat())], auto_scroll)


# --------------------------------------------------------------------------- #
# 串口层：后台线程读，主线程写
# --------------------------------------------------------------------------- #
class SerialWorker(QObject):
    data_ready = pyqtSignal(bytes)
    error = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, ser):
        super().__init__()
        self.ser = ser
        self._running = False

    @pyqtSlot()
    def run(self):
        self._running = True
        while self._running:
            try:
                if not self.ser.is_open:
                    break
                # read(1) 阻塞到首字节（timeout=0.05），随后一次性捞空缓冲区：延迟低且不空转
                first = self.ser.read(1)
                if first:
                    waiting = self.ser.in_waiting
                    chunk = first + (self.ser.read(waiting) if waiting else b"")
                    self.data_ready.emit(chunk)
            except (serial.SerialException, OSError) as exc:
                if self._running:
                    self.error.emit(str(exc))
                break
            except Exception as exc:  # noqa: BLE001
                if self._running:
                    self.error.emit("读取异常: %s" % exc)
                break
        self.finished.emit()

    def stop(self):
        self._running = False


class SerialManager(QObject):
    """两种模式共用的串口句柄"""
    data_received = pyqtSignal(bytes)
    error_occurred = pyqtSignal(str)
    state_changed = pyqtSignal(bool)
    bytes_sent = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ser = None
        self.thread = None
        self.worker = None

    @property
    def is_open(self):
        return bool(self.ser and self.ser.is_open)

    def open(self, cfg):
        if self.is_open:
            return True, "串口已打开"
        try:
            ser = serial.Serial(
                port=cfg["port"],
                baudrate=int(cfg["baudrate"]),
                bytesize=int(cfg["bytesize"]),
                stopbits=cfg["stopbits"],
                parity=cfg["parity"],
                timeout=0.05,
                write_timeout=2,
                rtscts=(cfg["flow"] == "RTS/CTS"),
                xonxoff=(cfg["flow"] == "XON/XOFF"),
            )
        except Exception as exc:  # noqa: BLE001
            return False, "打开失败: %s" % exc

        self.ser = ser
        self.thread = QThread()
        self.worker = SerialWorker(ser)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.data_ready.connect(self.data_received)
        self.worker.error.connect(self._on_worker_error)
        self.worker.finished.connect(self.thread.quit)
        self.thread.start()
        self.state_changed.emit(True)
        return True, ""

    def _on_worker_error(self, msg):
        self.close()
        self.error_occurred.emit(msg)

    def close(self):
        if self.worker is not None:
            self.worker.stop()
        if self.thread is not None:
            self.thread.quit()
            self.thread.wait(1200)
            if self.thread.isRunning():
                self.thread.terminate()
                self.thread.wait(300)
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:  # noqa: BLE001
                pass
        self.ser = None
        self.thread = None
        self.worker = None
        self.state_changed.emit(False)

    def write(self, data):
        if not self.is_open or not data:
            return False
        try:
            n = self.ser.write(data)
            self.ser.flush()
            self.bytes_sent.emit(n)
            return True
        except Exception as exc:  # noqa: BLE001
            self.close()
            self.error_occurred.emit("发送失败: %s" % exc)
            return False


# --------------------------------------------------------------------------- #
# 顶部配置栏（两种模式共用）
# --------------------------------------------------------------------------- #
class ConfigBar(QWidget):
    toggled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 10)
        outer.setSpacing(6)

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("串口配置")
        title.setObjectName("sectionTitle")
        head.addWidget(title)
        self.conn_badge = QLabel("未连接")
        self.conn_badge.setObjectName("chip")
        head.addWidget(self.conn_badge)
        head.addStretch(1)
        sub = QLabel("PyQt5  ·  pyserial")
        sub.setObjectName("hint")
        head.addWidget(sub)
        outer.addLayout(head)

        body = QWidget()
        self.grid = QGridLayout(body)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(2)
        outer.addWidget(body)
        self._col = 0
        self._row = 0

        self.port = QComboBox()
        self.port.setMinimumWidth(210)
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setObjectName("refreshBtn")
        self.refresh_btn.setFixedWidth(56)
        self.refresh_btn.clicked.connect(self.refresh_ports)
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(4)
        h.addWidget(self.port)
        h.addWidget(self.refresh_btn)
        self._field("串口", box, 3)

        self.baud = QComboBox()
        self.baud.setEditable(True)
        self.baud.addItems(BAUDRATES)
        self._field("波特率", self.baud)

        self.databits = QComboBox()
        self.databits.addItems(["8", "7", "6", "5"])
        self._field("数据位", self.databits)

        self.stopbits = QComboBox()
        self.stopbits.addItems(["1", "1.5", "2"])
        self._field("停止位", self.stopbits)

        self.parity = QComboBox()
        self.parity.addItems(["None", "Even", "Odd", "Mark", "Space"])
        self._field("校验位", self.parity)

        self.flow = QComboBox()
        self.flow.addItems(["None", "RTS/CTS", "XON/XOFF"])
        self._field("流控", self.flow)

        self.encoding = QComboBox()
        self.encoding.addItems(ENCODINGS)
        self._field("编码", self.encoding)

        # 拉伸列放在按钮之前，把「打开串口」推到卡片右侧；按钮跨两行与输入框底边对齐
        self.grid.setColumnStretch(self._col, 1)
        self._col += 1
        self.open_btn = QPushButton("打开串口")
        self.open_btn.setObjectName("openBtn")
        self.open_btn.setFixedWidth(112)
        self.open_btn.clicked.connect(self.toggled.emit)
        self.grid.addWidget(self.open_btn, 0, self._col, 2, 1, Qt.AlignBottom)
        self.refresh_ports()

    def _field(self, label, widget, span=1):
        lab = QLabel(label)
        lab.setObjectName("fieldLabel")
        self.grid.addWidget(lab, self._row * 2, self._col)
        self.grid.addWidget(widget, self._row * 2 + 1, self._col, 1, span)
        self._col += span

    def refresh_ports(self):
        current = self.port.currentData() or self.port.currentText()
        self.port.blockSignals(True)
        self.port.clear()
        ports = sorted(list_ports.comports(), key=lambda p: p.device)
        for p in ports:
            desc = (p.description or "").strip()
            if desc and desc.lower() != "n/a":
                text = "%s  -  %s" % (p.device, desc)
            else:
                text = p.device
            self.port.addItem(text, p.device)
            # 紧凑布局下显示文本可能被裁切，悬停可看完整端口描述
            self.port.setItemData(self.port.count() - 1, text, Qt.ToolTipRole)
        if not ports:
            self.port.addItem("(未检测到串口)", "")
        idx = self.port.findData(current)
        if idx >= 0:
            self.port.setCurrentIndex(idx)
        self.port.blockSignals(False)

    def settings(self):
        stop = {"1": serial.STOPBITS_ONE,
                "1.5": serial.STOPBITS_ONE_POINT_FIVE,
                "2": serial.STOPBITS_TWO}[self.stopbits.currentText()]
        parity = {"None": serial.PARITY_NONE, "Even": serial.PARITY_EVEN,
                  "Odd": serial.PARITY_ODD, "Mark": serial.PARITY_MARK,
                  "Space": serial.PARITY_SPACE}[self.parity.currentText()]
        return {
            "port": self.port.currentData() or self.port.currentText(),
            "baudrate": self.baud.currentText().strip(),
            "bytesize": int(self.databits.currentText()),
            "stopbits": stop,
            "parity": parity,
            "flow": self.flow.currentText(),
            "encoding": self.encoding.currentText(),
        }

    def set_enabled(self, enabled):
        for w in (self.port, self.refresh_btn, self.baud, self.databits,
                  self.stopbits, self.parity, self.flow, self.encoding):
            w.setEnabled(enabled)

    def mark_opened(self, opened):
        self.set_enabled(not opened)
        self.open_btn.setText("关闭串口" if opened else "打开串口")
        self.open_btn.setObjectName("closeBtn" if opened else "openBtn")
        st = self.open_btn.style()
        st.unpolish(self.open_btn)
        st.polish(self.open_btn)
        self.conn_badge.setText("已连接" if opened else "未连接")
        color, bg = ("#15803d", "#e9f7ef") if opened else ("#64748b", "#eef2f8")
        self.conn_badge.setStyleSheet(
            "color:%s; background:%s; border-radius:9px; padding:2px 9px; font-size:11px;" % (color, bg))


# --------------------------------------------------------------------------- #
# 模式一：输出框模式
# --------------------------------------------------------------------------- #
def parse_hex(text):
    """宽松 hex 解析：支持空格/逗号/换行/0x 前缀"""
    cleaned = re.sub(r"0[xX]", " ", text)
    cleaned = re.sub(r"[^0-9a-fA-F\s]", " ", cleaned)
    hexstr = re.sub(r"\s+", "", cleaned)
    if not hexstr:
        return b""
    if len(hexstr) % 2:
        raise ValueError("HEX 数据长度必须为偶数（去掉分隔符与 0x 后）")
    return bytes.fromhex(hexstr)


# --------------------------------------------------------------------------- #
# Modbus 指令生成：RTU / ASCII / TCP
# --------------------------------------------------------------------------- #
MODBUS_FUNCS = [
    (0x01, "01 读线圈状态 (Read Coils)"),
    (0x02, "02 读离散输入 (Read Discrete Inputs)"),
    (0x03, "03 读保持寄存器 (Read Holding Registers)"),
    (0x04, "04 读输入寄存器 (Read Input Registers)"),
    (0x05, "05 写单个线圈 (Write Single Coil)"),
    (0x06, "06 写单个寄存器 (Write Single Register)"),
    (0x0F, "0F 写多个线圈 (Write Multiple Coils)"),
    (0x10, "10 写多个寄存器 (Write Multiple Registers)"),
]
READ_FUNCS = (0x01, 0x02, 0x03, 0x04)
SINGLE_FUNCS = (0x05, 0x06)
MULTI_FUNCS = (0x0F, 0x10)
QTY_LIMITS = {0x01: 2000, 0x02: 2000, 0x03: 125, 0x04: 125,
              0x05: 1, 0x06: 1, 0x0F: 1968, 0x10: 123}


def crc16_modbus(data):
    """Modbus RTU CRC16: 初值 0xFFFF, 多项式 0xA001 (反射), 返回整数(低字节在前)。"""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


def lrc_modbus(data):
    """Modbus ASCII LRC: 各字节之和的二进制补码。"""
    return (-sum(data)) & 0xFF


def parse_int(text):
    """Modbus 数值输入框统一解析规则：默认十进制，0x / 0X 前缀按十六进制。"""
    s = str(text).strip().lower()
    if not s:
        raise ValueError("数值不能为空")
    return int(s, 16 if s.startswith("0x") else 10)


def parse_number(text, label, lo, hi):
    """解析数值输入框并做范围校验，错误信息带字段名。"""
    try:
        val = parse_int(text)
    except ValueError:
        raise ValueError("%s格式无效（十进制，或 0x/0X 前缀十六进制）" % label)
    if not (lo <= val <= hi):
        raise ValueError("%s需在 %d - %d 之间（当前 %d）" % (label, lo, hi, val))
    return val


def build_modbus_pdu(func, addr, qty, write_bytes):
    """构造 PDU（功能码 + 数据），不含设备 ID / 校验 / MBAP 头。"""
    if not (0 <= addr <= 0xFFFF):
        raise ValueError("起始地址需在 0 - 65535 之间")
    limit = QTY_LIMITS.get(func, 1)
    if not (1 <= qty <= limit):
        raise ValueError("该功能的数量范围应为 1 - %d" % limit)
    if func in READ_FUNCS:
        return bytes([func]) + addr.to_bytes(2, "big") + qty.to_bytes(2, "big")
    if func in SINGLE_FUNCS:
        return bytes([func]) + addr.to_bytes(2, "big") + write_bytes[:2]
    if func in MULTI_FUNCS:
        need = (qty + 7) // 8 if func == 0x0F else qty * 2
        if len(write_bytes) < need:
            raise ValueError("写入数据至少需要 %d 个字节（当前 %d 个）" % (need, len(write_bytes)))
        return (bytes([func]) + addr.to_bytes(2, "big") + qty.to_bytes(2, "big")
                + bytes([need]) + write_bytes[:need])
    raise ValueError("不支持的功能码")


def build_modbus_frame(mode, unit, pdu, tid=1):
    """按 RTU / ASCII / TCP 封装为完整帧（字节流）。"""
    if mode == "RTU":
        body = bytes([unit]) + pdu
        crc = crc16_modbus(body)
        return body + bytes([crc & 0xFF, crc >> 8])
    if mode == "ASCII":
        body = bytes([unit]) + pdu
        body += bytes([lrc_modbus(body)])
        return b":" + body.hex().upper().encode("ascii") + b"\r\n"
    if mode == "TCP":
        length = 1 + len(pdu)
        return (tid.to_bytes(2, "big") + b"\x00\x00" + length.to_bytes(2, "big")
                + bytes([unit]) + pdu)
    raise ValueError("未知的 Modbus 形式: %s" % mode)


def hex_bytes(frame):
    """字节流转空格分隔的大写 HEX 字符串。"""
    return " ".join("%02X" % b for b in frame)


class ModbusDialog(QDialog):
    """设置 Modbus 参数并实时预览完整指令；确定后回填发送框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result_hex = ""
        self.setWindowTitle("Modbus 指令生成")
        self.setMinimumWidth(600)
        self.setStyleSheet(STYLE)
        self._build_ui()
        self._on_form_changed()
        self._update_preview()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)
        title = section_title("Modbus 指令生成")
        root.addWidget(title)
        tip = QLabel("数值默认十进制，0x/0X 前缀按十六进制；完整帧以 HEX 字节回填发送框")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        root.addWidget(tip)

        card = QWidget()
        card.setObjectName("dlgCard")
        g = QGridLayout(card)
        g.setContentsMargins(16, 14, 16, 14)
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(10)

        self.mode = QComboBox()
        self.mode.addItems(["RTU", "ASCII", "TCP"])
        self.unit = QLineEdit("1")
        self.unit.setPlaceholderText("十进制或 0x/0X 前缀，0 - 255")
        self.func = QComboBox()
        for code, label in MODBUS_FUNCS:
            self.func.addItem(label, code)
        self.func.setCurrentIndex(2)  # 默认 03 读保持寄存器
        self.addr = QLineEdit("0")
        self.addr.setPlaceholderText("十进制或 0x/0X 前缀，0 - 65535")
        self.qty = QLineEdit("10")
        self.qty.setPlaceholderText("十进制或 0x/0X 前缀")
        self.data_edit = QLineEdit()
        self.tid = QLineEdit("1")
        self.tid.setPlaceholderText("十进制或 0x/0X 前缀，0 - 65535")

        g.addWidget(field_label("协议形式"), 0, 0)
        g.addWidget(self.mode, 0, 1)
        g.addWidget(field_label("通讯设备 ID"), 0, 2)
        g.addWidget(self.unit, 0, 3)
        g.addWidget(field_label("通讯指令（功能码）"), 1, 0)
        g.addWidget(self.func, 1, 1, 1, 3)
        g.addWidget(field_label("操作数据地址"), 2, 0)
        g.addWidget(self.addr, 2, 1)
        g.addWidget(field_label("操作数据数量"), 2, 2)
        g.addWidget(self.qty, 2, 3)
        g.addWidget(field_label("写入值 / 数据"), 3, 0)
        g.addWidget(self.data_edit, 3, 1, 1, 3)
        g.addWidget(field_label("TCP 事务 ID"), 4, 0)
        g.addWidget(self.tid, 4, 1)
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)
        root.addWidget(card)

        self.preview = QPlainTextEdit()
        self.preview.setObjectName("hexPreview")
        self.preview.setReadOnly(True)
        self.preview.setFixedHeight(86)
        self.preview.setPlaceholderText("完整指令 HEX 预览 …")
        root.addWidget(self.preview)
        self.info = QLabel("")
        self.info.setObjectName("hint")
        self.info.setWordWrap(True)
        root.addWidget(self.info)

        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        self.ok_btn = QPushButton("确定")
        self.ok_btn.setObjectName("primaryBtn")
        self.ok_btn.setDefault(True)
        self.ok_btn.clicked.connect(self._on_accept)
        btns.addWidget(cancel)
        btns.addWidget(self.ok_btn)
        root.addLayout(btns)

        for w in (self.mode, self.func):
            w.currentIndexChanged.connect(self._on_form_changed)
        for w in (self.unit, self.addr, self.qty, self.data_edit, self.tid):
            w.textChanged.connect(lambda *_: self._update_preview())

    def _on_form_changed(self, *_):
        func = self.func.currentData()
        mode = self.mode.currentText()
        is_single = func in SINGLE_FUNCS
        is_multi = func in MULTI_FUNCS
        self.qty.setEnabled(not is_single)
        if is_single:
            self.qty.setText("1")
        self.data_edit.setEnabled(is_single or is_multi)
        if func == 0x05:
            self.data_edit.setPlaceholderText("默认十进制，0x/0X 前缀十六进制；0xFF00 = ON，0 = OFF")
        elif func == 0x06:
            self.data_edit.setPlaceholderText("单寄存器值 0 - 65535，默认十进制，0x/0X 前缀十六进制")
        elif func == 0x0F:
            self.data_edit.setPlaceholderText("HEX 字节序列（空格分隔，支持 0x 前缀），按位打包线圈，如 0F 00")
        elif func == 0x10:
            self.data_edit.setPlaceholderText("HEX 字节序列（空格分隔，支持 0x 前缀），每寄存器 2 字节，如 00 0A 00 14")
        else:
            self.data_edit.setPlaceholderText("读类功能码无需写入数据")
        self.tid.setEnabled(mode == "TCP")
        self._update_preview()

    def _collect(self):
        mode = self.mode.currentText()
        unit = parse_number(self.unit.text(), "通讯设备 ID", 0, 255)
        func = self.func.currentData()
        if mode == "RTU" and unit > 247:
            raise ValueError("RTU 设备 ID 需在 0 - 247 之间（0 为广播）")
        addr = parse_number(self.addr.text(), "操作数据地址", 0, 0xFFFF)
        qty = parse_number(self.qty.text(), "操作数据数量", 1, 2000) if self.qty.isEnabled() else 1
        write = b""
        if func in SINGLE_FUNCS:
            val = parse_number(self.data_edit.text(), "写入值", 0, 0xFFFF)
            write = val.to_bytes(2, "big")
        elif func in MULTI_FUNCS:
            write = parse_hex(self.data_edit.text())
        pdu = build_modbus_pdu(func, addr, qty, write)
        tid = parse_number(self.tid.text(), "TCP 事务 ID", 0, 0xFFFF)
        return mode, unit, pdu, tid

    def _update_preview(self):
        try:
            frame = build_modbus_frame(*self._collect())
        except ValueError as exc:
            self.preview.setPlainText("[!] " + str(exc))
            self.info.setText("修正输入后自动生成指令")
            self.ok_btn.setEnabled(False)
            return
        self.preview.setPlainText(hex_bytes(frame))
        self.ok_btn.setEnabled(True)
        mode = self.mode.currentText()
        n = len(frame)
        if mode == "RTU":
            self.info.setText("设备ID + PDU + CRC16(低字节在前) · 共 %d 字节" % n)
        elif mode == "ASCII":
            self.info.setText("':' + HEX 文本 + LRC + CR LF · 共 %d 字节 · 原文 %s"
                              % (n, frame.decode("ascii").strip()))
        else:
            self.info.setText("MBAP(事务/协议/长度/单元) + PDU · 长度字段 %d · 共 %d 字节"
                              % (int.from_bytes(frame[4:6], "big"), n))

    def _on_accept(self):
        try:
            frame = build_modbus_frame(*self._collect())
        except ValueError as exc:
            self.preview.setPlainText("[!] " + str(exc))
            self.ok_btn.setEnabled(False)
            return
        self.result_hex = hex_bytes(frame)
        self.accept()


class FrameModeWidget(QWidget):
    """接收框 + 发送框，经典串口调试助手布局"""

    def __init__(self, manager, get_encoding, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.get_encoding = get_encoding
        self._rx_tail = bytearray()      # 文本模式下未凑成一行的残留
        self._paused_cache = bytearray()
        self._recv_text = ""
        self._hex_line_open = False     # HEX 当前逻辑行是否已开始
        self._hex_last_ms = 0.0        # HEX 当前行最后一次追加时刻（monotonic, ms）
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # --- 接收选项工具条 ---
        recv_toolbar = QWidget()
        recv_toolbar.setObjectName("toolbar")
        bar = QHBoxLayout(recv_toolbar)
        bar.setContentsMargins(11, 6, 11, 6)
        bar.setSpacing(13)
        bar.addWidget(section_title("接收数据"))
        bar.addWidget(vline())
        self.hex_show = QCheckBox("HEX 显示")
        self.timestamp = QCheckBox("时间戳")
        self.auto_scroll = QCheckBox("自动滚动")
        self.auto_scroll.setChecked(True)
        self.pause = QCheckBox("暂停显示")
        for w in (self.hex_show, self.timestamp, self.auto_scroll, self.pause):
            bar.addWidget(w)
        self.hex_show.setToolTip("以空格分隔的 HEX 显示；同一分行间隔内的数据合为一行")
        bar.addWidget(field_label("分行间隔"))
        self.hex_gap = QSpinBox()
        self.hex_gap.setRange(10, 5000)
        self.hex_gap.setValue(100)
        self.hex_gap.setSuffix(" ms")
        self.hex_gap.setFixedWidth(88)
        self.hex_gap.setToolTip("HEX 显示时，间隔超过该时间后到达的数据另起一行")
        bar.addWidget(self.hex_gap)
        self.hex_show.toggled.connect(self._on_hex_show_toggled)
        self.pause.toggled.connect(self._on_pause_toggled)
        bar.addStretch(1)
        self.clear_recv_btn = QPushButton("清空接收")
        self.save_recv_btn = QPushButton("保存接收")
        self.clear_recv_btn.clicked.connect(self.clear_recv)
        self.save_recv_btn.clicked.connect(self.save_recv)
        bar.addWidget(self.clear_recv_btn)
        bar.addWidget(self.save_recv_btn)
        root.addWidget(recv_toolbar)

        self.recv = QPlainTextEdit()
        self.recv.setObjectName("recvBox")
        self.recv.setReadOnly(True)
        self.recv.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.recv.setMaximumBlockCount(20000)
        self.recv.setPlaceholderText("接收数据显示区 …")

        # --- 发送区 ---
        send_panel = QWidget()
        sv = QVBoxLayout(send_panel)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(8)
        self.send = QPlainTextEdit()
        self.send.setObjectName("sendBox")
        self.send.setPlaceholderText("在此输入要发送的内容；Ctrl+Enter 快捷发送")
        self.send.setMaximumBlockCount(2000)
        self.send.installEventFilter(self)
        sv.addWidget(self.send, 1)

        send_toolbar = QWidget()
        send_toolbar.setObjectName("toolbar")
        sbar = QHBoxLayout(send_toolbar)
        sbar.setContentsMargins(11, 6, 11, 6)
        sbar.setSpacing(10)
        sbar.addWidget(section_title("发送数据"))
        sbar.addWidget(vline())
        sbar.addWidget(field_label("换行"))
        self.newline = QComboBox()
        self.newline.addItems(["无", "CR (\\r)", "LF (\\n)", "CRLF (\\r\\n)"])
        self.newline.setFixedWidth(105)
        sbar.addWidget(self.newline)
        self.hex_send = QCheckBox("HEX 发送")
        self.auto_send = QCheckBox("定时发送")
        sbar.addWidget(self.hex_send)
        sbar.addWidget(self.auto_send)
        self.interval = QSpinBox()
        self.interval.setRange(10, 600000)
        self.interval.setValue(1000)
        self.interval.setSuffix(" ms")
        self.interval.setFixedWidth(95)
        sbar.addWidget(self.interval)
        self.modbus_btn = QPushButton("Modbus 指令")
        self.modbus_btn.setObjectName("modbusBtn")
        self.modbus_btn.setToolTip("生成 Modbus RTU / ASCII / TCP 完整帧")
        self.modbus_btn.clicked.connect(self.open_modbus)
        sbar.addWidget(self.modbus_btn)
        sbar.addStretch(1)
        self.clear_send_btn = QPushButton("清空发送")
        self.clear_send_btn.clicked.connect(self.send.clear)
        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.clicked.connect(self.do_send)
        sbar.addWidget(self.clear_send_btn)
        sbar.addWidget(self.send_btn)
        sv.addWidget(send_toolbar)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.recv)
        splitter.addWidget(send_panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([420, 150])
        root.addWidget(splitter, 1)

        self.auto_timer = QTimer(self)
        self.auto_timer.setInterval(self.interval.value())
        self.auto_timer.timeout.connect(self.do_send)
        self.interval.valueChanged.connect(self.auto_timer.setInterval)
        self.auto_send.toggled.connect(self._on_auto_toggled)

    def open_modbus(self):
        """弹出指令生成对话框，确定后把完整帧的 HEX 回填到发送框。"""
        dlg = ModbusDialog(self)
        if dlg.exec_() != QDialog.Accepted or not dlg.result_hex:
            return
        self.send.setPlainText(dlg.result_hex)
        self.hex_send.setChecked(True)
        self.newline.setCurrentIndex(0)  # 帧自带边界，不再追加换行符
        self.send.setFocus()

    def _on_auto_toggled(self, on):
        if on and not self.manager.is_open:
            self.auto_send.setChecked(False)
            return
        if on:
            self.auto_timer.start()
        else:
            self.auto_timer.stop()

    def on_connection_changed(self, opened):
        self.send_btn.setEnabled(opened)
        if not opened and self.auto_send.isChecked():
            self.auto_send.setChecked(False)

    def eventFilter(self, obj, event):
        if obj is self.send and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and (event.modifiers() & Qt.ControlModifier):
                self.do_send()
                return True
        return super().eventFilter(obj, event)

    def do_send(self):
        if not self.manager.is_open:
            return
        text = self.send.toPlainText()
        if not text:
            return
        try:
            if self.hex_send.isChecked():
                data = parse_hex(text)
            else:
                data = text.encode(self.get_encoding(), errors="replace")
        except ValueError as exc:
            self.error_hint(str(exc))
            return
        nl = {"无": b"", "CR (\\r)": b"\r", "LF (\\n)": b"\n",
              "CRLF (\\r\\n)": b"\r\n"}[self.newline.currentText()]
        self.manager.write(data + nl)

    @staticmethod
    def _stamp():
        return "[%s] " % datetime.now().strftime("%H:%M:%S.%f")[:-3]

    def _end_current_line(self):
        """接收区末尾不是换行时补一个换行，结束当前逻辑行。"""
        if self._recv_text and not self._recv_text.endswith("\n"):
            self._append_text("\n")
        self._hex_line_open = False

    def _on_hex_show_toggled(self, _on):
        # 切换显示模式时收尾，避免 HEX 行与文本行粘连
        self._end_current_line()
        self._rx_tail.clear()

    def _append_hex(self, data):
        """HEX 显示：分行间隔内的数据合为一行，超出间隔后到达的数据另起一行。"""
        now = time.monotonic() * 1000.0
        if self._hex_line_open and now - self._hex_last_ms > self.hex_gap.value():
            self._end_current_line()
        prefix = ""
        if not self._hex_line_open:
            if self.timestamp.isChecked():
                prefix = self._stamp()
            self._hex_line_open = True
        self._append_text(prefix + " ".join("%02X" % b for b in data) + " ")
        self._hex_last_ms = now

    def error_hint(self, msg):
        self._end_current_line()
        self._append_text("[!] %s\n" % msg)

    def _on_pause_toggled(self, paused):
        if not paused and self._paused_cache:
            cached = bytes(self._paused_cache)
            self._paused_cache.clear()
            self.on_data(cached)

    def on_data(self, data):
        if self.pause.isChecked():
            self._paused_cache.extend(data)
            return
        if self._paused_cache:
            data = bytes(self._paused_cache) + data
            self._paused_cache.clear()
        if self.hex_show.isChecked():
            self._append_hex(data)
        else:
            self._rx_tail.extend(data)
            # 统一 CRLF / 单独 CR 为 LF 再切行，兼容只发 \r 的设备
            raw = bytes(self._rx_tail).replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            parts = raw.split(b"\n")
            self._rx_tail = bytearray(parts[-1])
            lines = parts[:-1]
            if not lines:
                return
            enc = self.get_encoding()
            out = []
            for line in lines:
                s = line.decode(enc, errors="replace").rstrip("\r")
                if self.timestamp.isChecked():
                    out.append(self._stamp() + s)
                else:
                    out.append(s)
            self._append_text("\n".join(out) + "\n")

    def _append_text(self, text):
        if not text:
            return
        append_text(self.recv, text, self.auto_scroll.isChecked())
        self._recv_text += text

    def clear_recv(self):
        self.recv.clear()
        self._recv_text = ""
        self._rx_tail.clear()
        self._paused_cache.clear()
        self._hex_line_open = False
        self._hex_last_ms = 0.0

    def save_recv(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存接收数据", "recv_%s.txt" %
                                             datetime.now().strftime("%Y%m%d_%H%M%S"),
                                             "文本文件 (*.txt);;所有文件 (*)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self._recv_text or self.recv.toPlainText())
            except OSError as exc:
                self.error_hint("保存失败: %s" % exc)


# --------------------------------------------------------------------------- #
# 模式二：终端模式
# --------------------------------------------------------------------------- #
class TerminalEdit(QPlainTextEdit):
    """把键盘事件变成"发送"动作的终端显示控件"""
    typed = pyqtSignal(str)          # 可打印字符（含中文）
    enter_pressed = pyqtSignal()
    backspace_pressed = pyqtSignal()
    control_key = pyqtSignal(str)    # 'copy', 'etx', 'tab', 'esc' ...
    paste_text = pyqtSignal(str)

    def keyPressEvent(self, event):
        key = event.key()
        mods = event.modifiers()
        ctrl = bool(mods & Qt.ControlModifier)
        text = event.text()

        if ctrl and key == Qt.Key_C and self.textCursor().hasSelection():
            self.control_key.emit("copy")
            return
        if ctrl and key == Qt.Key_V:
            from PyQt5.QtWidgets import QApplication
            txt = QApplication.clipboard().text()
            if txt:
                self.paste_text.emit(txt)
            return
        if ctrl and key == Qt.Key_C:
            self.control_key.emit("etx")
            return
        if key in (Qt.Key_Return, Qt.Key_Enter):
            self.enter_pressed.emit()
            return
        if key in (Qt.Key_Backspace, Qt.Key_Delete):
            self.backspace_pressed.emit()
            return
        if key == Qt.Key_Tab:
            self.control_key.emit("tab")
            return
        if key == Qt.Key_Escape:
            self.control_key.emit("esc")
            return
        if key in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right,
                   Qt.Key_PageUp, Qt.Key_PageDown, Qt.Key_Home, Qt.Key_End):
            super().keyPressEvent(event)   # 允许浏览/选择文本
            return
        if text and not ctrl and text.isprintable():
            self.typed.emit(text)
            return
        super().keyPressEvent(event)


# ANSI 转义序列：CSI（\x1b[ ... 终止字母）与 OSC（\x1b] ... BEL/ST）
ANSI_TOKEN = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
# SGR 子集：\x1b[<params>m，用于前景色 / 粗体 / 复位
ANSI_SGR = re.compile(r"^\x1b\[([0-9;]*)m$")

# 30-37 / 90-97 前景色，按深色终端背景优化过的亮色板
# 30（黑）在深色底上不可读，映射为中灰
ANSI_FG = ["#7a8699", "#f87171", "#4ade80", "#fbbf24",
           "#60a5fa", "#e879f9", "#22d3ee", "#e2e8f0"]
ANSI_FG_BRIGHT = ["#9aa7ba", "#ff8a8a", "#86efac", "#fde047",
                  "#93c5fd", "#f0abfc", "#67e8f9", "#ffffff"]


def split_incomplete_escape(text):
    """把结尾未闭合的 ESC 序列预留出来，等下一批数据拼接后再解析。"""
    idx = text.rfind("\x1b")
    if idx < 0:
        return text, ""
    tail = text[idx:]
    if ANSI_TOKEN.match(tail):
        return text, ""
    return text[:idx], tail


class TerminalModeWidget(QWidget):
    """类 MobaXterm 串口终端：单界面，输入即发送，收发同屏"""

    def __init__(self, manager, get_encoding, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.get_encoding = get_encoding
        self._local_chars = 0        # 当前行由本地回显产生的字符数，用于限制退格
        self._pending = bytearray()  # 合并刷新缓冲
        self._ansi_buf = ""          # 跨数据块未闭合的 ESC 序列
        self._ansi_format = QTextCharFormat()  # 跨数据块保持的 SGR 字符格式
        self._log = []
        self._build_ui()
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(20)
        self._flush_timer.timeout.connect(self._flush_pending)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)
        term_toolbar = QWidget()
        term_toolbar.setObjectName("toolbar")
        bar = QHBoxLayout(term_toolbar)
        bar.setContentsMargins(11, 6, 11, 6)
        bar.setSpacing(11)
        bar.addWidget(section_title("终端会话"))
        bar.addWidget(vline())
        self.echo = QCheckBox("本地回显")
        self.echo.setChecked(True)
        bar.addWidget(self.echo)
        bar.addWidget(field_label("Enter"))
        self.enter_seq = QComboBox()
        self.enter_seq.addItems(["CR (\\r)", "LF (\\n)", "CRLF (\\r\\n)"])
        self.enter_seq.setFixedWidth(105)
        bar.addWidget(self.enter_seq)
        bar.addWidget(field_label("退格"))
        self.bs_seq = QComboBox()
        self.bs_seq.addItems(["DEL (0x7F)", "BS (0x08)"])
        self.bs_seq.setFixedWidth(105)
        bar.addWidget(self.bs_seq)
        self.cr_as_lf = QCheckBox("\\r 视为换行")
        self.cr_as_lf.setChecked(True)
        bar.addWidget(self.cr_as_lf)
        self.auto_scroll = QCheckBox("自动滚动")
        self.auto_scroll.setChecked(True)
        bar.addWidget(self.auto_scroll)
        bar.addStretch(1)
        self.font_size = QSpinBox()
        self.font_size.setRange(9, 28)
        self.font_size.setValue(13)
        self.font_size.setSuffix(" pt")
        self.font_size.setFixedWidth(75)
        self.font_size.valueChanged.connect(self._apply_font)
        bar.addWidget(self.font_size)
        self.clear_btn = QPushButton("清屏")
        self.clear_btn.clicked.connect(self.clear_screen)
        self.save_btn = QPushButton("保存日志")
        self.save_btn.clicked.connect(self.save_log)
        bar.addWidget(self.clear_btn)
        bar.addWidget(self.save_btn)
        root.addWidget(term_toolbar)

        self.edit = TerminalEdit()
        self.edit.setObjectName("terminal")
        self.edit.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.edit.setMaximumBlockCount(10000)
        self.edit.setUndoRedoEnabled(False)
        self.edit.typed.connect(self._on_typed)
        self.edit.paste_text.connect(self._on_paste)
        self.edit.enter_pressed.connect(self._on_enter)
        self.edit.backspace_pressed.connect(self._on_backspace)
        self.edit.control_key.connect(self._on_control)
        root.addWidget(self.edit, 1)

        tip = QLabel("直接键盘输入即发送 · Ctrl+V 粘贴发送 · Ctrl+C（无选中）发送 0x03 · "
                     "选中文本时 Ctrl+C 复制 · Enter 发送换行序列")
        tip.setObjectName("hint")
        root.addWidget(tip)
        self._apply_font()

    def _apply_font(self):
        # Qt 样式表的 font 属性优先级高于 QWidget.setFont()，主样式表曾固定
        # #terminal 的 font-size，导致 setFont 不改变实际字号。
        # 改用控件级样式表只声明字号；配色、边框、字体族仍由主样式表提供。
        self.edit.setStyleSheet(
            "QPlainTextEdit#terminal { font-size: %dpt; }" % self.font_size.value())

    # ---- 输入 ----
    def _write(self, data):
        self.manager.write(data)

    def _on_typed(self, text):
        self._write(text.encode(self.get_encoding(), errors="replace"))
        if self.echo.isChecked():
            self._insert(text)
            self._local_chars += len(text)

    def _on_paste(self, text):
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        enc = self.get_encoding()
        seq = {"CR (\\r)": b"\r", "LF (\\n)": b"\n",
               "CRLF (\\r\\n)": b"\r\n"}[self.enter_seq.currentText()]
        lines = text.split("\n")
        buf = bytearray()
        for i, line in enumerate(lines):
            buf.extend(line.encode(enc, errors="replace"))
            if i < len(lines) - 1:
                buf.extend(seq)
        self._write(bytes(buf))
        if self.echo.isChecked():
            self._insert(text)
            if len(lines) > 1:
                self._local_chars = len(lines[-1])
            else:
                self._local_chars += len(text)

    def _on_enter(self):
        seq = {"CR (\\r)": b"\r", "LF (\\n)": b"\n",
               "CRLF (\\r\\n)": b"\r\n"}[self.enter_seq.currentText()]
        self._write(seq)
        if self.echo.isChecked():
            self._insert("\n")
        self._local_chars = 0

    def _on_backspace(self):
        self._write(b"\x7f" if self.bs_seq.currentIndex() == 0 else b"\x08")
        if self.echo.isChecked() and self._local_chars > 0:
            self._delete_last()
            self._local_chars -= 1

    def _on_control(self, name):
        if name == "copy":
            self.edit.copy()
        elif name == "etx":
            self._write(b"\x03")
        elif name == "tab":
            self._write(b"\t")
            if self.echo.isChecked():
                self._insert("    ")
                self._local_chars += 4
        elif name == "esc":
            self._write(b"\x1b")

    # ---- 显示 ----
    def _insert(self, text):
        append_text(self.edit, text, self.auto_scroll.isChecked())

    def _delete_last(self):
        cur = self.edit.textCursor()
        cur.movePosition(QTextCursor.End)
        cur.movePosition(QTextCursor.PreviousCharacter, QTextCursor.KeepAnchor)
        cur.removeSelectedText()
        self.edit.setTextCursor(cur)

    def on_data(self, data):
        self._pending.extend(data)
        if not self._flush_timer.isActive():
            self._flush_timer.start()

    def _handle_sgr(self, seq):
        """解析 SGR（ESC [ <params> m）更新当前字符格式；其他 CSI / OSC 一律忽略。"""
        m = ANSI_SGR.match(seq)
        if not m:
            return
        params = [int(p) if p else 0 for p in m.group(1).split(";")] or [0]
        for p in params:
            if p == 0:                        # \x1b[0m 复位（CSI_END）
                self._ansi_format = QTextCharFormat()
            elif p == 1:                      # 粗体
                self._ansi_format.setFontWeight(QFont.Bold)
            elif p == 22:                     # 取消粗体
                self._ansi_format.setFontWeight(QFont.Normal)
            elif 30 <= p <= 37:               # F_BLACK .. F_WHITE
                self._ansi_format.setForeground(QColor(ANSI_FG[p - 30]))
            elif 90 <= p <= 97:               # 亮色前景
                self._ansi_format.setForeground(QColor(ANSI_FG_BRIGHT[p - 90]))
            elif p == 39:                     # 默认前景色
                self._ansi_format.clearForeground()

    def _emit_plain(self, text, segments):
        """把普通文本（含回车、换行、退格、制表符）按当前颜色切成 (文本, 格式) 片段。"""
        fmt = QTextCharFormat(self._ansi_format)
        buf = []

        def flush():
            if buf:
                segments.append(("".join(buf), QTextCharFormat(fmt)))
                buf.clear()

        for ch in text:
            if ch == "\r":
                flush()
                if self.cr_as_lf.isChecked():
                    segments.append(("\n", QTextCharFormat(fmt)))
            elif ch == "\n":
                flush()
                segments.append(("\n", QTextCharFormat(fmt)))
            elif ch == "\b":
                flush()
                # 退格：删掉已生成片段末尾的一个字符
                for i in range(len(segments) - 1, -1, -1):
                    s, f = segments[i]
                    if s:
                        if len(s) == 1:
                            segments.pop(i)
                        else:
                            segments[i] = (s[:-1], f)
                        break
            elif ch == "\t":
                buf.append("    ")
            elif ch.isprintable() or ord(ch) >= 0x20:
                buf.append(ch)
        flush()

    def _flush_pending(self):
        if not self._pending:
            return
        raw = bytes(self._pending)
        self._pending.clear()
        self._log.append(raw)  # 日志保存原始字节流（含 ANSI 序列）
        # 拼接上一批未闭合的 ESC 序列，再把本批结尾未闭合的部分存起来
        text = self._ansi_buf + raw.decode(self.get_encoding(), errors="replace")
        text, self._ansi_buf = split_incomplete_escape(text)
        if len(self._ansi_buf) > 64:       # 异常数据兜底，避免无限累积
            self._ansi_buf = ""
        if not text:
            return
        segments = []
        pos = 0
        for m in ANSI_TOKEN.finditer(text):
            if m.start() > pos:
                self._emit_plain(text[pos:m.start()], segments)
            self._handle_sgr(m.group(0))
            pos = m.end()
        if pos < len(text):
            self._emit_plain(text[pos:], segments)
        if not segments:
            return
        append_segments(self.edit, segments, self.auto_scroll.isChecked())
        if any("\n" in s for s, _ in segments):
            self._local_chars = 0  # 远端换行后当前输入行已终结

    def on_connection_changed(self, opened):
        pass

    def clear_screen(self):
        self.edit.clear()
        self._local_chars = 0
        self._ansi_buf = ""
        self._ansi_format = QTextCharFormat()
        self._log = []

    def save_log(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存终端日志", "term_%s.log" %
                                             datetime.now().strftime("%Y%m%d_%H%M%S"),
                                             "日志文件 (*.log *.txt);;所有文件 (*)")
        if path:
            try:
                with open(path, "wb") as f:
                    for chunk in self._log:
                        f.write(chunk)
            except OSError:
                pass


# --------------------------------------------------------------------------- #
# 主窗口
# --------------------------------------------------------------------------- #
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口收发助手")
        self.resize(1040, 740)
        self.setMinimumSize(940, 640)
        self.settings = QSettings(APP_NAME, APP_NAME)
        self.rx_count = 0
        self.tx_count = 0
        self._rx_chunk = bytearray()

        self.manager = SerialManager(self)
        self.manager.data_received.connect(self._on_data)
        self.manager.error_occurred.connect(self._on_error)
        self.manager.state_changed.connect(self._on_state)
        self.manager.bytes_sent.connect(self._on_tx)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 8)
        root.setSpacing(8)

        self.config = ConfigBar()
        self.config.toggled.connect(self.toggle_port)
        root.addWidget(self.config)

        # 模式切换（分段控件）
        modebar = QHBoxLayout()
        modebar.setSpacing(10)
        seg = QWidget()
        seg.setObjectName("modeSeg")
        segl = QHBoxLayout(seg)
        segl.setContentsMargins(3, 3, 3, 3)
        segl.setSpacing(2)
        self.mode_frame = QRadioButton("框模式 · 接收框 / 发送框")
        self.mode_term = QRadioButton("终端模式 · 单界面命令行")
        self.mode_frame.setObjectName("modeTab")
        self.mode_term.setObjectName("modeTab")
        self.mode_frame.setChecked(True)
        grp = QButtonGroup(self)
        grp.addButton(self.mode_frame, 0)
        grp.addButton(self.mode_term, 1)
        grp.buttonClicked[int].connect(self.switch_mode)
        segl.addWidget(self.mode_frame)
        segl.addWidget(self.mode_term)
        modebar.addWidget(seg)
        modebar.addStretch(1)
        self.mode_hint = QLabel("两种模式共用同一串口，切换无需重新打开")
        self.mode_hint.setObjectName("hint")
        modebar.addWidget(self.mode_hint)
        root.addLayout(modebar)

        self.stack = QStackedWidget()
        self.frame_mode = FrameModeWidget(self.manager, self.get_encoding)
        self.term_mode = TerminalModeWidget(self.manager, self.get_encoding)
        self.stack.addWidget(self.frame_mode)
        self.stack.addWidget(self.term_mode)
        root.addWidget(self.stack, 1)

        # 状态栏
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.state_lbl = QLabel("○ 未连接")
        self.state_lbl.setObjectName("statusLabel")
        self.rx_lbl = QLabel("RX: 0 B")
        self.tx_lbl = QLabel("TX: 0 B")
        self.rx_lbl.setObjectName("rxLabel")
        self.tx_lbl.setObjectName("txLabel")
        self.port_lbl = QLabel("")
        self.port_lbl.setObjectName("hint")
        sb.addWidget(self.state_lbl)
        sb.addWidget(self.port_lbl, 1)
        sb.addPermanentWidget(self.rx_lbl)
        sb.addPermanentWidget(self.tx_lbl)
        reset = QPushButton("清零")
        reset.setFlat(True)
        reset.clicked.connect(self.reset_counter)
        sb.addPermanentWidget(reset)

        self._dispatch_timer = QTimer(self)
        self._dispatch_timer.setSingleShot(True)
        self._dispatch_timer.setInterval(15)
        self._dispatch_timer.timeout.connect(self._dispatch_data)

        self.load_settings()
        self.frame_mode.on_connection_changed(False)
        self.setStyleSheet(STYLE)

    def get_encoding(self):
        return self.config.encoding.currentText()

    def _set_status(self, text, color="#64748b"):
        self.state_lbl.setText(text)
        self.state_lbl.setStyleSheet("color:%s; font-weight:600;" % color)

    def switch_mode(self, index):
        self.stack.setCurrentIndex(index)
        if index == 0:
            self.frame_mode.send.setFocus()
        else:
            self.term_mode.edit.setFocus()

    def load_settings(self):
        s = self.settings
        cfg = self.config
        self._set_combo(cfg.baud, s.value("baudrate", "115200"))
        self._set_combo(cfg.databits, s.value("bytesize", "8"))
        self._set_combo(cfg.stopbits, s.value("stopbits", "1"))
        self._set_combo(cfg.parity, s.value("parity", "None"))
        self._set_combo(cfg.flow, s.value("flow", "None"))
        self._set_combo(cfg.encoding, s.value("encoding", "UTF-8"))
        port = s.value("port", "")
        if port:
            idx = cfg.port.findData(port)
            if idx >= 0:
                cfg.port.setCurrentIndex(idx)
        if s.value("mode", "0") == "1":
            self.mode_term.setChecked(True)
            self.switch_mode(1)
        self.resize(s.value("width", 1000, int), s.value("height", 720, int))

    @staticmethod
    def _set_combo(combo, value):
        value = str(value)
        idx = combo.findText(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        elif combo.isEditable():
            combo.setEditText(value)

    def save_settings(self):
        s = self.settings
        cfg = self.config.settings()
        s.setValue("baudrate", cfg["baudrate"])
        s.setValue("bytesize", cfg["bytesize"])
        s.setValue("stopbits", self.config.stopbits.currentText())
        s.setValue("parity", self.config.parity.currentText())
        s.setValue("flow", cfg["flow"])
        s.setValue("encoding", cfg["encoding"])
        s.setValue("port", cfg["port"])
        s.setValue("mode", self.stack.currentIndex())
        s.setValue("width", self.width())
        s.setValue("height", self.height())

    def toggle_port(self):
        if self.manager.is_open:
            self.manager.close()
            return
        cfg = self.config.settings()
        if not cfg["port"] or cfg["port"].startswith("("):
            self._set_status("○ 没有可用串口，点「刷新」试试", "#dc2626")
            return
        try:
            int(cfg["baudrate"])
        except ValueError:
            self._set_status("○ 波特率需为数字", "#dc2626")
            return
        ok, msg = self.manager.open(cfg)
        if not ok:
            self._set_status("○ " + msg, "#dc2626")

    def _on_state(self, opened):
        self.config.mark_opened(opened)
        self.frame_mode.on_connection_changed(opened)
        self.term_mode.on_connection_changed(opened)
        if opened:
            cfg = self.config.settings()
            self._set_status("● 已连接  %s @ %s" % (cfg["port"], cfg["baudrate"]), "#15803d")
            self.port_lbl.setText("%s 数据位 / %s 停止位 / %s 校验 / %s" %
                                  (cfg["bytesize"], self.config.stopbits.currentText(),
                                   self.config.parity.currentText(), cfg["encoding"]))
        else:
            self._set_status("○ 未连接")
            self.port_lbl.setText("")

    def _on_error(self, msg):
        self._set_status("○ 错误: %s" % msg, "#dc2626")

    def _on_data(self, data):
        self.rx_count += len(data)
        self.rx_lbl.setText("RX: %s B" % self._fmt(self.rx_count))
        self._rx_chunk.extend(data)
        if not self._dispatch_timer.isActive():
            self._dispatch_timer.start()

    def _dispatch_data(self):
        if not self._rx_chunk:
            return
        data = bytes(self._rx_chunk)
        self._rx_chunk.clear()
        page = self.stack.currentWidget()
        if page is not None:
            page.on_data(data)

    def _on_tx(self, n):
        self.tx_count += n
        self.tx_lbl.setText("TX: %s B" % self._fmt(self.tx_count))

    @staticmethod
    def _fmt(n):
        return "%.1f K" % (n / 1024.0) if n >= 1024 else str(n)

    def reset_counter(self):
        self.rx_count = self.tx_count = 0
        self.rx_lbl.setText("RX: 0 B")
        self.tx_lbl.setText("TX: 0 B")

    def closeEvent(self, event):
        self.save_settings()
        if self.manager.is_open:
            self.manager.close()
        super().closeEvent(event)


def app_icon():
    """加载应用图标：打包后从 _MEIPASS 取，开发环境从脚本同目录取。

    找不到文件不影响运行（只是没有窗口图标），因此不需要额外异常分支。
    """
    bases = (getattr(sys, "_MEIPASS", ""), os.path.dirname(os.path.abspath(__file__)))
    for base in bases:
        if not base:
            continue
        path = os.path.join(base, "SerialAssistant.ico")
        if os.path.isfile(path):
            icon = QIcon(path)
            if not icon.isNull():
                return icon
    return QIcon()


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setWindowIcon(app_icon())
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
