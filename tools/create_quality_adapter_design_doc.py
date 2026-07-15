from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "整车质检设备转接板方案设计文档.docx"

BLUE = "1F4E78"
DARK = "17324D"
MID = "5B6573"
LIGHT = "E8EEF5"
PALE = "F4F6F9"
GOLD = "FFF2CC"
RED = "FCE4D6"
GREEN = "E2F0D9"
WHITE = "FFFFFF"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = tr_pr.find(qn("w:cantSplit"))
    if cant_split is None:
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)


def set_cell_width(cell, dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        set_row_cant_split(row)
        for idx, cell in enumerate(row.cells):
            set_cell_width(cell, widths[idx])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def set_run_font(run, name="Microsoft YaHei", size=10.5, bold=None, color=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Arial")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Arial")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def set_para_font(paragraph, size=10.5, bold=None, color=None, name="Microsoft YaHei"):
    for run in paragraph.runs:
        set_run_font(run, name=name, size=size, bold=bold, color=color)


def add_text(doc, text, bold=False, color=None, size=10.5, after=6, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.15
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold, color=color)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    return p


def add_number(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size={1: 16, 2: 13, 3: 11.5}[level], bold=True,
                 color=BLUE if level < 3 else DARK)
    return p


def add_callout(doc, title, text, fill=PALE):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9120])
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    set_run_font(r, size=10.5, bold=True, color=DARK)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.15
    r2 = p2.add_run(text)
    set_run_font(r2, size=10)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_table(doc, headers, rows, widths, header_fill=LIGHT, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_table_geometry(table, widths)
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for i, value in enumerate(headers):
        set_cell_shading(hdr.cells[i], header_fill)
        p = hdr.cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(value)
        set_run_font(r, size=font_size, bold=True, color=DARK)
    for row_values in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_values):
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            if len(str(value)) < 12 and i != len(row_values) - 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(value))
            set_run_font(r, size=font_size)
    set_table_geometry(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_code_block(doc, text):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9120])
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F7F8FA")
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    set_run_font(r, name="Courier New", size=8.5, color=DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def configure_document(doc):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11)
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.9)
    sec.right_margin = Inches(0.9)
    sec.header_distance = Inches(0.35)
    sec.footer_distance = Inches(0.35)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for level, size, before, after in ((1, 16, 16, 8), (2, 13, 12, 6), (3, 11.5, 8, 4)):
        style = styles[f"Heading {level}"]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(BLUE if level < 3 else DARK)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    header = sec.header
    hp = header.paragraphs[0]
    hp.text = "整车质检诊断系统方案设计"
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_para_font(hp, size=8.5, color=MID)
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.text = "云端 + 香橙派 + 转接板 + 电单车 | 内部设计评审稿"
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_font(fp, size=8, color=MID)


