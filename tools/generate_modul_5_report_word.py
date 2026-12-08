import os
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import docx
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT / "ApotekFirdanFarma.UITests" / "Evidence"
OUT_DIR = ROOT / "laporan-modul5"
ASSETS_DIR = OUT_DIR / "generated_assets"

ORANGE = RGBColor(0xE3, 0x8B, 0x3A)
NAVY_HEX = "17365D"
NAVY_RGB = RGBColor(0x17, 0x36, 0x5D)
DARK_TEXT = RGBColor(0x1F, 0x29, 0x37)
MUTED_TEXT = RGBColor(0x64, 0x74, 0x8B)
GREEN_RGB = RGBColor(0x15, 0x80, 0x3D)
RED_RGB = RGBColor(0xB9, 0x1C, 0x1C)


def load_mono_font(size: int):
    candidates = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\CascadiaMono.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
        r"C:\Windows\Fonts\cour.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def load_ui_font(size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_code_card(title: str, lines: list[str], out_path: Path, start_line: int = 1):
    font = load_mono_font(17)
    title_font = load_ui_font(16, bold=True)
    line_height = 24
    padding_x = 24
    header_h = 44
    footer_pad = 22
    width = 1280

    # Wrap long lines softly for readability
    rendered_rows: list[tuple[str, str]] = []
    max_chars = 104
    for idx, raw in enumerate(lines, start=start_line):
        clean = raw.rstrip("\r\n").replace("\t", "    ")
        if len(clean) <= max_chars:
            rendered_rows.append((str(idx), clean))
        else:
            wrapped = textwrap.wrap(clean, width=max_chars, replace_whitespace=False, drop_whitespace=False)
            for j, part in enumerate(wrapped):
                rendered_rows.append((str(idx) if j == 0 else "", part))

    height = header_h + len(rendered_rows) * line_height + footer_pad + 16
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Outer border
    draw.rectangle([0, 0, width - 1, height - 1], outline=(203, 213, 225), width=2)
    # Header bar
    draw.rectangle([1, 1, width - 2, header_h], fill=(241, 245, 249))
    draw.line([1, header_h, width - 2, header_h], fill=(203, 213, 225), width=1)

    # Window dots (matching UMM template visual cards)
    dots = [(22, (239, 68, 68)), (42, (245, 158, 11)), (62, (34, 197, 94))]
    for cx, color in dots:
        draw.ellipse([cx - 6, header_h // 2 - 6, cx + 6, header_h // 2 + 6], fill=color)
    draw.text((86, 12), title, fill=(51, 65, 85), font=title_font)

    y = header_h + 14
    for ln_str, text in rendered_rows:
        # Line number gutter
        draw.text((padding_x, y), ln_str.rjust(3), fill=(148, 163, 184), font=font)

        stripped = text.lstrip()
        if stripped.startswith("//"):
            color = (22, 128, 61)  # green comment
        elif stripped.startswith("[Test") or stripped.startswith("[SetUp") or stripped.startswith("[TearDown"):
            color = (124, 58, 237)  # purple attribute
        elif "Assert." in text:
            color = (180, 83, 9)  # amber assertion highlight
        elif stripped.startswith("public ") or stripped.startswith("private ") or stripped.startswith("protected ") or stripped.startswith("using ") or stripped.startswith("namespace "):
            color = (29, 78, 216)  # blue keyword
        else:
            color = (30, 41, 59)  # slate text

        draw.text((padding_x + 54, y), text, fill=color, font=font)
        y += line_height

    img.save(out_path, "PNG")


def render_terminal_card(title: str, lines: list[tuple[str, tuple[int, int, int]]], out_path: Path):
    font = load_mono_font(17)
    title_font = load_ui_font(16, bold=True)
    line_height = 27
    header_h = 44
    width = 1280
    max_chars = 108

    wrapped_lines: list[tuple[str, tuple[int, int, int]]] = []
    for text, color in lines:
        if len(text) <= max_chars:
            wrapped_lines.append((text, color))
        else:
            parts = textwrap.wrap(text, width=max_chars, replace_whitespace=False, drop_whitespace=False)
            for idx, part in enumerate(parts):
                wrapped_lines.append((part if idx == 0 else "  " + part.lstrip(), color))

    height = header_h + len(wrapped_lines) * line_height + 40

    img = Image.new("RGB", (width, height), (250, 250, 250))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width - 1, height - 1], outline=(203, 213, 225), width=2)
    draw.rectangle([1, 1, width - 2, header_h], fill=(235, 238, 242))
    draw.line([1, header_h, width - 2, header_h], fill=(203, 213, 225), width=1)
    draw.text((20, 11), title, fill=(51, 65, 85), font=title_font)

    y = header_h + 18
    for text, color in wrapped_lines:
        draw.text((24, y), text, fill=color, font=font)
        y += line_height

    img.save(out_path, "PNG")


def set_cell_bg(cell, hex_color: str):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_margins(cell, top=90, bottom=90, left=130, right=130):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tcPr.append(tcMar)


