from .printing import *
from .kinship import layout
from reportlab.pdfgen import canvas
from math import ceil
from reportlab.lib.utils import simpleSplit
from types import SimpleNamespace


def chart(pub, fmt):
    o = pub.o
    T = pub.t
    fonts()
    levels = {i: (k or 0) for i, k in pub.levels.items() if i in pub.people}
    if not levels:
        raise ValueError(
            T(
                "No people visible. Review the scope and privacy settings.|Geen personen zichtbaar. Controleer bereik en privacy."
            )
        )
    links = [
        a
        for a in pub.paths
        if a[0] in levels and a[1] in levels and a[4] in pub.families
    ]
    if not links:
        for i in levels:
            for j, d, ped, f in pub.net.edges[i]:
                if j in levels and d >= 0 and f in pub.families and (d or i < j):
                    links.append((i, j, int(bool(d)), ped, f))
    coords, paths = layout(levels, links, pub.tree)
    dark = o.dark
    bg = "#112938" if dark else "#ffffff"
    ink = "#f1f8fa" if dark else "#173448"
    accent = "#60d8bf" if dark else "#087568"
    stroke = "#8aa8b8" if dark else "#7492a2"
    shapes = []

    def text(x, y, s, size=14, color=ink, bold=False):
        shapes.append(("text", x, y, s, size, color, bold))

    def path(points, color, dash=""):
        shapes.append(("path", points, color, dash))

    def rect(x, y, w, h, fill, border):
        shapes.append(("rect", x, y, w, h, fill, border))

    points = list(coords.values()) + [q for k, ps, d in paths for q in ps]
    x0 = min(x for x, y in points) - 36
    y0 = min(y for x, y in points) - 85
    width = max(
        620,
        max(max(x + 222 for x, y in coords.values()), max(x for x, y in points))
        - x0
        + 36,
    )
    height = (
        max(max(y + 102 for x, y in coords.values()), max(y for x, y in points))
        - y0
        + 45
    )

    def move(pt):
        return pt[0] - x0, pt[1] - y0

    for kind, ps, date in paths:
        pts = [move(pt) for pt in ps]
        if kind == "child":
            path(
                pts,
                stroke if date in ("", "BIRTH") else "#ce8328",
                "" if date in ("", "BIRTH") else "6 4",
            )
        else:
            path(pts, accent, "2 4" if kind == "partners" else "")
            if kind == "marriage" and o.marriages and date and not pub.hidden:
                a, b = pts[len(pts) // 2 - 1 : len(pts) // 2 + 1]
                shown = re.search(r"\b\d{3,4}\b", date)
                if shown:
                    detail = (
                        date
                        if pdfmetrics.stringWidth(date, "GCB", 9) < 65
                        else shown[0]
                    )
                    text(
                        (a[0] + b[0] - pdfmetrics.stringWidth(detail, "GCB", 9)) / 2,
                        a[1] - 8,
                        detail,
                        9,
                        accent,
                        True,
                    )
    for i, pt in coords.items():
        x, y = move(pt)
        v = pub.people[i]
        rect(
            x,
            y,
            222,
            102,
            "#203c50" if dark else "#f4f9fa",
            accent if i == o.root else stroke,
        )
        rect(x, y, 5, 102, accent, accent)
        size = 16
        lines = simpleSplit(v["name"], "GCB", size, 194)
        while size > 7 and (
            len(lines) > 2
            or any(pdfmetrics.stringWidth(s, "GCB", size) > 194 for s in lines)
        ):
            size -= 1
            lines = simpleSplit(v["name"], "GCB", size, 194)
        if len(lines) > 3 or any(
            pdfmetrics.stringWidth(s, "GCB", size) > 194 for s in lines
        ):
            raise ValueError(
                T(
                    "Name too long for chart. Choose a text report.|Naam te lang voor kaart. Kies een tekstrapport."
                )
            )
        for j, s in enumerate(lines):
            text(x + 14, y + 23 + j * (size + 2), s, size, ink, True)

        def year(k):
            m = re.search(r"\b\d{3,4}\b", v[k])
            return m[0] if m else "?"

        text(x + 14, y + 66, year("birth") + " – " + year("death"), 14, accent)
        if o.findings and i not in pub.sensitive and pub.net.alerts[i]:
            text(
                x + 14,
                y + 88,
                str(len(pub.net.alerts[i])) + T(" alerts| meldingen"),
                11,
                "#eb995d" if dark else "#9a4921",
            )
    title = combine(pub.title, pub.author)
    size = min(21, (width - 65) / max(1, pdfmetrics.stringWidth(title, "GCB", 1)))
    if size < 8:
        raise ValueError(T("Shorten the chart title.|Kort de titel in."))
    text(32, 34, title, size, ink, True)
    width = int(ceil(width))
    height = int(ceil(height))
    if fmt in ("svg", "png"):
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" fill="{bg}"/>'
        ]
        for k, *v in shapes:
            if k == "text":
                x, y, s, z, c, b = v
                svg.append(
                    f'<text x="{x}" y="{y}" font-family="Arial" font-size="{z}" fill="{c}" font-weight="{700 if b else 400}">{escape(s)}</text>'
                )
            elif k == "rect":
                x, y, w, h, c, b = v
                svg.append(
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{c}" stroke="{b}"/>'
                )
            else:
                pts, c, dash = v
                points = " ".join(f"{x},{y}" for x, y in pts)
                style = f' stroke-dasharray="{dash}"' if dash else ""
                svg.append(
                    f'<polyline points="{points}" stroke="{c}" fill="none" stroke-width="2"{style}/>'
                )
        data = ("".join(svg) + "</svg>").encode()
        if fmt == "svg":
            return data
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtGui import QImage, QPainter
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice

        w, h = width * o.scale, height * o.scale
        if w * h > 90000000 or max(w, h) > 32000:
            raise ValueError(
                T(
                    "PNG too large. Reduce the scale or use SVG.|PNG te groot. Verklein of kies SVG."
                )
            )
        image = QImage(w, h, QImage.Format_RGB32)
        p = QPainter(image)
        QSvgRenderer(QByteArray(data)).render(p)
        p.end()
        dest = QBuffer()
        dest.open(QIODevice.WriteOnly)
        if not image.save(dest, "PNG"):
            raise ValueError("PNG")
        return bytes(dest.data())
    w, h = page(o)
    m = o.margin * mm
    aw = w - 2 * m
    ah = h - 2 * m - 24
    scale = min(aw / width, ah / height)
    if o.tiled:
        scale = max(scale, min(0.72, aw / 310, ah / 225))
    elif scale < 0.46:
        pub.warning.append(
            T(
                "Small chart labels. Choose tiled pages or larger paper.|Kleine labels. Kies tegels of groter papier."
            )
        )

    def divisions(total, visible, axis, span):
        start = 0
        out = []
        while start < total - 0.001:
            end = min(start + visible, total)
            if end < total:
                for q in sorted(
                    {move(pt)[axis] for pt in coords.values()}, reverse=True
                ):
                    if q - 5 < end < q + span + 5:
                        end = q - 6
            if end <= start + 1:
                raise ValueError(
                    T(
                        "Use larger paper or landscape orientation.|Kies groter papier of liggend formaat."
                    )
                )
            out.append((start, end))
            start = end
        return out

    xs = divisions(width, aw / scale, 0, 222)
    ys = divisions(height, ah / scale, 1, 102)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(w, h))
    c.setTitle(pub.title)
    c.setAuthor(pub.author or "GeneaCheck Studio")
    for row, (top, bottom) in enumerate(ys):
        for col, (left, right) in enumerate(xs):
            c.saveState()
            c.translate(m + (aw - width * scale) / 2 if len(xs) == 1 else m, h - m)
            c.scale(scale, scale)
            c.translate(-left, top)
            clip = c.beginPath()
            clip.rect(left, -bottom, right - left, bottom - top)
            c.clipPath(clip, stroke=0)
            c.setFillColor(HexColor(bg))
            c.rect(0, -height, width, height, stroke=0, fill=1)
            for k, *v in shapes:
                if k == "text":
                    x, y, s, z, color, bold = v
                    c.setFillColor(HexColor(color))
                    c.setFont("GCB" if bold else "GC", z)
                    c.drawString(x, -y, s)
                elif k == "rect":
                    x, y, r, b, fill, edge = v
                    c.setFillColor(HexColor(fill))
                    c.setStrokeColor(HexColor(edge))
                    c.rect(x, -y - b, r, b, fill=1)
                else:
                    pts, color, dash = v
                    c.setStrokeColor(HexColor(color))
                    c.setLineWidth(1.7)
                    c.setDash([int(x) for x in dash.split()] if dash else [])
                    for a, b in zip(pts, pts[1:]):
                        c.line(a[0], -a[1], b[0], -b[1])
                    c.setDash([])
            c.restoreState()
            c.setFont("GC", 9)
            c.drawString(m, m, "GeneaCheck Studio")
            if o.numbering:
                c.drawRightString(
                    w - m,
                    m,
                    (f"{row + 1} × {col + 1}     " if len(xs) * len(ys) > 1 else "")
                    + f"{c.getPageNumber()} / {len(xs) * len(ys)}",
                )
            c.showPage()
    c.save()
    return buf.getvalue()