def build():
    doc = Document()
    configure_document(doc)

    # Cover
    add_text(doc, "方案设计文档", bold=True, color=BLUE, size=12, after=24,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(doc, "整车质检诊断系统", bold=True, color=DARK, size=26, after=8,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(doc, "云端历史日志 + 香橙派 DIAGNOSIS + GD32F503 转接板", color=MID, size=14, after=28,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    add_callout(
        doc,
        "方案定位",
        "系统由云端、香橙派、GD32F503 转接板和电单车四部分组成。云端保存车辆历史上报日志，"
        "香橙派运行 DIAGNOSIS 诊断算法，转接板把电单车 CAN、ADC 等外设数据转换为串口信息回传，"
        "共同判断车辆是否存在导致无法开锁或影响质检通过的故障。",
        fill=LIGHT,
    )
    add_text(doc, "", after=55)
    add_table(doc, ["文档属性", "内容"], [
        ("文档版本", "V1.0"),
        ("编制日期", "2026-06-09"),
        ("设计依据", "项目 dataset 设计资料、can_rx 固件、GD32F503R 平台代码、DIAGNOSIS_SYSTEM_SPEC.md"),
        ("适用阶段", "系统方案评审、诊断算法集成、转接板固件开发、整车质检工装集成"),
        ("当前状态", "方案设计稿；云端接口、串口协议、车辆协议与算法规则需在详细设计阶段冻结"),
    ], [1900, 7220], font_size=9.5)
    page_break(doc)

    add_heading(doc, "1. 项目概述", 1)
    add_heading(doc, "1.1 建设背景", 2)
    add_text(doc, "传统整车质检依赖车辆原中控参与上电、通信和外设控制，且对无法开锁等故障的定位往往需要结合"
                  "车辆历史上报日志、当前 CAN 状态、模拟量输入和外设动作结果。"
                  "本方案以香橙派作为质检主控，运行 DIAGNOSIS 诊断算法系统；云端提供车辆历史日志；"
                  "GD32F503 转接板连接电单车外设接口并将 CAN、ADC 等香橙派无法直接获取的数据转换为串口信息。"
                  "四部分协同后，可在不依赖原车辆中控的情况下完成整车质检和无法开锁风险分析。")
    add_heading(doc, "1.2 设计目标", 2)
    for item in [
        "形成云端、香橙派、转接板、电单车四部件协同架构，支持历史日志分析与现场实时采集融合诊断。",
        "兼容车辆侧除 IMU 之外的主要接口，包括 CAN、转把/刹把模拟量、前灯、喇叭、电量灯及预留外设接口。",
        "由 GD32F503 承担实时、确定性的 CAN 通信、ADC 采样、GPIO 控制和串口数据转换。",
        "由香橙派 DIAGNOSIS 承担云端数据获取、无法开锁故障分析、质检流程编排、协议解析和结果判定。",
        "通过模块化接口适配不同车辆项目和不同主控平台，降低质检设备重复开发成本。",
        "形成可调试、可升级、可量产维护的硬件与软件分层架构。",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "1.3 设计范围与边界", 2)
    add_table(doc, ["类别", "纳入本方案", "不纳入/需外部提供"], [
        ("云端", "车辆历史上报日志、车辆身份信息、诊断结果回传接口", "云端日志平台内部实现"),
        ("香橙派", "DIAGNOSIS 质检算法、CLI/诊断策略、日志拉取、串口数据解析、报告生成", "具体 UI 形态与云端鉴权策略"),
        ("转接板", "CAN、ADC、GPIO、供电、2×20 连接、串口上报协议", "IMU 模块"),
        ("电单车", "整车线束、MC/头盔锁/仪表等 CAN 设备、转把/刹把/灯光/喇叭/电量灯", "车型完整私有协议与机械夹具"),
    ], [1600, 3800, 3720])

    add_heading(doc, "2. 需求分析", 1)
    add_heading(doc, "2.1 核心功能需求", 2)
    add_table(doc, ["模块", "需求说明", "方案响应"], [
        ("电源树", "车辆侧约 48V 输入，为转接板、主控和外设提供多路电源", "规划 48V→12V/9V/5V/3.3V，多级保护与电源监测"),
        ("云端日志", "保存车辆历史上报日志，用于无法开锁故障预判", "香橙派按车辆身份拉取并形成历史故障画像"),
        ("CAN 通信", "与 MC、头盔锁、仪表等 CAN 设备交互", "GD32F503 CAN1 + 外部 CAN 收发器，采集后封装为串口信息"),
        ("ADC 采样", "采集转把、左刹、右刹等模拟信号", "硬件建议预留 4 路，首期实现 3 路采样与阈值判定"),
        ("控制输出", "控制前灯、喇叭、电量灯等车辆外设", "GPIO 经驱动/保护电路连接车辆线束"),
        ("主控诊断", "香橙派运行 DIAGNOSIS 算法系统", "CLI 应用、诊断策略、中控 UART+AT、控制器 CAN+Modbus、报告输出"),
        ("主控连接", "香橙派通过 2×20 与转接板组装", "提供供电、串口通信、GPIO 与状态信号"),
        ("调试升级", "支持开发调试、日志输出、固件更新", "保留 SWD、USB CDC，并规划主控侧升级通道"),
    ], [1450, 3650, 4020], font_size=9.2)
    add_heading(doc, "2.2 关键非功能需求", 2)
    for item in [
        "安全性：车辆 48V 输入需具备反接、过流、浪涌、ESD 和欠压保护；外接主控不得直接承受车辆侧干扰。",
        "可靠性：CAN 总线异常、主控掉线或应用崩溃时，GD32 应进入输出关闭或预定义安全状态。",
        "可维护性：云端日志接口、车辆协议、ADC 阈值、测试项目和算法规则应配置化；测试结果应带车辆、设备、车型和版本信息。",
        "兼容性：2×20 接口机械形式可兼容常见 SBC，但电气定义必须采用本项目自定义并防止误插。",
        "可测试性：具备电源、CAN、ADC、GPIO、通信链路的自检能力和明确的状态指示。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "3. 总体方案", 1)
    add_heading(doc, "3.1 系统架构", 2)
    add_code_block(doc, """云端
  └─ 车辆历史上报日志 / 车辆身份 / 历史故障与开锁失败线索
        │ HTTPS/API
        ▼
香橙派 DIAGNOSIS 主控
  ├─ 拉取云端日志，分析是否存在导致无法开锁的历史故障
  ├─ 接收转接板串口数据，融合 CAN、ADC、外设状态
  ├─ 执行中控 UART+AT、控制器 CAN+Modbus 等诊断策略
  └─ 输出 HTML/JSON 质检报告并回传云端
        │ 2×20 / UART 串口
        ▼
GD32F503 转接板
  ├─ CAN：MC、头盔锁、仪表等总线设备
  ├─ ADC：转把、左刹、右刹等模拟量
  ├─ GPIO：前灯、喇叭、电量灯及预留外设
  └─ 将香橙派无法直接获取的车辆侧数据转换为串口帧
        │ 整车线束
        ▼
电单车外设系统""")
    add_heading(doc, "3.2 分层职责", 2)
    add_table(doc, ["层级", "主要职责", "设计原则"], [
        ("云端", "保存车辆历史日志、提供车辆身份和历史故障数据、接收诊断结果", "数据完整、可追溯、接口稳定"),
        ("香橙派", "运行 DIAGNOSIS、拉取云端日志、解析串口数据、执行算法分析、生成报告", "算法可配置、流程可扩展、结果可解释"),
        ("转接板", "采集 CAN/ADC/GPIO、电源与外设状态，转换为串口信息发送给香橙派", "实时可靠、协议简单、失联安全"),
        ("电单车", "提供被测对象，包括 MC、头盔锁、仪表、转把、刹把、灯光等", "按车型定义接口、线束和判定阈值"),
    ], [1700, 4050, 3370])
    add_callout(doc, "转接板到香橙派的数据链路",
                "业务链路按串口协议设计：转接板把 CAN 帧、ADC 采样值、GPIO 状态、电源/故障事件封装成串口帧发送给香橙派。"
                "USB CDC 可继续作为开发调试和日志链路保留。", fill=GREEN)

    add_heading(doc, "4. 硬件方案设计", 1)
    add_heading(doc, "4.1 GD32F503 实时控制核心", 2)
    add_text(doc, "GD32F503 负责车辆侧实时接口。项目现有固件已验证 CAN1 接收与 USB CDC 日志链路："
                  "CAN1 使用 PB12/PB13，经典 CAN 当前配置为 500 kbps；USBFS 使用 PA11/PA12；"
                  "LED 用于运行、收包和帧类型指示。")
    add_table(doc, ["资源", "当前项目实现", "量产方案要求"], [
        ("CAN1", "PB12=RX、PB13=TX；500 kbps；标准/扩展帧全接收", "增加发送、ID 过滤、总线错误统计、波特率配置"),
        ("USBFS", "PA11/PA12；CDC ACM 日志与心跳", "定义主控通信帧、命令应答、升级与诊断机制"),
        ("ADC", "代码未实现，资料预留 3 路", "实现 3 路业务采样，硬件建议预留第 4 路"),
        ("GPIO", "PC7/PC8/PC9 用作状态 LED", "增加外设控制、输入反馈和默认安全电平"),
        ("看门狗/定时器", "未形成完整业务机制", "实现任务节拍、通信超时、故障降级和复位记录"),
    ], [1450, 3680, 3990], font_size=9.2)
    add_heading(doc, "4.2 电源树与保护", 2)
    add_table(doc, ["电源轨", "建议用途", "设计关注点"], [
        ("48V 输入", "来自 MC/车辆供电", "宽压输入、反接、保险/电子熔丝、TVS、浪涌与 EMI"),
        ("12V", "Linux 主控或外接模块供电", "按主控峰值功耗留裕量，建议独立限流与开关控制"),
        ("9V", "前灯等车型相关负载", "确认车辆灯具额定电压，采用受控输出"),
        ("5V", "CAN 收发器、喇叭或接口模块", "区分逻辑 5V 与功率 5V，避免噪声回灌"),
        ("3.3V", "GD32、ADC 调理与逻辑", "低纹波、就近去耦、模拟/数字布线隔离"),
    ], [1300, 3300, 4520])
    add_callout(doc, "电源安全状态",
                "建议 Linux 主控供电可由 GD32 或电源管理电路控制；上电默认关闭车辆功率输出，"
                "完成自检并收到主控授权后再逐项使能。", fill=GOLD)
    add_heading(doc, "4.3 CAN 通信模块", 2)
    for item in [
        "采用 GD32F503 CAN1 控制器与外部 CAN 收发器，车辆侧引出 CANH、CANL 与参考地。",
        "CAN 收发器应具备 3.3V 逻辑兼容、总线故障保护和待机/使能控制；STB/EN/RS 引脚应由 GD32 管理。",
        "终端电阻建议通过跳帽、拨码或可控开关配置，避免工装接入后改变车辆总线终端关系。",
        "首期按经典 CAN 2.0B 设计；当前固件支持标准帧和扩展帧接收，量产固件需增加主动发送和错误处理。",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "4.4 ADC 采样模块", 2)
    add_table(doc, ["通道", "首期信号", "建议前端", "质检用途"], [
        ("ADC0", "转把", "分压、限流、RC 滤波、钳位保护", "静态电压、行程范围、线性与回零"),
        ("ADC1", "左刹把", "分压、限流、RC 滤波、钳位保护", "松开/制动阈值与抖动"),
        ("ADC2", "右刹把", "分压、限流、RC 滤波、钳位保护", "松开/制动阈值与抖动"),
        ("ADC3", "预留/车型扩展", "同上或按传感器定制", "兼容后续模拟量测试"),
    ], [1150, 1800, 3300, 2870], font_size=9.2)
    add_text(doc, "输入资料中同时存在“0–5V/3.3V”和“3 路/4 路 ADC”描述。详细设计阶段必须依据真实车辆信号"
                  "确认最大输入电压、源阻抗、正常阈值和故障阈值；严禁将 5V 信号直接接入 3.3V ADC。")
    add_heading(doc, "4.5 控制输出模块", 2)
    add_table(doc, ["对象", "控制方式", "反馈/判定建议", "失效安全状态"], [
        ("前灯", "GPIO→MOSFET/高边开关", "电流检测或车辆反馈", "关闭"),
        ("喇叭", "GPIO→功率驱动", "电流检测/声学工装可选", "关闭"),
        ("电量灯", "GPIO/PWM/车型接口", "状态反馈或视觉工装", "关闭"),
        ("其他预留", "GPIO、PWM、UART、I²C 等", "按车型扩展", "高阻或关闭"),
    ], [1300, 2600, 3020, 2200], font_size=9.2)
    add_heading(doc, "4.6 2×20 主控连接接口", 2)
    add_text(doc, "2×20 排针用于转接板与外接 Linux 主控的机械组装和电气连接。虽然外形可参考常见 SBC 40Pin，"
                  "但不同主控的引脚定义并不完全一致，因此建议将其定义为本项目专用接口，并使用转接小板适配具体主控。")
    add_table(doc, ["信号组", "建议包含", "说明"], [
        ("供电", "12V/5V、3.3V 参考、多个 GND", "主控供电方式需按具体型号确认；避免反向灌电"),
        ("主通信", "UART TX/RX", "转接板业务数据以串口帧发送给香橙派"),
        ("备用通信", "USB CDC、可选 SPI/I²C", "调试、日志、救援和扩展用途"),
        ("控制状态", "RESET、BOOT、READY、FAULT、WAKE", "实现上电握手、故障通知与升级控制"),
        ("扩展 GPIO", "输入/输出/PWM", "供后续车型或工装扩展"),
        ("保留", "NC/未来功能", "不得随意连接，需在接口表中冻结"),
    ], [1500, 3600, 4020])

    add_heading(doc, "5. 软件与通信方案", 1)
    add_heading(doc, "5.1 四部件数据闭环", 2)
    add_table(doc, ["数据来源", "进入香橙派的方式", "诊断用途"], [
        ("云端历史日志", "香橙派按车辆 SN/VIN/设备 ID 通过 API 拉取", "分析历史故障、异常上报、开锁失败线索和重复性问题"),
        ("转接板 CAN 数据", "GD32 采集 CAN 帧后封装为 UART 串口帧", "判断 MC、头盔锁、仪表等节点在线、应答、故障码和控制结果"),
        ("转接板 ADC 数据", "GD32 周期采样并上报原始值/滤波值/阈值状态", "判断转把、左右刹把等模拟量是否异常"),
        ("转接板 GPIO/电源事件", "GD32 上报输出状态、故障脚、电源状态和心跳", "判断前灯、喇叭、电量灯、供电和工装链路是否正常"),
        ("香橙派诊断命令", "DIAGNOSIS CLI/策略层触发", "执行中控诊断、控制器诊断、整车质检和报告生成"),
    ], [2000, 3900, 3220], font_size=9.0)
    add_heading(doc, "5.2 香橙派 DIAGNOSIS 系统架构", 2)
    add_code_block(doc, """CLI 应用层
  └─ clApp.py + CmdLineExecutors：diag_ecu / diag_ctrl / diag_all / list_ports / list_can
诊断策略层
  └─ DiagnosisManager + DigStrategy：加载诊断方案、编排流程、汇总结果
诊断模块层
  ├─ 中控诊断：UART 通信 + AT 指令，atEBikeModel.py / diagnosisProcess.py
  └─ 控制器诊断：CAN 通信 + Modbus，mcDiagnosis.py / diagnosisProcessCan.py
通信抽象层
  ├─ UartMaster：串口设备、转接板串口帧、中控 AT 通信
  └─ CanMaster：控制器 CAN 通道或由转接板代理的 CAN 数据
报告输出层
  └─ DiagnosisReport：HTML / JSON 报告，支持云端回传与本地留存""")
    add_heading(doc, "5.3 DIAGNOSIS 目录与模块映射", 2)
    add_table(doc, ["目录/文件", "职责", "在本系统中的位置"], [
        ("clApp.py", "CLI 应用入口，注册诊断命令", "香橙派人机/调试入口"),
        ("clLib/cmdLineExecutors.py", "命令行执行器", "产线调试、手动诊断和自动化脚本入口"),
        ("src/diagnosis/diagnosisManager.py", "诊断管理器", "统一启动中控、控制器、整车诊断"),
        ("src/diagnosis/diagnosisProcess.py", "中控诊断流程", "执行 UART + AT 指令序列"),
        ("src/diagnosis/diagnosisProcessCan.py", "控制器诊断流程", "执行 CAN + Modbus 诊断流程"),
        ("src/diagnosis/atModel/atEBikeModel.py", "电单中控 AT 指令模型", "定义电压、刹把、转把、CAN、ACC、GPS、BLE 等检测项"),
        ("src/canModel/mcDiagnosis.py", "控制器诊断实现", "读取基础信息、静态信息和故障寄存器"),
        ("src/master/uartMaster.py", "UART 主控", "连接转接板串口和中控串口类设备"),
        ("src/master/canMaster.py", "CAN 主控", "连接 CAN 通道或适配转接板回传 CAN 帧"),
        ("src/diagnosis/diagnosisReport.py", "诊断报告", "输出 HTML/JSON 并支持上传云端"),
    ], [2700, 3300, 3120], font_size=8.5)
    add_heading(doc, "5.4 诊断对象与协议", 2)
    add_table(doc, ["对象", "原始工程定义", "通信/协议", "本方案适配方式"], [
        ("电单中控", "uartdiagnosisweb", "UART + AT 指令", "香橙派通过串口执行 AT 指令或由转接板转发必要信号"),
        ("电单控制器/MC", "busdiagnosisweb", "CAN + Modbus", "转接板采集 CAN 帧并串口上报，香橙派按 Modbus/寄存器模型解析"),
        ("头盔锁/仪表等 CAN 外设", "车型协议", "CAN 2.0B", "转接板监听/发送 CAN，香橙派基于 ID 和信号规则判定"),
        ("转把/刹把", "本项目扩展", "ADC 采样", "转接板上报原始值、滤波值和阈值状态，香橙派算法判定"),
        ("云端历史日志", "云端车辆日志平台", "HTTP/API + JSON", "香橙派拉取历史上报数据，形成无法开锁风险输入"),
    ], [1700, 1900, 2100, 3420], font_size=8.8)
    add_heading(doc, "5.5 GD32 固件架构", 2)
    add_code_block(doc, """Boot / 自检
  ├─ 时钟、电源状态、看门狗、故障记录
  ├─ CAN 驱动：收发、过滤、错误计数、超时
  ├─ ADC 驱动：周期采样、滤波、标定、阈值
  ├─ GPIO/输出：安全默认值、控制、反馈
  ├─ 主控协议：命令、应答、事件、心跳
  └─ 升级与诊断：版本、日志、Bootloader（规划）""")
    add_heading(doc, "5.6 香橙派主控软件职责", 2)
    for item in [
        "云端日志服务：按车辆身份拉取历史上报日志，抽取开锁失败、通信异常、锁控异常、电源异常等特征。",
        "转接板串口服务：管理 GD32 串口通信、重连、心跳、版本、CAN/ADC/GPIO 数据解析和缓存。",
        "诊断策略服务：复用 DIAGNOSIS 的 DiagnosisManager、DiagnosisProcess 和 McSingleDiagnosis 组织诊断流程。",
        "算法判定服务：融合历史日志与现场实时数据，分析车辆是否存在导致无法开锁的故障。",
        "报告服务：保存 SN、车型、时间、软件版本、历史证据、现场证据和最终结果，并回传云端。",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "5.7 香橙派-转接板串口协议建议", 2)
    add_table(doc, ["字段", "建议定义", "说明"], [
        ("帧头", "固定字节 + 协议版本", "用于同步和版本兼容"),
        ("长度/序号", "Payload 长度、请求序号", "支持应答匹配与丢包检测"),
        ("消息类型", "命令/应答/事件/心跳", "区分主动上报与请求响应"),
        ("Payload", "TLV 或固定结构", "承载 CAN、ADC、GPIO、电源、诊断和配置数据"),
        ("校验", "CRC16/CRC32", "检测传输错误"),
        ("超时机制", "心跳与命令超时", "失联后 GD32 自动关闭输出"),
    ], [1450, 3550, 4120])
    add_heading(doc, "5.8 建议串口命令集", 2)
    add_table(doc, ["命令类别", "示例命令", "用途"], [
        ("系统", "GET_INFO、SELF_TEST、HEARTBEAT、RESET", "版本、能力、自检、在线状态"),
        ("CAN", "CAN_CONFIG、CAN_SEND、CAN_SUBSCRIBE、CAN_STATS", "配置、发送、订阅、错误统计"),
        ("ADC", "ADC_READ、ADC_STREAM、ADC_SET_CAL", "单次/连续采样与标定"),
        ("输出", "OUTPUT_SET、OUTPUT_GET、OUTPUT_ALL_OFF", "车辆外设控制与紧急关闭"),
        ("升级诊断", "LOG_READ、FAULT_READ、FW_UPDATE", "问题追踪与固件维护"),
    ], [1450, 3650, 4020], font_size=9.2)
    add_heading(doc, "5.9 DIAGNOSIS 命令与报告输出", 2)
    add_table(doc, ["命令", "参数", "用途"], [
        ("diag_ecu", "<port> <baudrate>", "诊断电单中控，执行 UART + AT 指令流程"),
        ("diag_ctrl", "<can_channel>", "诊断电单控制器，执行 CAN + Modbus 流程"),
        ("diag_all", "-", "执行全部部件与整车综合质检"),
        ("list_ports", "-", "列出可用串口，包含转接板业务串口"),
        ("list_can", "-", "列出 CAN 通道或转接板代理 CAN 能力"),
        ("set_report_path", "<path>", "设置 HTML/JSON 报告输出路径"),
    ], [1800, 2600, 4720], font_size=9.0)
    add_code_block(doc, """报告 JSON 关键字段
{
  "vehicle_id": "车辆 SN/VIN/设备 ID",
  "device_type": "EBIKE_SYSTEM / EBIKE_ECU / CONTROLLER",
  "result": "PASS / FAIL",
  "cloud_history_summary": {"unlock_fail_risk": true, "evidence": [...]},
  "adapter_realtime_data": {"can": [...], "adc": {...}, "gpio": {...}},
  "diagnosis_items": [{"name": "readBrakeTestReq", "value": "PASS", "details": {...}}],
  "fault_list": []
}""")

    add_heading(doc, "6. 整车质检流程设计", 1)
    add_heading(doc, "6.1 标准测试流程", 2)
    for step in [
        "连接工装与整车线束，检查极性、接地、急停状态和车辆身份信息。",
        "香橙派启动 DIAGNOSIS，按车辆 SN/VIN/设备 ID 从云端拉取历史上报日志。",
        "算法预分析历史日志，识别是否存在开锁失败、锁控异常、CAN 异常、低压或重复故障线索。",
        "转接板上电，完成电源轨、GD32、香橙派串口通信和接口自检。",
        "识别车型/任务，加载对应 CAN 协议、ADC 阈值、AT 指令、Modbus 寄存器和测试步骤。",
        "转接板建立车辆 CAN 监听/发送链路，检查 MC、头盔锁、仪表等目标节点在线状态。",
        "转接板执行转把与左右刹把 ADC 采样，并通过串口上报原始值、滤波值和阈值状态。",
        "依次控制前灯、喇叭、电量灯等输出，并采集反馈或要求人工确认。",
        "DIAGNOSIS 执行中控 UART+AT、控制器 CAN+Modbus 及整车扩展诊断流程。",
        "融合云端历史证据与现场实时证据，生成整车 Pass/Fail、无法开锁风险和故障定位结论。",
        "关闭全部输出，断开车辆供电，保存完整追溯记录。",
    ]:
        add_number(doc, step)
    add_heading(doc, "6.2 典型质检项目", 2)
    add_table(doc, ["测试项", "激励/操作", "采集证据", "判定示例"], [
        ("CAN 在线", "监听并发送诊断/控制帧", "目标 ID、周期、错误计数、应答", "规定时间内应答且无持续总线错误"),
        ("无法开锁风险", "拉取云端历史日志并匹配现场状态", "历史开锁失败、锁控异常、低压、CAN 异常、当前头盔锁/MC 状态", "历史与现场证据均无风险，或给出明确故障定位"),
        ("中控诊断", "执行 UART + AT 指令流程", "基础信息、电压、刹把、转把、CAN、ACC、GPS、BLE 等结果", "关键项 PASS，故障项可定位"),
        ("控制器诊断", "执行 CAN + Modbus 读寄存器", "基础信息、极对数、故障码版本、故障详情", "寄存器读取正常且无阻断性故障"),
        ("转把", "人工从零位转至最大再回零", "ADC 原始值、滤波值、最大/最小/曲线", "范围、单调性、回零均满足阈值"),
        ("左右刹把", "分别动作与释放", "ADC 电压、动作时间、抖动", "动作/释放阈值和稳定时间合格"),
        ("头盔锁", "发送开/关锁指令", "CAN 应答和锁状态", "状态与指令一致且无超时"),
        ("前灯/喇叭/电量灯", "逐项开启/关闭", "电流/反馈/人工确认", "功能正常，无短路或过流"),
    ], [1500, 2600, 2940, 2080], font_size=8.8)

    add_heading(doc, "7. 安全性、可靠性与可维护性", 1)
    add_heading(doc, "7.1 故障处理策略", 2)
    add_table(doc, ["故障场景", "检测方式", "处理策略"], [
        ("Linux 主控失联", "GD32 心跳超时", "立即关闭全部车辆输出，记录故障，等待重新授权"),
        ("CAN Bus-Off/错误过高", "CAN 错误状态与计数", "停止相关测试、尝试受控恢复、上报故障"),
        ("ADC 越界/断线", "原始值与合理范围判断", "标记通道故障，禁止给出正常结论"),
        ("输出过流/短路", "驱动芯片故障脚或电流检测", "硬件关断并锁存，需人工确认后复位"),
        ("电源欠压/过压", "电源监测/PG 信号", "关闭输出、停止测试、记录电压异常"),
        ("云端日志不可用", "API 超时/鉴权失败/无历史数据", "允许执行现场质检，但报告标记历史诊断缺失，不给出完整无法开锁风险结论"),
        ("串口帧异常", "CRC、序号、超时或字段错误", "丢弃异常帧、触发重连/重试，连续失败则停止现场采集"),
        ("固件异常", "独立看门狗", "复位后保持输出关闭，并上报复位原因"),
    ], [1900, 3000, 4220], font_size=9.2)
    add_heading(doc, "7.2 设计审查重点", 2)
    for item in [
        "车辆 48V 与低压逻辑区域的爬电、浪涌和地回路设计。",
        "所有车辆侧输入输出的容错电压、ESD、反接和短路保护。",
        "2×20 接口防误插、防反插和与不同 SBC 电源引脚冲突问题。",
        "云端历史日志字段、时间窗口、车辆身份绑定和隐私权限边界。",
        "香橙派 DIAGNOSIS 对转接板串口帧的解析、缓存、超时和异常恢复。",
        "上电、掉电、复位、升级和主控失联期间的输出安全状态。",
        "质检判定使用的协议、阈值和人工确认项是否可追溯。",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "8. 当前基础、差距与实施计划", 1)
    add_heading(doc, "8.1 项目当前基础", 2)
    add_table(doc, ["能力", "当前状态", "证据"], [
        ("GD32F503 工程环境", "已具备", "can_rx Makefile、启动文件、标准外设库、OpenOCD 配置"),
        ("CAN 接收", "已验证基础功能", "CAN1 PB12/PB13、500 kbps、标准/扩展帧、FIFO0 轮询"),
        ("USB CDC", "已验证基础功能", "CAN 日志与约 10 秒心跳输出"),
        ("状态指示", "已具备开发板验证逻辑", "PC7/PC8/PC9 LED"),
        ("CAN 发送/ADC/业务协议", "尚未实现", "现有设计文档明确列为后续开发项"),
        ("DIAGNOSIS 算法系统", "已有软件工程设计文档", "CLI、诊断管理器、中控 UART+AT、控制器 CAN+Modbus、报告输出"),
        ("云端历史日志融合", "方案新增需求", "需定义车辆身份、日志 API、历史故障特征和无法开锁风险规则"),
        ("转接板接口与电源", "已有概念方案", "48V→12V/9V/5V/3.3V、车辆接口和主控连接关系"),
    ], [1750, 3000, 4370], font_size=9.0)
    add_heading(doc, "8.2 需冻结的关键事项", 2)
    add_callout(doc, "接口参数冲突",
                "现有资料中 CAN 速率分别出现 250 kbps 与 500 kbps；ADC 数量分别出现 3 路与 4 路。"
                "本方案建议 CAN 波特率配置化，默认值由目标车型协议冻结；硬件预留 4 路 ADC，首期软件实现 3 路业务通道。",
                fill=RED)
    add_table(doc, ["待确认项", "建议决策", "输出物"], [
        ("目标车辆 CAN 参数", "按车型建立配置，明确速率、ID、周期、信号和指令", "车型 CAN 配置表/DBC"),
        ("云端日志接口", "明确车辆身份字段、时间窗口、日志字段和鉴权方式", "云端 API/数据字典"),
        ("无法开锁诊断规则", "定义历史日志特征与现场证据的融合判定逻辑", "算法规则表/测试样本"),
        ("转接板串口协议", "定义 CAN/ADC/GPIO/电源/故障事件帧格式", "串口协议 ICD"),
        ("2×20 引脚定义", "定义项目专用 Pinout，再适配具体 SBC", "接口控制文件 ICD"),
        ("ADC 电气参数", "实测转把/刹把最大最小电压与源阻抗", "ADC 阈值与前端设计表"),
        ("负载功耗", "测量主控、前灯、喇叭等峰值电流", "电源预算与热设计"),
        ("质检判定规则", "明确自动/人工项目、阈值、超时、重试", "测试规格书与验收用例"),
    ], [2000, 4200, 2920], font_size=9.0)
    add_heading(doc, "8.3 分阶段实施建议", 2)
    add_table(doc, ["阶段", "主要工作", "完成标志"], [
        ("P0 原型验证", "完成转接板串口帧、CAN 发送、3 路 ADC、DIAGNOSIS 串口接入、基本输出控制", "台架可执行单项测试"),
        ("P1 工程样机", "完成云端日志拉取、无法开锁风险规则、转接板原理图/PCB、2×20 接口、整车质检流程", "可替代中控完成目标车型整车质检"),
        ("P2 产线试用", "增加 UI、数据追溯、云端回传、MES 接口、异常恢复和权限", "小批产线稳定运行并闭环问题"),
        ("P3 定型量产", "完成 EMC/可靠性验证、工装定型、版本管理与维护流程", "通过验收并形成量产资料包"),
    ], [1450, 4800, 2870], font_size=9.0)

    add_heading(doc, "9. 验证与验收建议", 1)
    add_heading(doc, "9.1 板级验证", 2)
    for item in [
        "验证 48V 输入范围、各电源轨稳态/瞬态、纹波、温升、过流与反接保护。",
        "验证 CAN 收发、不同负载和终端条件、错误注入、Bus-Off 恢复与总线保护。",
        "验证 ADC 精度、噪声、滤波、标定、过压保护、断线和短路识别。",
        "验证所有控制输出的负载能力、短路保护、反馈检测和默认安全状态。",
        "验证 2×20 接口供电、串口通信、热插拔边界、复位和误插风险。",
        "验证香橙派 DIAGNOSIS 对转接板串口帧的解析、缓存、超时和重连。",
        "验证云端历史日志拉取、字段解析、无法开锁风险规则和报告回传。",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "9.2 系统验收指标（建议）", 2)
    add_table(doc, ["类别", "建议验收指标"], [
        ("功能覆盖", "目标车型规定的云端日志、CAN 节点、3 路模拟量、中控/控制器诊断及外设控制项目全部可执行"),
        ("安全状态", "任何复位、掉线、异常或急停情况下，车辆功率输出均可受控关闭"),
        ("判定一致性", "重复测试结果一致；历史日志、现场原始数据、阈值和判定过程可追溯"),
        ("稳定性", "连续运行与批量测试期间无不可恢复通信故障、死机或错误输出"),
        ("可维护性", "支持版本查询、日志导出、车型配置、算法规则、云端接口配置和固件升级"),
    ], [2000, 7120])

    add_heading(doc, "10. 结论", 1)
    add_text(doc, "本方案将云端历史日志、香橙派 DIAGNOSIS 算法、GD32F503 转接板和电单车外设系统组成闭环。"
                  "云端提供历史上报证据，香橙派分析无法开锁风险并编排质检流程，转接板把 CAN、ADC、GPIO 等车辆侧数据转换为串口信息，"
                  "最终融合历史证据与现场证据形成质检结论。下一步应冻结云端接口、车辆协议、2×20 Pinout、转接板串口协议、"
                  "ADC 参数和无法开锁诊断规则，并完成 CAN 发送、ADC、输出安全控制及 DIAGNOSIS 集成后进入工程样机验证。")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
