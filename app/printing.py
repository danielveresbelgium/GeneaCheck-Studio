from .tables import *
from xml.sax.saxutils import escape
from reportlab.lib import pagesizes
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Image,
    KeepTogether,
)
from reportlab.platypus.tableofcontents import TableOfContents
import os


def page(o):
    size = getattr(pagesizes, o.paper.upper())
    return pagesizes.landscape(size) if o.landscape else pagesizes.portrait(size)


def fonts():
    if "GC" in pdfmetrics.getRegisteredFontNames():
        return
    base = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for family, file in [("GC", "arial"), ("GCB", "arialbd"), ("GCS", "georgia")]:
        pdfmetrics.registerFont(TTFont(family, str(base / (file + ".ttf"))))
    pdfmetrics.registerFontFamily(
        "GC", normal="GC", bold="GCB", italic="GC", boldItalic="GCB"
    )


def disclaimer(T):
    return T(
        "Events are reported as recorded. A citation identifies a source. Only an explicit assessment indicates verification.|Gebeurtenissen zijn overgenomen uit de stamboom. Een bronvermelding geeft de herkomst aan. Alleen een uitdrukkelijke beoordeling geeft de verificatiestatus weer."
    )


def pdf(pub):
    fonts()
    T = pub.t
    o = pub.o
    buf = io.BytesIO()
    w, h = page(o)
    m = o.margin * mm
    ink = "#173448"
    teal = "#087568"

    def style(n, f, size, color, **kw):
        return ParagraphStyle(
            n,
            fontName=f,
            fontSize=size,
            leading=size * 1.35,
            textColor=HexColor(color),
            spaceAfter=size * 0.65,
            splitLongWords=True,
            **kw,
        )

    body = style("Body", "GC", o.font, ink)
    head = style("Entry", "GCB", o.font + 3, ink, spaceBefore=10, keepWithNext=True)
    group = style("Chapter", "GCS", o.font + 9, teal, spaceBefore=15, keepWithNext=True)
    title = style("Title", "GCS", o.font + 16, ink)
    small = style("Small", "GC", max(9, o.font - 1), "#435f6d")

    def para(text, st=body):
        return Paragraph(escape(text).replace("\n", "<br/>"), st)

    def frame(c, d):
        c.saveState()
        c.setStrokeColor(HexColor("#b5cdc9"))
        c.setLineWidth(0.7)
        c.line(m, h - m - 21, w - m, h - m - 21)
        c.line(m, m + 20, w - m, m + 20)
        c.setFillColor(HexColor(teal))
        c.setFont("GCB", 10)
        c.drawString(m, h - m - 11, "GeneaCheck Studio")
        c.setFont("GC", 9)
        c.setFillColor(HexColor(ink))
        c.drawRightString(w - m, h - m - 11, T(kinds[o.kind][0]))
        c.drawString(m, m + 4, T("Genealogy report|Genealogisch rapport"))
        if o.numbering:
            c.drawRightString(w - m, m + 4, T("Page |Pagina ") + str(d.page))
        c.restoreState()

    class Document(BaseDocTemplate):
        def afterFlowable(self, f):
            if getattr(f, "toc", False):
                self.notify("TOCEntry", (0, escape(f.getPlainText()), self.page))

    doc = Document(
        buf,
        pagesize=(w, h),
        title=pub.title,
        author=pub.author or "GeneaCheck Studio",
        allowSplitting=1,
    )
    doc.addPageTemplates(
        PageTemplate(
            id="report",
            frames=[
                Frame(
                    m,
                    m + 29,
                    w - 2 * m,
                    h - 2 * m - 58,
                    leftPadding=0,
                    rightPadding=0,
                    topPadding=6,
                    bottomPadding=6,
                )
            ],
            onPage=frame,
        )
    )
    parts = list(sections(pub))
    flow = []
    if o.cover:
        flow.append(Spacer(1, h * 0.20))
    flow.extend([para(T(kinds[o.kind][0]).upper(), small), para(pub.title, title)])
    if pub.author:
        flow.append(para(pub.author))
    flow.append(para(disclaimer(T), small))
    if o.cover:
        flow.append(PageBreak())
    toc = o.toc and len(parts) >= 8
    hasgroups = any(x[0] == "heading" for x in parts)
    if toc:
        listing = TableOfContents()
        listing.levelStyles = [style("contents", "GC", o.font, ink)]
        flow.extend([para(T("Contents|Inhoud"), group), listing, PageBreak()])
    if not parts:
        flow.append(
            para(T("No entries in this selection.|Geen gegevens in deze selectie."))
        )
    for kind, name, rows, images in parts:
        entry = para(name, group if kind == "heading" else head)
        entry.toc = toc and (kind == "heading" or not hasgroups)
        flow.append(entry)
        for label, value in rows:
            text = escape(value).replace("\n", "<br/>")
            flow.append(
                Paragraph(
                    f'<font color="{teal}"><b>{escape(label)}</b></font>   {text}', body
                )
            )
        if not rows and kind != "heading":
            flow.append(
                para(
                    T(
                        "No additional details released.|Geen verdere gegevens vrijgegeven."
                    ),
                    small,
                )
            )
        for caption, image in images:
            im = Image(io.BytesIO(base64.b64decode(image)))
            im._restrictSize(w - 2 * m, min((h - 2 * m - 70) * 0.55, 350))
            flow.append(KeepTogether([im, para(caption, small)]))
    doc.multiBuild(flow)
    return buf.getvalue()


