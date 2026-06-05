# HID Control

这个目录是从主项目里单独抽出来的 USB HID 键盘+鼠标控制模块，用来独立调试外挂盒子的模拟输入部分。

## 当前文件

| 文件 | 作用 |
| --- | --- |
| `setup_gadget.sh` | 配置 USB HID Gadget，推荐使用 `rockchip-both`（键鼠复合） |
| `controller.py` | 鼠标、键盘和游戏控制封装 |
| `hid_gadget.py` | Gadget 启停与 HID 节点辅助封装 |
| `test_mouse_hid.py` | 鼠标+键盘手动测试（移动、点击、长按、按键） |
| `config.yaml` | 独立控制参数 |
| `utils.py` | 独立日志和 YAML 配置加载 |

## 当前已知结论

- Orange Pi 5 Ultra 当前稳定路径是复用系统默认 `rockchip` gadget：

```bash
# 键盘 + 鼠标复合设备（推荐）
sudo bash setup_gadget.sh rockchip-both

# 仅鼠标（如果不需要键盘）
sudo bash setup_gadget.sh rockchip-mouse
```

- 暂时不要使用：

```bash
sudo bash setup_gadget.sh restart mouse
```

这个 `roco_gadget` 路径之前会让 UDC 退回 `default`，Windows 侧可能显示 `VID_0000&PID_0002` / 未知 USB 设备。

- **键盘+鼠标复合设备的关键修复**：RK3588 DWC3 控制器在 gadget 模式下，如果键盘 HID 同时占用 IN + OUT 端点（LED 指示灯），加上鼠标的 IN 端点共 3 个端点会触发资源冲突（dmesg: `hidg->req is NULL`, `End Point Request ERROR: -108`）。解决方案是键盘使用无 LED 输出版本的 HID 报告描述符 + `no_out_endpoint=1`，只占用 1 个 IN 端点，总计 2 个 IN 端点。

- HID 节点不固定，可能是 `/dev/hidg0`、`/dev/hidg1`、`/dev/hidg2` 等。`controller.py` 和 `test_mouse_hid.py` 会通过 configfs 的 major:minor 自动寻找对应节点：
  - `find_mouse_hid()` → 自动寻找 `hid.mouse` 设备
  - `find_keyboard_hid()` → 自动寻找 `hid.kbd` 设备
- 键盘设备以 `O_NONBLOCK` 模式打开，防止主机不轮询时 write() 阻塞 hang

## 快速测试

在 Windows 端已经识别到 HID 键盘+鼠标后：

```bash
cd /home/orangepi/Desktop/rock/hid_control

# 启动键鼠复合设备
sudo bash setup_gadget.sh rockchip-both

# 检查 UDC 状态
cat /sys/class/udc/fc000000.usb/state

# 测试键盘 + 鼠标
python3 test_mouse_hid.py

# 仅测试鼠标
python3 test_mouse_hid.py --mouse-only

# 仅测试键盘
python3 test_mouse_hid.py --kbd-only
```

期望 `state` 为：

```text
configured
```

`test_mouse_hid.py` 会依次测试：

**鼠标：**
1. 左右移动
2. 方形移动
3. 左键短按
4. 左键长按 1.5 秒

**键盘：**
1. 单键按下 (W)
2. 组合键 (Shift+A)
3. 输入文本 "hello"
4. 方向键

## Python 调用示例

### 鼠标 + 键盘复合控制

```python
from controller import (
    KeyboardController,
    MouseController,
    GameController,
    hid_transport_ready,
)

if not hid_transport_ready():
    raise RuntimeError("USB HID is not configured")

# 方式 1: 分别控制
mouse = MouseController()       # 自动检测设备路径
kbd = KeyboardController()      # 自动检测设备路径
mouse.open()
kbd.open()

mouse.move(80, 0)
mouse.click("left", duration=0.08)
kbd.tap("w", duration=0.1)
kbd.type_text("hello")

kbd.close()
mouse.close()

# 方式 2: 统一 GameController
from utils import load_config
config = load_config("config.yaml")
gc = GameController(config)
gc.open()
gc.throw_ball(target_x=500, target_y=300)  # 鼠标丢球
gc.interact()                                 # 键盘交互 (W)
gc.close()
```

### 仅鼠标控制

```python
from controller import MouseController, hid_transport_ready

if not hid_transport_ready():
    raise RuntimeError("USB HID is not configured")

mouse = MouseController()
mouse.open()
mouse.move(80, 0)
mouse.click("left", duration=0.08)
mouse.hold_for("left", duration=1.5)
mouse.close()
```

### 仅键盘控制

```python
from controller import KeyboardController, hid_transport_ready

if not hid_transport_ready():
    raise RuntimeError("USB HID is not configured")

kbd = KeyboardController()
kbd.open()
kbd.tap("enter", duration=0.05)
kbd.combo(["ctrl", "c"])       # Ctrl+C
kbd.type_text("hello world")
kbd.close()
```

## 排查命令

```bash
bash setup_gadget.sh status
ls -l /dev/hidg*
find /sys/kernel/config/usb_gadget -maxdepth 3 -type f -name UDC -print -exec cat {} \;
cat /sys/class/udc/fc000000.usb/state

# 检查 HID function 是否都已创建
find /sys/kernel/config/usb_gadget -name "hid.*" -type d
```

如果 Windows 仍然显示未知 USB 设备，优先确认 `state` 是否为 `configured`。如果一直是 `default` 或 `not attached`，先不要调 Python 控制代码，问题仍在 USB gadget 枚举链路。
