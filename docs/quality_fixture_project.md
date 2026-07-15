# 香橙派 + GD32 质检工装项目梳理

## 1. 这个项目要做什么

目标是把香橙派和 GD32F503 转接板组合成一个质检工装，用来检测 MC 和 MCU 相关设备是否正常。

整体分工先按这个方向走：

- GD32 负责靠近硬件的一侧：采集 CAN、串口、ADC、GPIO 等原始信息。
- GD32 把采到的数据整理成稳定的串口文本协议，通过板上 UART 发给香橙派。
- 香橙派负责上层处理：接收 GD32 数据，做算法判断，生成检测结果。
- 香橙派提供结果展示页面，用户用手机连接香橙派热点，或者通过 USB 接口连接香橙派后查看页面。
- 后续手机侧可以做 App 或小程序，用于更友好地展示检测流程、结果和历史记录。

第一阶段先不追求页面和算法一次到位，先把“GD32 能稳定发数据，香橙派能稳定收到数据”跑通。

## 2. 资料


-  `orangepi_zero2w_demo_v1.0.pdf` 原理图。
- 

已经确认过的关键连接：

- J-Link 下载口：
  - SWDIO -> GD32 PA13
  - SWCLK -> GD32 PA14
  - RESET -> GD_RST
  - VTref -> DC3.3V
  - GND -> GND
- GD32 和香橙派主串口：
  - GD32 PA2 / USART1_TX -> 香橙派 PI6 / UART2_RX
  - GD32 PA3 / USART1_RX <- 香橙派 PI5 / UART2_TX
- GD32 和香橙派备用串口：
  - GD32 PB10 / USART2_TX -> 香橙派 PH3 / UART5_RX
  - GD32 PB11 / USART2_RX <- 香橙派 PH2 / UART5_TX
- CAN：
  - CAN0：PB8 / PB9
  - CAN1：PB12 / PB13
- ADC 检测信号里已经看到：
  - PA0
  - PA1
  - PA4
  - PA5
  - PA6

## 3. 当前第一版软件方案

第一版先做一个独立 GD32 工程：

```text
quality_fixture_gd32/
```

它的职责：

- 初始化 USART1，波特率 115200，和香橙派 UART2 通信。
- 初始化 CAN0 和 CAN1，当前先按 500 kbit/s 接收。
- 初始化 ADC0，采 PA0、PA1、PA4、PA5、PA6 的原始 12bit 值。
- 周期性通过串口输出状态行。
- 收到 CAN 报文后，立刻通过串口输出 CAN 行。
- 支持香橙派发送简单命令，比如 `PING`、`ID?`、`STAT?`。

第一版串口协议使用纯文本，方便直接用 `cat /dev/ttyS2` 看。

启动时 GD32 会输出几行启动阶段信息：

```text
BOOT,stage=uart,gd32f503r_quality_fixture,uart=usart1,baud=115200
BOOT,stage=adc
BOOT,stage=can,can=500k
BOOT,stage=ready,gd32f503r_quality_fixture
```

周期状态行类似：

```text
STAT,seq=1,can0=0,can1=0,can_err=0,pa0=1234,pa1=1200,pa4=3021,pa5=4090,pa6=4088
```

收到 CAN 报文时输出类似：

```text
CAN,bus=1,count=3,type=std,id=0x00000123,rtr=0,len=8,data=1122334455667788
```

香橙派可以发：

```text
PING
ID?
STAT?
```

GD32 会分别返回：

```text
PONG
ID,gd32f503r_quality_fixture,uart=usart1,baud=115200
STAT,...
```

## 4. 香橙派侧下一步要做什么

香橙派侧先按最小闭环来做：

1. 确认 UART2 已经在系统里打开。
2. 确认系统里能看到 `/dev/ttyS2`。
3. 设置串口参数为 115200 8N1。
4. 用 `cat /dev/ttyS2` 看 GD32 是否输出 `BOOT` 和 `STAT`。
5. 用 `echo PING > /dev/ttyS2` 看是否返回 `PONG`。
6. 写一个 Python 脚本持续读取串口，把 `STAT` 和 `CAN` 行解析成结构化数据。
7. 在 Python 里加入质检算法判断。
8. 用 Web 服务把结果展示出来。

页面展示第一版可以非常简单：

- 当前连接状态
- GD32 心跳时间
- CAN0 / CAN1 收包计数
- ADC 原始值和换算值
- 每个检测项 PASS / FAIL
- 总体检测结论

## 5. 后续建议的目录结构

可以逐步整理成这样：

```text
quality_fixture_gd32/       GD32 固件
quality_fixture_pi/         香橙派 Python 服务
docs/                       项目文档
openocd/                    烧录配置
third_party/                GD32 官方库
```

香橙派侧后面建议再建：

```text
quality_fixture_pi/
  serial_reader.py
  protocol.py
  detector.py
  web_app.py
  static/
  templates/
```

当前已经先创建第一版：

```text
quality_fixture_pi/serial_reader.py
```

这个脚本不依赖 `pyserial`，只用 Python 标准库，适合先在香橙派上快速验证 `/dev/ttyS2` 是否能收到 GD32 数据。

## 6. 烧录和调试流程

### 6.1 J-Link 接线