def docx_report(pub):
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.section import WD_ORIENT
    from PIL import Image as Pic

    d = Document()
    o = pub.o
    T = pub.t
    w, h = page(o)
    sec = d.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE if o.landscape else WD_ORIENT.PORTRAIT
    sec.page_width = Pt(w)
    sec.page_height = Pt(h)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Pt(
        o.margin * mm
    )
    sec.header_distance = sec.footer_distance = Pt(o.margin * mm * 0.4)
    for k, size, color in [
        ("Normal", o.font, "19374B"),
        ("Title", o.font + 12, "173448"),
        ("Heading 1", o.font + 7, "087568"),
        ("Heading 2", o.font + 3, "173448"),
    ]:
        st = d.styles[k]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor.from_string(color)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.1
    d.core_properties.author = pub.author or "GeneaCheck Studio"
    d.core_properties.title = pub.title
    d.core_properties.comments = ""
    d.core_properties.last_modified_by = ""
    sec.header.paragraphs[0].add_run("GeneaCheck Studio").bold = True
    if o.numbering:
        foot = sec.footer.paragraphs[0]
        foot.alignment = 2
        foot.add_run(T("Page |Pagina "))
        f = OxmlElement("w:fldSimple")
        f.set(qn("w:instr"), "PAGE")
        foot._p.append(f)
    d.add_heading(pub.title, 0)
    if pub.author:
        d.add_paragraph(pub.author)
    d.add_paragraph(disclaimer(T))
    if o.cover:
        d.add_page_break()
    parts = list(sections(pub))
    if o.toc and len(parts) >= 8:
        d.add_heading(T("Contents|Inhoud"), 1)
        chapters = [x[1] for x in parts if x[0] == "heading"] or [x[1] for x in parts]
        for s in chapters:
            d.add_paragraph(s, style="List Number")
        d.add_page_break()
    if not parts:
        d.add_paragraph(
            T("No entries in this selection.|Geen gegevens in deze selectie.")
        )
    for kind, name, rows, images in parts:
        d.add_heading(name, 1 if kind == "heading" else 2)
        if rows:
            table = d.add_table(rows=0, cols=2)
            table.style = "Light Shading Accent 1"
            table.autofit = False
            for j, fraction in enumerate((0.27, 0.73)):
                table.columns[j].width = Pt((w - 2 * o.margin * mm) * fraction)
            for label, value in rows:
                cells = table.add_row().cells
                for j, v in enumerate((label, value)):
                    a = cells[j].paragraphs[0]
                    a.style = d.styles["Normal"]
                    a.paragraph_format.space_before = Pt(3)
                    run = a.add_run(v)
                    run.bold = j == 0
                    run.font.color.rgb = RGBColor.from_string("173448")
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:fill"), "E2F0EF" if j == 0 else "F5F8FA")
                    cells[j]._tc.get_or_add_tcPr().append(shade)
        for caption, image in images:
            stream = io.BytesIO(base64.b64decode(image))
            pw, ph = Pic.open(stream).size
            stream.seek(0)
            d.add_picture(
                stream,
                width=Pt(
                    min(
                        w - 2 * o.margin * mm - 8,
                        (h - 2 * o.margin * mm) * 0.5 * pw / ph,
                        390,
                    )
                ),
            )
            d.paragraphs[-1].paragraph_format.keep_with_next = True
            d.add_paragraph(caption, style="Caption")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
