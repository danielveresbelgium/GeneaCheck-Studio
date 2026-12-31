from .i18n import reference
from .report import *
from .tables import sheets, sections, workbook, plain
from .printing import pdf, docx_report
from .chart import chart
from .site import site
import os, json


def generate(pub, fmt):
    if fmt not in kinds[pub.o.kind][1].split() or pub.o.kind == "data":
        raise ValueError(reference('message.incompatible_format'))
    if pub.o.kind == "chart":
        return chart(pub, fmt)
    if fmt in ("md", "csv"):
        return plain(pub, fmt)
    return {"pdf": pdf, "docx": docx_report, "xlsx": workbook, "html": site}[fmt](pub)


def save(p, path, fmt, data=None, lang=0):
    from .local_files import local
    dest = local(path)
    if (
        dest.suffix.lower() != "." + fmt
        or ":" in dest.name
        or dest in (Path(p.source), p.path.absolute())
    ):
        raise ValueError(reference('message.protected_file_or_unexpected_extension'))
    if fmt in ("json", "ged"):
        return p.export(dest, lang)
    if not data:
        raise ValueError(reference('message.empty_report'))
    with dest.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if dest.read_bytes() != data:
        raise ValueError(reference('message.file_verification_failed'))