J-Link 只用于调试和烧录，不要让 J-Link 给板子主供电。推荐接法：

```text
J-Link GND    -> 板子 GND
J-Link VTref  -> 板子 DC3.3V
J-Link SWDIO  -> SWDIO
J-Link SWCLK  -> SWCLK
J-Link RESET  -> GD_RST
```

板子可以由自己的 Type-C、底板或外部电源供电。J-Link 的 `VTref` 只是电平参考。

### 6.2 编译

```bash
cd /Users/lijing/workspace/GD32F503R/quality_fixture_gd32
make
```

当前工程产物：

```text
build/gd32f503r_quality_fixture.elf
build/gd32f503r_quality_fixture.bin
```

### 6.3 烧录

普通情况下可以直接烧录：

```bash
make flash
```

如果芯片因为旧程序异常导致 OpenOCD 停不住，使用 BOOT0 救援方式：

1. 断电。
2. 临时把 `BOOT0` 拉到 `DC3.3V`。
3. 上电。
4. 执行：

```bash
make flash-boot0
```

看到下面这行说明烧录成功：

```text
GD32F503 direct flash: verify OK
```

烧录成功后：

1. 断电。
2. 断开 `BOOT0 -> DC3.3V`。
3. 确认 `BOOT0` 恢复默认低电平。
4. 重新上电运行。

### 6.4 判断 BOOT0 救援是否成功

BOOT0 拉高后，用 OpenOCD 检查：

```bash
openocd -f ../openocd/gd32f503r_jlink_base.cfg \
  -c "init" \
  -c "targets" \
  -c "halt" \
  -c "reg pc" \
  -c shutdown
```

如果看到 PC 在 `0x1fff....`，说明芯片正在系统启动区，不是在用户 Flash，救援状态正确：

```text
pc: 0x1fffb920
```

## 7. 香橙派 UART2 配置和验证

### 7.1 开启 UART2

香橙派使用 Armbian 时，在 `/boot/armbianEnv.txt` 中启用 overlay：

```text
overlays=uart2-pi uart5
```

重启后确认 UART2 已经绑定：

```bash
dmesg | grep -Ei '5000800|ttyS2|uart2'
```

正常应看到：

```text
5000800.serial: ttyS2 at MMIO 0x5000800 ... is a 16550A
```

确认 PI5/PI6 已经切到 UART2：

```bash
sudo grep -R "PI5\|PI6\|5000800" /sys/kernel/debug/pinctrl 2>/dev/null | head
```

正常应看到：

```text
pin 261 (PI5): device 5000800.serial function uart2
pin 262 (PI6): device 5000800.serial function uart2
```

### 7.2 UART2 引脚对应关系

```text
PI5 = UART2_TX
PI6 = UART2_RX
```

GD32 和香橙派之间：

```text
GD32 PA2 / USART1_TX -> 香橙派 PI6 / UART2_RX
GD32 PA3 / USART1_RX <- 香橙派 PI5 / UART2_TX
GND                  -> GND
```

### 7.3 香橙派自回环测试

短接：

```text
PI5 <-> PI6
```

运行：

```bash
python3 ~/quality_fixture_pi/serial_reader.py --port /dev/ttyS2 --dump-raw
```

脚本启动时会发一次 `PING`。如果 UART2 正常，会收到自己的回环数据：

```text
[BYTES] 50 49 4E 47 0A |PING.|
[RAW] PING
```

这个测试通过后，说明：

```text
香橙派 UART2 正常
PI5/PI6 物理位置正确
serial_reader.py 能正常读取 /dev/ttyS2
```

### 7.4 把 PI5/PI6 当 GPIO 验证位置

如果怀疑接错引脚，可以临时关闭 UART2，只保留 UART5：

```text
overlays=uart5
```

重启后，PI5/PI6 会变成普通 GPIO 输入。对应关系：

```text
gpiochip1 line 261 = PI5
gpiochip1 line 262 = PI6
```

默认读值：

```bash
sudo gpioget --numeric -b pull-up -c gpiochip1 261 262
```

正常不接 GND 时：

```text
1 1
```

把实际接到的 PI5 临时接 GND，应显示：

```text
0 1
```

把实际接到的 PI6 临时接 GND，应显示：

```text
1 0
```

测完必须恢复：

```text
overlays=uart2-pi uart5
```

然后重启。

## 8. 串口数据查看

### 8.1 在香橙派上查看

```bash
python3 ~/quality_fixture_pi/serial_reader.py --port /dev/ttyS2
```

调试原始字节：

```bash
python3 ~/quality_fixture_pi/serial_reader.py --port /dev/ttyS2 --dump-raw
```

`--dump-raw` 模式下，只要收到任何字节都会显示十六进制，例如：

```text
[BYTES] 50 49 4E 47 0A |PING.|
```

### 8.2 在电脑上用 USB-TTL 查看 GD32 输出

只监听 GD32 输出时：

```text
USB-TTL GND -> 板子 GND
USB-TTL RX  -> PI6 / UART2_RX 这一根线
```

不要接 USB-TTL 的 3.3V/5V 供电输出。

Mac 上常用：

```bash
ls /dev/cu.*
screen /dev/cu.usbserial-xxxx 115200
```

串口参数：

```text
115200
8 data bits
1 stop bit
no parity
no flow control
```
