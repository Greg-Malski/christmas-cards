"""Avery 5160 address labels.

A US Letter sheet holds 30 labels, 3 columns by 10 rows.
Each label is 1 inch by 2.625 inches.
The top margin is 0.5 inch, the side margin is 0.1875 inch,
and the gap between columns is 0.125 inch. Rows touch.
Avery 8160 uses this same layout.
"""

from __future__ import annotations

from io import BytesIO

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


class Avery5160:
    _page_width = 8.5 * 72
    _page_height = 11 * 72
    _columns = 3
    _rows = 10
    _label_width = 2.625 * 72
    _label_height = 1 * 72
    _left_margin = 0.1875 * 72
    _top_margin = 0.5 * 72
    _column_gap = 0.125 * 72
    _row_pitch = 1 * 72

    @property
    def PageWidth(self) -> float:
        return self._page_width

    @property
    def PageHeight(self) -> float:
        return self._page_height

    @property
    def Columns(self) -> int:
        return self._columns

    @property
    def Rows(self) -> int:
        return self._rows

    @property
    def PerSheet(self) -> int:
        return self._columns * self._rows

    @property
    def LabelWidth(self) -> float:
        return self._label_width

    @property
    def LabelHeight(self) -> float:
        return self._label_height

    @property
    def LeftMargin(self) -> float:
        return self._left_margin

    @property
    def TopMargin(self) -> float:
        return self._top_margin

    @property
    def ColumnPitch(self) -> float:
        return self._label_width + self._column_gap

    @property
    def RowPitch(self) -> float:
        return self._row_pitch


class LabelRect:
    def __init__(self, page: int, x: float, y: float, width: float, height: float) -> None:
        self._page = page
        self._x = x
        self._y = y
        self._width = width
        self._height = height

    @property
    def Page(self) -> int:
        return self._page

    @property
    def X(self) -> float:
        return self._x

    @property
    def Y(self) -> float:
        return self._y

    @property
    def Width(self) -> float:
        return self._width

    @property
    def Height(self) -> float:
        return self._height


LABEL_STOCK = Avery5160()


def label_rect(slot: int) -> LabelRect:
    if isinstance(slot, bool) or not isinstance(slot, int) or slot < 0:
        raise ValueError("A label slot cannot be negative.")
    stock = LABEL_STOCK
    page = slot // stock.PerSheet
    index = slot % stock.PerSheet
    column = index % stock.Columns
    row = index // stock.Columns
    x = stock.LeftMargin + column * stock.ColumnPitch
    y = stock.PageHeight - stock.TopMargin - row * stock.RowPitch - stock.LabelHeight
    return LabelRect(page, x, y, stock.LabelWidth, stock.LabelHeight)


def parse_skip(raw: str | int | None) -> int:
    if isinstance(raw, bool):
        raise ValueError("Skip must be a number from 0 to 29.")
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return 0
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError("Skip must be a number from 0 to 29.") from None
    if value < 0 or value > 29:
        raise ValueError("Skip must be a number from 0 to 29.")
    return value


def parse_count(raw: str | int | None, *, default: int = 30) -> int:
    if isinstance(raw, bool):
        raise ValueError("Print between 1 and 300 return labels.")
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        raw = default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError("Print between 1 and 300 return labels.") from None
    if value < 1 or value > 300:
        raise ValueError("Print between 1 and 300 return labels.")
    return value


def render_label_pdf(blocks: list[list[str]], *, skip: int = 0) -> bytes:
    if not blocks:
        raise ValueError("Choose at least one address to print.")
    skip = parse_skip(skip)
    stock = LABEL_STOCK
    buffer = BytesIO()
    pdf = canvas.Canvas(
        buffer,
        pagesize=(stock.PageWidth, stock.PageHeight),
        pageCompression=0,
    )
    pdf.setTitle("Christmas card labels")
    pdf.setAuthor("Christmas Cards")
    current_page: int | None = None
    for index, lines in enumerate(blocks):
        rect = label_rect(skip + index)
        if current_page is None:
            current_page = rect.Page
        elif rect.Page != current_page:
            pdf.showPage()
            current_page = rect.Page
        _draw_label(pdf, rect, lines)
    pdf.save()
    return buffer.getvalue()


def _printable(text: str) -> str:
    return str(text).encode("cp1252", errors="replace").decode("cp1252")


def _wrap(text: str, font: str, size: float, max_width: float) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if stringWidth(trial, font, size) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _layout(lines: list[str], max_width: float, body_size: float) -> list[tuple[str, float, str]]:
    name_size = body_size + 2
    physical: list[tuple[str, float, str]] = []
    for index, line in enumerate(lines):
        font = "Helvetica-Bold" if index == 0 else "Helvetica"
        point = name_size if index == 0 else body_size
        physical.extend((font, point, piece) for piece in _wrap(line, font, point, max_width))
    return physical


def _leading(current_size: float, next_size: float) -> float:
    return max(current_size, next_size) + 2


def _block_height(physical: list[tuple[str, float, str]]) -> float:
    if not physical:
        return 0
    height = physical[0][1]
    for index in range(len(physical) - 1):
        height += _leading(physical[index][1], physical[index + 1][1])
    return height


def _draw_label(pdf: canvas.Canvas, rect: LabelRect, lines: list[str]) -> None:
    printable = [_printable(line) for line in lines if _printable(line).strip()]
    pad_x = 10
    pad_y = 5
    max_width = rect.Width - 2 * pad_x
    body_size = 10.0
    physical = _layout(printable, max_width, body_size)
    while body_size > 7 and _block_height(physical) > rect.Height - 2 * pad_y:
        body_size -= 0.5
        physical = _layout(printable, max_width, body_size)
    if not physical:
        return
    text_height = _block_height(physical)
    top_pad = (rect.Height - text_height) / 2
    baseline = rect.Y + rect.Height - top_pad - physical[0][1]
    pdf.saveState()
    clip = pdf.beginPath()
    clip.rect(rect.X + 2, rect.Y + 2, rect.Width - 4, rect.Height - 4)
    pdf.clipPath(clip, stroke=0, fill=0)
    pdf.setFillColorRGB(0, 0, 0)
    for index, (font, size, text) in enumerate(physical):
        pdf.setFont(font, size)
        pdf.drawString(rect.X + pad_x, baseline, text)
        if index + 1 < len(physical):
            baseline -= _leading(size, physical[index + 1][1])
    pdf.restoreState()
