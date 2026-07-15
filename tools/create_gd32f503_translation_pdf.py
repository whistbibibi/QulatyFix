from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


OUT = "/Users/lijing/workspace/GD32F503R/GD32F503xx_Datasheet_中文译本_关键章节.pdf"
FONT = "/Library/Fonts/Arial Unicode.ttf"


def register_fonts():
    pdfmetrics.registerFont(TTFont("CJK", FONT))
    pdfmetrics.registerFont(TTFont("CJK-Bold", FONT))


def p(text, style):
    return Paragraph(text, style)


def make_doc():
    register_fonts()
    doc = SimpleDocTemplate(
        OUT,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="GD32F503xx Datasheet 中文译本（关键章节）",
        author="Codex",
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CnTitle",
            fontName="CJK-Bold",
            fontSize=22,
            leading=28,
            alignment=TA_CENTER,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CnSubtitle",
            fontName="CJK",
            fontSize=11,
            leading=16,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#444444"),
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H1",
            fontName="CJK-Bold",
            fontSize=15,
            leading=20,
            spaceBefore=14,
            spaceAfter=8,
            textColor=colors.HexColor("#1f4e79"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="H2",
            fontName="CJK-Bold",
            fontSize=12,
            leading=16,
            spaceBefore=10,
            spaceAfter=5,
            textColor=colors.HexColor("#333333"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCn",
            fontName="CJK",
            fontSize=9.5,
            leading=15,
            alignment=TA_LEFT,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SmallCn",
            fontName="CJK",
            fontSize=8.2,
            leading=12,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Note",
            fontName="CJK",
            fontSize=9,
            leading=14,
            leftIndent=6,
            rightIndent=6,
            textColor=colors.HexColor("#333333"),
        )
    )

    story = []
    story.append(p("GD32F503xx 数据手册中文译本", styles["CnTitle"]))
    story.append(p("关键章节翻译版 | 基于 GD32F503xx Datasheet Rev0.9RC6", styles["CnSubtitle"]))
    story.append(
        p(
            "说明：原始英文数据手册共 147 页。本文件是在当前环境无法安装完整离线翻译引擎的情况下生成的关键章节中文译本，"
            "重点覆盖本项目调试最需要的芯片概览、ADC、USART、CAN/CAN-FD、引脚复用和开发板使用注意事项。"
            "正式设计仍建议与英文原版交叉核对电气极限、时序、封装尺寸和寄存器细节。",
            styles["Note"],
        )
    )
    story.append(Spacer(1, 10))

    story.append(p("1. 器件概览", styles["H1"]))
    story.append(
        p(
            "GD32F503xx 系列是基于 Arm Cortex-M33 内核的 32 位高性能微控制器系列。"
            "本项目使用的 GD32F503R-START 开发板主控为 GD32F503RGT6，封装为 LQFP64。"
            "该系列集成高速主频、Flash/SRAM、丰富定时器、ADC、USART/UART、I2C、SPI/I2S、USBFS 以及两个 CAN-FD 控制器。",
            styles["BodyCn"],
        )
    )
    story.append(
        p(
            "需要特别区分：数据手册中“集成 CAN-FD 控制器”指 MCU 内部协议控制器，"
            "并不等同于开发板已经集成 CANH/CANL 物理层收发器。GD32F503R-START 原理图中未提供板载 CAN 收发器，"
            "外接真实 CAN 总线时仍需要 CAN/CAN-FD 收发器或外接单片机透传模块。",
            styles["BodyCn"],
        )
    )

    story.append(p("2. 与当前项目相关的主要资源", styles["H1"]))
    data = [
        ["资源", "中文说明", "项目关注点"],
        ["CPU", "Arm Cortex-M33 32 位内核", "主控逻辑、质检流程、通信调度"],
        ["ADC", "逐次逼近型 ADC，支持 12/10/8/6 位分辨率", "3 路模拟量采样"],
        ["USART/UART", "支持异步/同步串行通信，带可编程波特率发生器", "连接外接 CAN 透传单片机"],
        ["CAN/CAN-FD", "支持 CAN 2.0A/B 和 CAN-FD 帧", "整车 CAN 通信，经外接收发器或透传单片机实现"],
        ["GPIO", "多功能复用 I/O，部分引脚 5V tolerant", "连接夹具信号、LED、控制线"],
        ["USBFS", "全速 USB 设备/主机接口", "开发板上 PA11/PA12 已接 USBFS"],
    ]
    story.append(make_table(data, [35 * mm, 70 * mm, 65 * mm], styles))

    story.append(p("3. ADC：模数转换器", styles["H1"]))
    for line in [
        "ADC 支持 12 位、10 位、8 位或 6 位可配置分辨率。",
        "支持可编程采样时间，可根据信号源阻抗和精度要求调整采样窗口。",
        "支持 DMA，适合周期采样或多通道连续采样场景。",
        "最多支持 3 个模拟看门狗，可用于判断输入电压是否超过用户设置的高低阈值。",
        "支持 2x 到 256x 的硬件过采样，有助于降低软件滤波负担。",
        "输入电压范围为 VREFN 到 VREFP。",
        "转换启动可由软件或 TRIGSEL 触发。",
    ]:
        story.append(p("• " + line, styles["BodyCn"]))
    story.append(
        p(
            "英文原文说明 ADC0 有 16 个外部通道和 2 个内部通道，内部通道包括温度传感器和 VREFINT；"
            "ADC1 有 18 个外部通道，ADC2 有 17 个外部通道。转换结果可按 LSB 或 MSB 对齐写入对应数据寄存器。"
            "为获得高精度，建议将独立外部参考电压连接到 VREFP/VREFN；无独立参考引脚的封装中，VREFP 内部连接 VDDA，VREFN 内部连接 VSSA。",
            styles["BodyCn"],
        )
    )
    story.append(
        p(
            "项目建议：3 路 ADC 采样可以采用定时器触发或主循环周期轮询；每路维护滑动平均值，"
            "同时保留原始 ADC 值，方便质检软件判断夹具接触、模拟电压阈值和异常波动。",
            styles["BodyCn"],
        )
    )

    story.append(p("4. USART/UART：串口通信", styles["H1"]))
    for line in [
        "USART0 在 252 MHz 时钟、8 倍过采样条件下最高可达 31.5 Mbit/s。",
        "USART1、USART2、UART3、UART4 在 126 MHz 时钟、8 倍过采样条件下最高可达 15.75 Mbit/s。",
        "支持异步串行通信和带时钟的同步串行通信模式。",
        "支持 IrDA、LIN break 生成/检测和 ISO 7816-3 智能卡接口。",
        "USART/UART 内部包含可编程波特率发生器，可将系统时钟分频为发送器和接收器专用时钟。",
    ]:
        story.append(p("• " + line, styles["BodyCn"]))
    story.append(
        p(
            "项目建议：GD32F503R-START 与外接 CAN 透传单片机之间使用 UART 连接。"
            "若 CAN 报文量较小，可先使用 115200 bps；若需要高频透传或日志上报，建议提升到 921600 bps，"
            "并使用环形缓冲区、帧头、长度和 CRC 校验保证可靠性。",
            styles["BodyCn"],
        )
    )

    story.append(p("5. CAN/CAN-FD 控制器", styles["H1"]))
    for line in [
        "支持 CAN 协议版本 2.0A 和 2.0B。",
        "支持 CAN-FD 帧，数据区最大 64 字节，兼容 ISO11898-1 和 Bosch CAN FD 规范 V1.0。",
        "经典 CAN 帧波特率最高 1 Mbit/s，CAN-FD 帧数据段最高 8 Mbit/s。",
        "支持发送延迟补偿。",
        "支持时间触发通信。",
        "支持中断使能和中断标志清除。",
    ]:
        story.append(p("• " + line, styles["BodyCn"]))
    story.append(
        p(
            "CAN 总线是一种让微控制器和设备无需主机即可相互通信的总线标准。GD32F503xx 的 CAN 接口可自动处理 CAN 帧的发送和接收，"
            "提供 28 个可扩展/可配置的标识符滤波器组，用于按软件需求选择接收报文并丢弃不需要的报文。"
            "发送方向提供 3 个发送邮箱，硬件调度器决定优先发送的邮箱；接收方向使用 FIFO，由硬件管理。",
            styles["BodyCn"],
        )
    )
    story.append(
        p(
            "项目注意：CAN 控制器输出的是 CAN_TX/CAN_RX 逻辑电平，不是 CANH/CANL 差分信号。"
            "外接真实整车 CAN 总线时必须经过 CAN 收发器，或使用外接单片机作为 CAN 透传设备。",
            styles["BodyCn"],
        )
    )

    story.append(p("6. 与 CAN 相关的引脚复用", styles["H1"]))
    pin_data = [
        ["引脚", "可复用功能", "开发板注意事项"],
        ["PA11", "CAN0_RX；同时 Additional: USBFS_DM", "板上接 USBFS_DM，若改作 CAN 需避开 USB 功能或飞线"],
        ["PA12", "CAN0_TX；同时 Additional: USBFS_DP", "板上接 USBFS_DP，若改作 CAN 需避开 USB 功能或飞线"],
        ["PB8", "CAN0_RX、I2C0_SCL、TIMER3_CH2 等", "板上连接 USB Host 供电控制电路，不适合作为普通 CAN_RX 排针使用"],
        ["PB9", "CAN0_TX、I2C0_SDA、TIMER3_CH3 等", "在 P5 小扩展孔附近有引出，但缺少配对 PB8 排针"],
        ["PB5", "CAN1_RX 等", "LQFP64 板上可用性需结合原理图确认"],
        ["PB6", "CAN1_TX、USART0_TX、I2C0_SCL 等", "Arduino 排针 D15-SCL 附近有引出，但会与 I2C 功能复用"],
    ]
    story.append(make_table(pin_data, [26 * mm, 70 * mm, 74 * mm], styles))
    story.append(
        p(
            "从当前开发板照片和原理图看，PB8/PB9 这组 CAN0 引脚不适合直接接外部收发器。"
            "因此整车质检项目采用“外接单片机 CAN 透传 + GD32 串口通信”的方案更稳妥，"
            "可以避开开发板未引出 CANH/CANL 和 PB8 不便接线的问题。",
            styles["BodyCn"],
        )
    )

    story.append(PageBreak())
    story.append(p("7. 推荐项目方案：外接单片机 CAN 透传", styles["H1"]))
    story.append(
        p(
            "当前开发板不直接接入整车 CANH/CANL。外接单片机负责 CAN 控制器和 CAN 收发器侧的工作，"
            "GD32F503R-START 只通过串口发送质检命令、接收 CAN 报文和状态信息。",
            styles["BodyCn"],
        )
    )
    conn = [
        ["连接", "说明"],
        ["GD32 UART_TX -> 透传单片机 UART_RX", "发送 CAN 配置、发送报文命令、查询状态"],
        ["GD32 UART_RX <- 透传单片机 UART_TX", "接收 CAN 报文、应答、错误状态"],
        ["GD32 GND <-> 透传单片机 GND", "必须共地"],
        ["透传单片机 CANH/CANL -> 整车 CAN 总线", "连接 MC、头盔锁等 CAN 设备"],
    ]
    story.append(make_table(conn, [65 * mm, 105 * mm], styles))

    story.append(p("8. 术语对照", styles["H1"]))
    terms = [
        ["英文", "中文"],
        ["Controller Area Network (CAN)", "控制器局域网"],
        ["CAN FD", "灵活数据速率 CAN"],
        ["Transceiver", "收发器/物理层收发器"],
        ["Mailbox", "发送邮箱"],
        ["FIFO", "先进先出队列"],
        ["Identifier filter bank", "标识符滤波器组"],
        ["Analog watchdog", "模拟看门狗"],
        ["Oversampling", "过采样"],
        ["USART/UART", "同步/异步串行接口"],
        ["Alternate function", "复用功能"],
    ]
    story.append(make_table(terms, [65 * mm, 105 * mm], styles))

    story.append(p("9. 版本和使用说明", styles["H1"]))
    story.append(
        p(
            "本译本基于项目中的英文原版：GD32F503xx_Datasheet_Rev0.9RC6.pdf。"
            "本文件用于快速查阅和项目设计讨论，不替代英文原版。涉及绝对最大额定值、电气特性、时序、封装尺寸、"
            "Flash 编程参数和寄存器级配置时，请以英文原版和官方用户手册为准。",
            styles["BodyCn"],
        )
    )

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def make_table(data, widths, styles):
    body = []
    for row in data:
        body.append([p(str(cell), styles["SmallCn"]) for cell in row])
    table = Table(body, colWidths=widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf2f8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
                ("FONTNAME", (0, 0), (-1, -1), "CJK"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b7c9d6")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("CJK", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(18 * mm, 9 * mm, "GD32F503xx Datasheet 中文译本（关键章节）")
    canvas.drawRightString(192 * mm, 9 * mm, f"第 {doc.page} 页")
    canvas.restoreState()


if __name__ == "__main__":
    make_doc()