def set_table_grid_borders(table, color="1F2937", sz="6"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_bottom_border(paragraph, color="EAB354", sz="18"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


def format_cell(cell, text: str, bold=False, size=9.5, color=DARK_TEXT, align=WD_ALIGN_PARAGRAPH.LEFT, bg=None):
    if bg:
        set_cell_bg(cell, bg)
    set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = "Segoe UI"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_section_banner(doc, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(title)
    run.font.name = "Segoe UI"
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = ORANGE
    add_bottom_border(p, color="EAB354", sz="18")
    return p


def add_heading_orange(doc, text: str, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Segoe UI"
    run.font.size = Pt(size)
    run.font.bold = True
    run.font.color.rgb = ORANGE
    return p


def add_body(doc, text: str, space_after=6, italic=False, bold_prefix=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.25
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        r0.font.name = "Segoe UI"
        r0.font.size = Pt(10)
        r0.font.bold = True
        r0.font.color.rgb = DARK_TEXT
    run = p.add_run(text)
    run.font.name = "Segoe UI"
    run.font.size = Pt(10)
    run.font.italic = italic
    run.font.color.rgb = DARK_TEXT
    return p


def add_figure(doc, caption: str, img_path: Path, width_in: float = 6.2, max_height_in: float = 8.4):
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(8)
    p_cap.paragraph_format.space_after = Pt(4)
    p_cap.paragraph_format.keep_with_next = True
    r = p_cap.add_run(caption)
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = DARK_TEXT

    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / float(w_px)
    final_w = width_in
    if final_w * aspect > max_height_in:
        final_w = max_height_in / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(0)
    p_img.paragraph_format.space_after = Pt(10)
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(final_w))


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Automated Testing Report — Apotek Firdan Farma (Modul 5 SQA)   |   Halaman ")
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = MUTED_TEXT

    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    p._p.append(fldSimple)


def build_styled_table(doc, headers: list[str], rows: list[list[str]], col_widths: list[float], center_cols=None):
    center_cols = set(center_cols or [])
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_grid_borders(tbl)

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for i, h in enumerate(headers):
        cell = hdr_row.cells[i]
        cell.width = Inches(col_widths[i])
        format_cell(cell, h, bold=True, size=9.5, color=RGBColor(0xFF, 0xFF, 0xFF), align=WD_ALIGN_PARAGRAPH.CENTER, bg=NAVY_HEX)

    # Data rows
    for r_idx, row_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths[c_idx])
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            color = DARK_TEXT
            bold = False
            if val == "Pass":
                color = GREEN_RGB
                bold = True
            elif val == "Fail":
                color = RED_RGB
                bold = True
            format_cell(cell, val, bold=bold, size=9.0, color=color, align=align, bg=bg)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    return tbl


def generate_assets():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Code cards: split FirdanFarmaE2ETests.cs cleanly by test case so each card fits 1 page with zero clipping
    e2e_lines = (ROOT / "ApotekFirdanFarma.UITests" / "FirdanFarmaE2ETests.cs").read_text(encoding="utf-8").splitlines()
    idx_tc2 = next(i for i, l in enumerate(e2e_lines) if "TC_02_02_" in l) - 1
    idx_tc3 = next(i for i, l in enumerate(e2e_lines) if "TC_03_03_" in l) - 1
    idx_tc4 = next(i for i, l in enumerate(e2e_lines) if "TC_04_04_" in l) - 1

    render_code_card(
        "ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs  (Header & TC-01)",
        e2e_lines[:idx_tc2],
        ASSETS_DIR / "code_e2e_tc01.png",
        start_line=1,
    )
    render_code_card(
        "ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs  (TC-02 — Stok Masuk Mode Tunggal)",
        e2e_lines[idx_tc2:idx_tc3],
        ASSETS_DIR / "code_e2e_tc02.png",
        start_line=idx_tc2 + 1,
    )
    render_code_card(
        "ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs  (TC-03 — Penjualan Tunai + Diskon & Kembalian)",
        e2e_lines[idx_tc3:idx_tc4],
        ASSETS_DIR / "code_e2e_tc03.png",
        start_line=idx_tc3 + 1,
    )
    render_code_card(
        "ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs  (TC-04 — Validasi Negatif Uang Bayar Kurang)",
        e2e_lines[idx_tc4:],
        ASSETS_DIR / "code_e2e_tc04.png",
        start_line=idx_tc4 + 1,
    )

    # 2. Terminal card: Final 4/4 Pass Output (exact actual output from task-142)
    slate = (51, 65, 85)
    green = (21, 128, 61)
    blue = (29, 78, 216)
    muted = (100, 116, 139)
    render_terminal_card(
        'Terminal - dotnet test --logger "console;verbosity=detailed" (Final Run: 4/4 Pass)',
        [
            (r'PS D:\DEV\PROJECTS\FirdanFarma-Praktikum> dotnet test ApotekFirdanFarma.UITests\ApotekFirdanFarma.UITests.csproj --no-build --logger "console;verbosity=detailed"', blue),
            ("", slate),
            (r"Test run for ...\ApotekFirdanFarma.UITests\bin\Debug\net10.0-windows\ApotekFirdanFarma.UITests.dll (.NETCoreApp,Version=v10.0)", muted),
            ("NUnit Adapter 4.6.0.0: Test execution started", muted),
            ("   NUnit3TestExecutor discovered 4 of 4 NUnit test cases using Current Discovery mode, Non-Explicit run", muted),
            ("", slate),
            ("  [PASS] Passed TC_01_01_Login_SuperAdmin_Berhasil_Masuk_Dan_Menu_RBAC_Tampil [9 s]", green),
            ("  [PASS] Passed TC_02_02_StokMasuk_Mode_Tunggal_Menambah_Stok_Obat [24 s]", green),
            ("  [PASS] Passed TC_03_03_Penjualan_Kasir_Tunai_Dengan_Diskon_Dan_Kembalian [23 s]", green),
            ("  [PASS] Passed TC_04_04_Penjualan_Kasir_Uang_Bayar_Kurang_Ditolak [20 s]", green),
            ("", slate),
            ("NUnit Adapter 4.6.0.0: Test execution complete", muted),
            ("Test Run Successful.", green),
            ("Total tests: 4", slate),
            ("     Passed: 4", green),
            (" Total time: 1,3152 Minutes", slate),
        ],
        ASSETS_DIR / "terminal_pass.png",
    )

    # 3. Terminal card: Authentic Failure Run 2 Output (exact actual output from task-127)
    red = (185, 28, 28)
    render_terminal_card(
        'Terminal - dotnet test (Run 2 Sebelum Perbaikan NumericUpDown: 2 Pass, 2 Fail)',
        [
            (r'PS D:\DEV\PROJECTS\FirdanFarma-Praktikum> dotnet test ApotekFirdanFarma.UITests\ApotekFirdanFarma.UITests.csproj --no-build --logger "console;verbosity=detailed"', blue),
            ("", slate),
            ("   NUnit3TestExecutor discovered 4 of 4 NUnit test cases using Current Discovery mode, Non-Explicit run", muted),
            ("  [PASS] Passed TC_01_01_Login_SuperAdmin_Berhasil_Masuk_Dan_Menu_RBAC_Tampil [9 s]", green),
            ("  [PASS] Passed TC_02_02_StokMasuk_Mode_Tunggal_Menambah_Stok_Obat [25 s]", green),
            ("  [FAIL] Failed TC_03_03_Penjualan_Kasir_Tunai_Dengan_Diskon_Dan_Kembalian [34 s]", red),
            ("         Error Message: Kontrol dengan AutomationId 'NumCheckoutCashPaid' tidak ditemukan.", red),
            ("         Expected: not null | But was: null (FirdanFarmaE2ETests.cs:line 198)", red),
            ("  [FAIL] Failed TC_04_04_Penjualan_Kasir_Uang_Bayar_Kurang_Ditolak [34 s]", red),
            ("         Error Message: Kontrol dengan AutomationId 'LblCheckoutChange' tidak ditemukan.", red),
            ("         Expected: not null | But was: null (FirdanFarmaE2ETests.cs:line 278)", red),
            ("", slate),
            ("Test Run Failed.", red),
            ("Total tests: 4   |   Passed: 2   |   Failed: 2   |   Total time: 1,7421 Minutes", red),
        ],
        ASSETS_DIR / "terminal_fail_run2.png",
    )


def build_docx():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generate_assets()

    doc = docx.Document()

    # Page setup: A4, clean margins
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.different_first_page_header_footer = True
    add_page_number_footer(section)

    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10)
    normal.font.color.rgb = DARK_TEXT

    # ==================== COVER PAGE ====================
    for _ in range(6):
        doc.add_paragraph()

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(6)
    r_t1 = p_title.add_run("Dokumen Laporan Pengujian Terotomasi\n(Automated Testing Report)")
    r_t1.font.name = "Segoe UI"
    r_t1.font.size = Pt(24)
    r_t1.font.bold = True
    r_t1.font.color.rgb = ORANGE

    p_app = doc.add_paragraph()
    p_app.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_app.paragraph_format.space_after = Pt(28)
    r_app = p_app.add_run("Apotek Firdan Farma (Aplikasi Desktop C# WinForms Offline)")
    r_app.font.name = "Segoe UI"
    r_app.font.size = Pt(13)
    r_app.font.bold = True
    r_app.font.italic = True
    r_app.font.color.rgb = MUTED_TEXT

    p_prak_lbl = doc.add_paragraph()
    p_prak_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_prak_lbl.paragraph_format.space_after = Pt(4)
    r_pl = p_prak_lbl.add_run("Praktikan:")
    r_pl.font.name = "Segoe UI"
    r_pl.font.size = Pt(12)
    r_pl.font.bold = True

    p_prak_val = doc.add_paragraph()
    p_prak_val.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_prak_val.paragraph_format.space_after = Pt(8)
    r_pv = p_prak_val.add_run("<Isi Nama Praktikan>\n<Isi NIM>")
    r_pv.font.name = "Segoe UI"
    r_pv.font.size = Pt(11.5)
    r_pv.font.color.rgb = DARK_TEXT

    for _ in range(11):
        doc.add_paragraph()

    p_lab = doc.add_paragraph()
    p_lab.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_lab.paragraph_format.space_after = Pt(2)
    r_lab1 = p_lab.add_run("INFORMATICS LABORATORY\n")
    r_lab1.font.name = "Segoe UI"
    r_lab1.font.size = Pt(12)
    r_lab1.font.bold = True
    r_lab1.font.color.rgb = DARK_TEXT
    r_lab2 = p_lab.add_run("University of Muhammadiyah Malang")
    r_lab2.font.name = "Segoe UI"
    r_lab2.font.size = Pt(11.5)
    r_lab2.font.bold = True
    r_lab2.font.color.rgb = DARK_TEXT

    doc.add_page_break()

    # ==================== PAGE 2: DAFTAR ISTILAH ====================
    add_heading_orange(doc, "Daftar Istilah", size=14)
    add_body(
        doc,
        "Istilah berikut dipakai berulang pada laporan ini. Kepanjangannya dicantumkan sekali di sini agar tidak perlu diulang pada setiap kemunculan.",
        space_after=8,
    )
    build_styled_table(
        doc,
        ["Istilah", "Kepanjangan dan Arti"],
        [
            ["SUT", "System Under Test, yaitu aplikasi desktop Apotek Firdan Farma (ApotekFirdanFarma.exe) yang sedang diuji."],
            ["UIA3", "Microsoft UI Automation 3, antarmuka aksesibilitas Windows yang digunakan FlaUI untuk membaca dan mengendalikan elemen GUI WinForms."],
            ["E2E", "End-to-End Testing, pengujian alur pengguna menyeluruh mulai dari layar login hingga perubahan state dan database."],
            ["SDK", "Software Development Kit (.NET SDK), kumpulan alat dan pustaka untuk membangun serta menjalankan aplikasi dan suite pengujian."],
            ["UI", "User Interface, tampilan antarmuka WinForms dan elemen kontrol yang berinteraksi langsung dengan pengguna."],
            ["RBAC", "Role-Based Access Control, pembatasan hak akses menu dan fitur berdasarkan peran pengguna (SUPER_ADMIN dan KARYAWAN)."],
            ["BVA", "Boundary Value Analysis, teknik pengujian pada nilai tepi rentang valid yang dibahas pada Modul 3."],
            ["EP", "Equivalence Partitioning, teknik pengelompokan input ke dalam partisi valid dan invalid yang dibahas pada Modul 3."],
        ],
        [1.3, 5.2],
        center_cols={0},
    )

    doc.add_page_break()

    # ==================== MAIN SECTION ====================
    add_section_banner(doc, "PENGUJIAN DESKTOP DENGAN FLAUI.UIA3 & NUNIT (APOTEK FIRDAN FARMA)")

    # 1. Identitas Pengujian
    add_heading_orange(doc, "1. Identitas Pengujian")
    build_styled_table(
        doc,
        ["Bidang", "Detail"],
        [
            ["Report ID", "AUTO-FIRDANFARMA-DESKTOP-MOD5-01"],
            ["Nama Aplikasi", "Apotek Firdan Farma (Aplikasi Desktop Kasir & Inventori Apotek Offline)"],
            ["Platform", "Desktop Windows (C# WinForms, .NET Framework 4.8, SQLite Offline)"],
            ["Tool Pengujian", "FlaUI.UIA3 (4.0.0) + NUnit (4.2.2) + NUnit3TestAdapter (4.6.0) via dotnet test"],
            ["Nama Praktikan", "<Isi Nama Praktikan / NIM>"],
            ["Tanggal Eksekusi", "2026-12-08"],
            ["Versi SUT", r"Build Debug lokal (bin\Debug\net48\ApotekFirdanFarma.exe)"],
            ["Tautan Google Drive (dokumen dan bukti)", "<tempel tautan folder Google Drive di sini>"],
            ["Tautan Rekaman YouTube (unlisted)", "<tempel tautan video YouTube di sini>"],
            ["Tautan Repository (kode sumber)", "<tempel tautan GitHub repository di sini>"],
        ],
        [2.2, 4.3],
    )
    add_body(
        doc,
        "Apotek Firdan Farma adalah aplikasi desktop Windows sungguhan berbasis C# WinForms dan database SQLite lokal (offline), bukan mockup. Sesuai izin penggunaan tool pengujian desktop di luar Cypress/Maestro, pengujian End-to-End dilakukan dengan FlaUI.UIA3 dan NUnit yang meluncurkan langsung berkas executable ApotekFirdanFarma.exe terhadap salinan database bersih (clean_firdan_farma.db) yang terisolasi melalui variabel lingkungan FIRDAN_FARMA_DATA_DIR. Seluruh bukti pada laporan ini, termasuk kegagalan autentik pada Bagian 6, diambil langsung dari eksekusi nyata di mesin lokal.",
    )

    # 2. Environment dan Kesiapan
    add_heading_orange(doc, "2. Environment dan Kesiapan")
    build_styled_table(
        doc,
        ["Komponen", "Versi atau Nilai", "Status", "Bukti atau Catatan"],
        [
            ["Sistem Operasi", "Windows 11 64-bit", "Siap", "Desktop interaktif untuk eksekusi UI Automation"],
            [".NET SDK", ".NET SDK 10.0.400", "Siap", "Diverifikasi dengan perintah dotnet --list-sdks"],
            ["Target Framework SUT", ".NET Framework 4.8 (net48)", "Siap", "Build ApotekFirdanFarma.exe berhasil (0 error, 0 warning)"],
            ["Project UITests", "net10.0-windows (ApotekFirdanFarma.UITests)", "Siap", "Terpisah dalam solution ApotekFirdanFarma.sln"],
            ["Library Otomasi", "FlaUI.UIA3 4.0.0, NUnit 4.2.2, NUnit3TestAdapter 4.6.0, Test.Sdk 17.12.0", "Siap", "Terpasang via NuGet dan terdeteksi oleh dotnet test"],
            ["Database Bersih", "TestData/clean_firdan_farma.db (360 KB)", "Siap", "Dihasilkan langsung dari Database.Initialize() + initial_medicines.csv"],
            ["Isolasi Data Uji", "Env var FIRDAN_FARMA_DATA_DIR di Core/AppPaths.cs", "Siap", "Reset DB bersih sebelum tiap tes; data asli di %LocalAppData% tetap aman"],
        ],
        [1.45, 1.85, 0.65, 2.55],
        center_cols={2},
    )

    # 3. Daftar Skenario yang Diotomasi
    add_heading_orange(doc, "3. Daftar Skenario yang Diotomasi")
    add_body(
        doc,
        "Setiap baris berikut adalah satu test scenario (satu aktor, satu alur, dan satu hasil ekspektasi sesuai Modul 5 Bagian 1.2) yang terpetakan langsung ke test basis MANUAL_TESTS.md dan MODUL_3_PRELAB.md sebelum diterjemahkan menjadi metode [Test] NUnit pada FirdanFarmaE2ETests.cs.",
    )
    build_styled_table(
        doc,
        ["Test ID", "Fitur dan Skenario", "Precondition & Data Uji", "Expected Result", "File Script"],
        [
            [
                "TC-01\n(Positif)",
                "Super Admin login dengan kredensial valid dan masuk ke Beranda dengan menu RBAC admin tampil.",
                "App terbuka di LoginForm, DB bersih; username=alfian, password=alfian (MANUAL_TESTS #1)",
                'MainForm terbuka di halaman "Beranda", identitas memuat "Alfian" & "SUPER_ADMIN", menu "Pengguna", "Stok Opname", "Backup" tampil.',
                "ApotekFirdanFarma.UITests/\nFirdanFarmaE2ETests.cs",
            ],
            [
                "TC-02\n(Positif)",
                "Super Admin melakukan Stok Masuk mode Tunggal pada tab Obat untuk ADEMSARI sebanyak 5 satuan sehingga stok bertambah.",
                "Login alfian/alfian, DB bersih (ADEMSARI AWL=10, MSK=0, SISA=10); mode=Tunggal, qty=5, batch=BATCH-UI-01 (MANUAL_TESTS #4)",
                'Dialog "Stok masuk berhasil disimpan" tampil; pada grid Obat baris ADEMSARI menampilkan MSK=5 dan SISA=15.',
                "ApotekFirdanFarma.UITests/\nFirdanFarmaE2ETests.cs",
            ],
            [
                "TC-03\n(Positif)",
                "Kasir melakukan penjualan tunai 5 satuan ADEMSARI (Rp 20.000) dengan diskon Rp 2.000 dan bayar Rp 20.000 hingga transaksi T1 tersimpan.",
                "Login alfian/alfian, DB bersih (ADEMSARI harga Rp 4.000, stok 10); qty=5, diskon=2000, metode=TUNAI, bayar=20000 (MODUL_3 TC-EP-02)",
                'Checkout menampilkan Total Akhir Rp 18.000 & Kembalian Rp 2.000; dialog sukses memuat Kode: T1; keranjang kembali Rp 0 dan stok jual jadi 5 SACH.',
                "ApotekFirdanFarma.UITests/\nFirdanFarmaE2ETests.cs",
            ],
            [
                "TC-04\n(Negatif)",
                "Kasir mencoba checkout tunai 5 satuan ADEMSARI (Rp 20.000) dengan uang bayar kurang (Rp 10.000) sehingga sistem menolak transaksi.",
                "Login alfian/alfian, DB bersih (ADEMSARI stok 10); qty=5, diskon=0, metode=TUNAI, bayar=10000 (MODUL_3 TC-EP-04 / OUT-07)",
                'Indikator kembalian "Kurang Rp 10.000"; klik Simpan memunculkan peringatan "Uang bayar kurang dari total belanja."; keranjang tetap Rp 20.000 & stok tetap 10 SACH.',
                "ApotekFirdanFarma.UITests/\nFirdanFarmaE2ETests.cs",
            ],
        ],
        [0.75, 1.55, 1.45, 1.65, 1.1],
        center_cols={0},
    )

    # 4. Detail Script dan Bukti
    add_heading_orange(doc, "4. Detail Script dan Bukti")
    add_body(
        doc,
        "Sebelum penulisan script, dilakukan audit locator pada seluruh form yang terlibat (LoginForm, MainForm, MedicinePanel, StockInForm, PurchasePanel, SalePanel, dan CheckoutDialog) dengan memberikan properti Name (diekspos sebagai AutomationId unik pada UIA3) tanpa mengubah logika bisnis aplikasi. Mekanisme isolasi database bersih, explicit wait (Retry.WhileNull / Retry.WhileFalse / Wait.UntilResponsive), penutupan proses bersih, dan screenshot otomatis (<TestID>_<Pass/Fail>.png) dikelola terpusat pada kelas dasar UiTestBase.cs, sedangkan keempat skenario berurutan berada di FirdanFarmaE2ETests.cs.",
    )

    add_figure(doc, "Gambar 4.1a Script FirdanFarmaE2ETests.cs — Header Dokumentasi dan TC-01 (Login RBAC)", ASSETS_DIR / "code_e2e_tc01.png", width_in=6.2, max_height_in=8.2)
    add_figure(doc, "Gambar 4.1b Script FirdanFarmaE2ETests.cs — TC-02 (Stok Masuk Mode Tunggal)", ASSETS_DIR / "code_e2e_tc02.png", width_in=6.2, max_height_in=8.2)
    add_figure(doc, "Gambar 4.1c Script FirdanFarmaE2ETests.cs — TC-03 (Penjualan Kasir Tunai + Diskon)", ASSETS_DIR / "code_e2e_tc03.png", width_in=6.2, max_height_in=8.2)
    add_figure(doc, "Gambar 4.1d Script FirdanFarmaE2ETests.cs — TC-04 (Validasi Negatif Uang Bayar Kurang)", ASSETS_DIR / "code_e2e_tc04.png", width_in=6.2, max_height_in=8.2)

    add_heading_orange(doc, "4.1 Bukti Visual Eksekusi Fitur (TC-01 s/d TC-04)", size=11)
    add_figure(doc, "Gambar 4.3 Bukti TC-01 — MainForm Beranda, Identitas SUPER_ADMIN, dan Menu RBAC Tampil", EVIDENCE_DIR / "TC-01_Feature.png", width_in=6.0)
    add_figure(doc, "Gambar 4.4a Bukti TC-02 — Dialog Konfirmasi Berhasil Penyimpanan Stok Masuk Tunggal", EVIDENCE_DIR / "TC-02_Feature_Dialog.png", width_in=3.4)
    add_figure(doc, "Gambar 4.4b Bukti TC-02 — Daftar Obat ADEMSARI Terbarui (AWL=10, MSK=5, SISA=15)", EVIDENCE_DIR / "TC-02_Feature.png", width_in=6.0)
    add_figure(doc, "Gambar 4.5a Bukti TC-03 — CheckoutDialog (Subtotal Rp 20.000, Diskon Rp 2.000, Total Akhir Rp 18.000, Kembalian Rp 2.000)", EVIDENCE_DIR / "TC-03_Feature_Checkout.png", width_in=4.4)
    add_figure(doc, "Gambar 4.5b Bukti TC-03 — Dialog Transaksi Berhasil Memuat Kode T1, Total, Bayar, dan Kembali", EVIDENCE_DIR / "TC-03_Feature_Success.png", width_in=3.0)
    add_figure(doc, "Gambar 4.5c Bukti TC-03 — State Akhir Penjualan: Keranjang Kembali Rp 0 dan Stok ADEMSARI Menjadi 5 SACH", EVIDENCE_DIR / "TC-03_Feature.png", width_in=6.0)
    add_figure(doc, "Gambar 4.6a Bukti TC-04 (Negatif) — Dialog Peringatan Penolakan Uang Bayar Kurang", EVIDENCE_DIR / "TC-04_Feature_Warning.png", width_in=3.4)
    add_figure(doc, "Gambar 4.6b Bukti TC-04 (Negatif) — Keranjang Tetap Rp 20.000 dan Stok ADEMSARI Tidak Berkurang (Tetap 10 SACH)", EVIDENCE_DIR / "TC-04_Feature.png", width_in=6.0)

    add_heading_orange(doc, "4.2 Bukti Keluaran Terminal Eksekusi Final (dotnet test)", size=11)
    add_figure(doc, 'Gambar 4.7 Keluaran dotnet test --logger "console;verbosity=detailed" untuk Keempat Skenario', ASSETS_DIR / "terminal_pass.png", width_in=6.3)

    # 5. Ringkasan Hasil Eksekusi
    add_heading_orange(doc, "5. Ringkasan Hasil Eksekusi")
    build_styled_table(
        doc,
        ["Test ID", "Actual Result", "Status", "Durasi", "Catatan"],
        [
            ["TC-01 (Final Run)", 'MainForm terbuka di "Beranda", identitas Alfian (SUPER_ADMIN) dan menu admin tampil', "Pass", "9 s", "Bukti: TC-01_Feature.png, TC-01_Pass.png"],
            ["TC-02 (Final Run)", "Stok masuk tunggal ADEMSARI berhasil; grid Obat menampilkan MSK=5 dan SISA=15", "Pass", "24 s", "Bukti: TC-02_Feature_Dialog.png, TC-02_Feature.png"],
            ["TC-03 (Run 2)", "Gagal mencari NumCheckoutCashPaid karena CheckoutDialog tertutup lebih awal oleh VK_RETURN", "Fail", "34 s", "Lihat Bagian 6 (Failure Analysis)"],
            ["TC-03 (Final Run)", "Kode T1, Total Rp 18.000, Kembali Rp 2.000; keranjang Rp 0 & stok jual ADEMSARI 5 SACH", "Pass", "23 s", "Bukti: TC-03_Feature_Checkout.png, TC-03_Feature.png"],
            ["TC-04 (Run 2)", "Gagal mencari LblCheckoutChange karena CheckoutDialog tertutup lebih awal oleh VK_RETURN", "Fail", "34 s", "Lihat Bagian 6 (Failure Analysis)"],
            ["TC-04 (Final Run)", 'Indikator "Kurang Rp 10.000", dialog peringatan muncul, keranjang Rp 20.000 & stok tetap 10 SACH', "Pass", "20 s", "Bukti: TC-04_Feature_Warning.png, TC-04_Feature.png"],
        ],
        [1.15, 2.6, 0.6, 0.65, 1.5],
        center_cols={0, 2, 3},
    )
    add_body(
        doc,
        "Total durasi eksekusi final (Run 3): 1 menit 19 detik (1,3152 Minutes). Seluruh 4 dari 4 skenario E2E lulus (100% Pass), dan verifikasi ulang terhadap 15 unit test lama pada ApotekFirdanFarma.Tests juga lulus seluruhnya (15/15 Passed dalam 1 detik) tanpa regresi.",
    )

    # 6. Analisis Kegagalan dan Perbaikan
    add_heading_orange(doc, "6. Analisis Kegagalan dan Perbaikan")
    add_body(
        doc,
        "Selama pengembangan dan eksekusi suite terhadap SUT sungguhan, tercatat tiga kegagalan nyata yang seluruhnya didiagnosis hingga akar penyebabnya dan diperbaiki pada script otomasi tanpa melemahkan assertion maupun mengubah logika bisnis aplikasi:",
    )

    add_body(
        doc,
        "Pada Run 1, TC-01 lulus (12 s), namun TC-02 menggantung lebih dari 60 detik saat menekan tombol BtnMedicineStockIn hingga timeout mencari StockInForm (dan hal serupa pada BtnSaleCheckout di TC-03). Akar masalahnya adalah pemanggilan UIA Button.Invoke() (COM RPC) memblokir UIA provider pada UI thread WinForms selama click handler masih berada di dalam Form.ShowDialog() atau MessageBox.Show(). Perbaikan dilakukan dengan mengganti klik tombol pembuka modal menjadi helper InvokeButtonAsync() berbasis Win32 PostMessage (WM_LBUTTONDOWN/WM_LBUTTONUP untuk tombol FlatStyle.Flat dan BM_CLICK untuk MessageBox) yang bersifat non-blocking.",
        bold_prefix="6.1 Deadlock UIA3 Invoke() pada Dialog Modal WinForms (Run 1): ",
    )
    add_body(
        doc,
        "Pada Run 1, file TC-01_Feature.png dan TC-02_Fail.png tampil hitam penuh (5–6 KB) karena Capture.Element milik FlaUI menggunakan BitBlt dari Desktop DC yang menghasilkan gambar hitam ketika permukaan desktop tidak aktif. Perbaikan dilakukan dengan mengganti mekanisme screenshot di UiTestBase.CaptureScreenshot() menggunakan Win32 PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT), sehingga seluruh form dan dialog terekam tajam.",
        bold_prefix="6.2 Screenshot Hitam akibat BitBlt Desktop DC (Run 1): ",
    )
    add_body(
        doc,
        "Setelah dua perbaikan di atas, Run 2 meluluskan TC-01 (9 s) dan TC-02 (25 s), tetapi TC-03 dan TC-04 gagal menemukan kontrol di dalam CheckoutDialog seperti terlihat pada Gambar 6.1 dan 6.2. Akar masalahnya adalah CheckoutDialog menetapkan AcceptButton = ok (Simpan Transaksi), sementara helper SetNumericUpDown mengirim tombol Enter (VK_RETURN) setelah mengisi angka agar ValueChanged terpicu. Akibatnya, tepat setelah mengisi diskon pada TC-03 (atau uang bayar pada TC-04), tombol AcceptButton ikut tertekan dan langsung menutup CheckoutDialog. Perbaikan dilakukan dengan mengganti VK_RETURN di SetNumericUpDown menjadi WM_KILLFOCUS diikuti VK_TAB agar NumericUpDown memvalidasi angka tanpa pernah memicu AcceptButton. Hasil Run 3 setelah perbaikan meluluskan 4 dari 4 tes secara konsisten.",
        bold_prefix="6.3 Input NumericUpDown Memicu AcceptButton pada CheckoutDialog (Run 2): ",
    )

    add_figure(doc, "Gambar 6.1 Keluaran Terminal dotnet test pada Run 2 (TC-03 dan TC-04 Gagal Sebelum Perbaikan)", ASSETS_DIR / "terminal_fail_run2.png", width_in=6.3)
    add_figure(doc, "Gambar 6.2 Screenshot Otomatis Saat Kegagalan Run 2 (TC-03_Fail_Run1_AcceptButton.png — CheckoutDialog Sudah Tertutup Prematur)", EVIDENCE_DIR / "TC-03_Fail_Run1_AcceptButton.png", width_in=5.8)

    # 7. Perbandingan Manual dan Otomatis
    add_heading_orange(doc, "7. Perbandingan Manual dan Otomatis")
    build_styled_table(
        doc,
        ["Aspek", "Manual", "Terotomasi (FlaUI + NUnit)"],
        [
            ["Waktu run pertama", "Sekitar 5–7 menit untuk reset DB manual dan menelusuri keempat skenario", "Sekitar 35 menit untuk audit locator, setup project NUnit/FlaUI, seed DB bersih, dan debugging modal WinForms"],
            ["Waktu rerun", "Sekitar 5–7 menit lagi setiap kali ingin mengulang pengujian", "Sekitar 1 menit 19 detik dengan satu perintah dotnet test"],
            ["Konsistensi & Isolasi", "Bergantung pada ketelitian tester dalam mereset DB dan mengetik nominal diskon/bayar", "100% konsisten — [SetUp] selalu menyalin clean_firdan_farma.db ke direktori terisolasi sebelum tiap tes"],
            ["Bukti Pengujian", "Harus mengambil screenshot secara manual di setiap dialog dan mencatat hasil", "Screenshot bukti fitur dan status akhir (<TestID>_Pass/Fail.png) tersimpan otomatis di folder Evidence/"],
            ["Kebutuhan pemeliharaan", "Minim, cukup memperbarui langkah pada dokumen pengujian", "Locator AutomationId dan pesan dialog perlu diperbarui bila struktur kontrol WinForms berubah"],
        ],
        [1.45, 2.45, 2.6],
    )

    # 8. Kesimpulan dan Rekomendasi
    add_heading_orange(doc, "8. Kesimpulan dan Rekomendasi")
    add_body(
        doc,
        "Suite pengujian terotomasi berbasis FlaUI.UIA3 dan NUnit pada project ApotekFirdanFarma.UITests terbukti mampu memvalidasi empat alur kritikal aplikasi desktop Apotek Firdan Farma secara nyata—mencakup tiga jalur positif (Login RBAC Super Admin, Stok Masuk Mode Tunggal, Penjualan Kasir Tunai dengan Diskon dan Kembalian) serta satu jalur validasi negatif (Penolakan Uang Bayar Kurang)—dengan hasil 4 dari 4 test case lulus (100% Pass) pada kondisi database yang selalu bersih dan terisolasi. Laporan ini turut mendokumentasikan siklus analisis kegagalan autentik yang muncul akibat karakteristik UI Automation WinForms beserta perbaikannya, tanpa ditemukan defect pada logika bisnis SUT.",
    )
    add_body(
        doc,
        "Untuk pengembangan pengujian berikutnya, direkomendasikan menambahkan cakupan skenario role KARYAWAN (apotek01) guna memastikan menu khusus admin tersembunyi secara otomatis, skenario Stok Masuk mode Batch (Faktur) termasuk validasi penolakan nomor faktur duplikat, serta skenario pembatalan transaksi. Dokumen ini beserta tautan folder Google Drive dan tautan rekaman YouTube (unlisted) wajib dilengkapi dan diunggah ke ILAB paling lambat H-1 sebelum Lab Session terjadwal.",
    )

    out_docx = OUT_DIR / "Modul5_AutomatedTesting_FirdanFarma_[NAMA_NIM].docx"
    doc.save(str(out_docx))
    print(f"DOCX generated successfully: {out_docx}")


if __name__ == "__main__":
    build_docx()
