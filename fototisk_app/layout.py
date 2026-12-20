"""Rozvržení stránek, načítání fotek a vykreslení (sdílené náhledem i tiskem)."""
import os
from dataclasses import dataclass

from PyQt6.QtCore import Qt, QRectF, QRect, QSizeF, QSize
from PyQt6.QtGui import QImage, QImageReader, QPainter, QPen, QColor, QFont, QTransform, QPageSize, QFontMetricsF

# ---------------------------------------------------------------- rozvržení
# (id, popisek, druh, parametry, popisky_zapnout)
#  grid  -> (sloupce, řádky) pro stránku na výšku
#  size  -> (šířka_mm, výška_mm) velikost fotky
LAYOUTS = [
    ("full",    "Celá stránka",              "grid", (1, 1), False),
    ("13x18",   "13 × 18 cm",                "size", (130, 180), False),
    ("15x21",   "15 × 21 cm",                "size", (150, 210), False),
    ("20x25",   "20 × 25 cm",                "size", (200, 250), False),
    ("10x15",   "10 × 15 cm",                "size", (100, 150), False),
    ("9x13",    "9 × 13 cm",                 "size", (90, 130), False),
    ("6x9",     "Peněženka 6 × 9 cm",        "size", (60, 90), False),
    ("pas",     "Pasová 3,5 × 4,5 cm",       "size", (35, 45), False),
    ("g2",      "2 na stránku",              "grid", (1, 2), False),
    ("g4",      "4 na stránku",              "grid", (2, 2), False),
    ("g6",      "6 na stránku",              "grid", (2, 3), False),
    ("g9",      "9 na stránku",              "grid", (3, 3), False),
    ("g12",     "12 na stránku",             "grid", (3, 4), False),
    ("g20",     "20 na stránku",             "grid", (4, 5), False),
    ("contact", "Kontaktní list (35)",       "grid", (5, 7), True),
    ("custom",  "Vlastní velikost",          "size", None, False),
]
LAYOUT_BY_ID = {l[0]: l for l in LAYOUTS}


def make_page_size(w, h, name):
    return QPageSize(QSizeF(w, h), QPageSize.Unit.Millimeter, name,
                     QPageSize.SizeMatchPolicy.ExactMatch)


PAPERS = [
    ("A4 (210 × 297 mm)", lambda: QPageSize(QPageSize.PageSizeId.A4)),
    ("A5 (148 × 210 mm)", lambda: QPageSize(QPageSize.PageSizeId.A5)),
    ("A3 (297 × 420 mm)", lambda: QPageSize(QPageSize.PageSizeId.A3)),
    ("Letter (8,5 × 11 in)", lambda: QPageSize(QPageSize.PageSizeId.Letter)),
    ("Fotopapír 10 × 15 cm", lambda: make_page_size(100, 150, "Foto 10x15")),
    ("Fotopapír 13 × 18 cm", lambda: make_page_size(130, 180, "Foto 13x18")),
    ("Fotopapír 9 × 13 cm", lambda: make_page_size(90, 130, "Foto 9x13")),
    ("Fotopapír 15 × 20 cm", lambda: make_page_size(150, 200, "Foto 15x20")),
    ("Fotopapír 20 × 30 cm", lambda: make_page_size(200, 300, "Foto 20x30")),
]


def image_extensions():
    exts = {"." + bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()}
    exts -= {".pdf", ".svg", ".svgz", ".ico", ".cur", ".xpm", ".xbm", ".pbm", ".pgm", ".ppm"}
    exts |= {".jpg", ".jpeg", ".png"}
    return exts


@dataclass
class Settings:
    layout: str = "full"
    custom_w: float = 100.0
    custom_h: float = 150.0
    margin: float = 5.0
    gap: float = 3.0
    fill: bool = True
    autorotate: bool = True
    captions: bool = False
    cutlines: bool = False
    repeat: bool = False
    copies: int = 1


# ---------------------------------------------------------------- výpočet buněk
def compute_cells(paper_w, paper_h, s: Settings):
    """Vrátí (seznam QRectF v mm, výška popisku v mm)."""
    lay = LAYOUT_BY_ID.get(s.layout, LAYOUTS[0])
    kind, params = lay[2], lay[3]
    m, g = max(0.0, s.margin), max(0.0, s.gap)
    aw, ah = paper_w - 2 * m, paper_h - 2 * m
    cap = 0.0
    if s.captions:
        cap = 6.0 if kind == "size" and params and min(params) >= 80 else 4.5
    cells = []
    if aw <= 1 or ah <= 1:
        return cells, cap

    if kind == "grid":
        cols, rows = params
        if paper_w > paper_h and cols != rows:
            cols, rows = rows, cols
        if cols * rows == 1:
            g = 0.0
        cw = (aw - (cols - 1) * g) / cols
        ch = (ah - (rows - 1) * g) / rows
        if cw <= 1 or ch <= 1:
            return [], cap
        for r in range(rows):
            for c in range(cols):
                cells.append(QRectF(m + c * (cw + g), m + r * (ch + g), cw, ch))
        return cells, cap

    # pevná velikost fotky
    w, h = (s.custom_w, s.custom_h) if params is None else params
    best = None
    for cw, ch in ((w, h), (h, w)):
        chh = ch + cap
        cols = int((aw + g + 1e-6) // (cw + g))
        rows = int((ah + g + 1e-6) // (chh + g))
        n = cols * rows
        if n > 0 and (best is None or n > best[0]):
            best = (n, cols, rows, cw, chh)
    if not best:
        return [], cap
    n, cols, rows, cw, chh = best
    tw = cols * cw + (cols - 1) * g
    th = rows * chh + (rows - 1) * g
    x0 = m + (aw - tw) / 2
    y0 = m + (ah - th) / 2
    for r in range(rows):
        for c in range(cols):
            cells.append(QRectF(x0 + c * (cw + g), y0 + r * (chh + g), cw, chh))
    return cells, cap


def build_pages(photos, n_cells, s: Settings):
    if n_cells <= 0 or not photos:
        return []
    pages = []
    if s.repeat:
        for p in photos:
            for _ in range(max(1, s.copies)):
                pages.append([p] * n_cells)
    else:
        seq = [p for p in photos for _ in range(max(1, s.copies))]
        for i in range(0, len(seq), n_cells):
            pages.append(seq[i:i + n_cells])
    return pages


# ---------------------------------------------------------------- načítání obrázků
def read_image(path, max_side=None):
    r = QImageReader(path)
    r.setAutoTransform(True)
    if max_side:
        sz = r.size()
        if sz.isValid() and max(sz.width(), sz.height()) > max_side:
            k = max_side / max(sz.width(), sz.height())
            r.setScaledSize(QSize(max(1, int(sz.width() * k)), max(1, int(sz.height() * k))))
    img = r.read()
    if img.isNull():
        return None
    if img.format() not in (QImage.Format.Format_RGB32, QImage.Format.Format_ARGB32):
        img = img.convertToFormat(QImage.Format.Format_RGB32 if not img.hasAlphaChannel()
                                  else QImage.Format.Format_ARGB32)
    return img


class ImageCache:
    def __init__(self, max_side=None, limit=400):
        self.max_side, self.limit, self.d = max_side, limit, {}

    def get(self, path):
        if path in self.d:
            img = self.d.pop(path)
            self.d[path] = img
            return img
        img = read_image(path, self.max_side)
        self.d[path] = img
        while len(self.d) > self.limit:
            self.d.pop(next(iter(self.d)))
        return img


# ---------------------------------------------------------------- vykreslení stránky
def draw_photo(p: QPainter, img: QImage, rect: QRectF, s: Settings, scale, max_ppm=None):
    if img is None or img.isNull() or rect.width() < 1 or rect.height() < 1:
        return
    iw, ih = img.width(), img.height()
    rot = (s.autorotate and iw != ih and abs(rect.width() - rect.height()) > 0.5
           and (iw > ih) != (rect.width() > rect.height()))
    ra = rect.width() / rect.height()
    if rot:
        ra = 1 / ra
    if s.fill:
        ia = iw / ih
        if ia > ra:
            w = max(1, int(round(ih * ra)))
            crop = QRect((iw - w) // 2, 0, w, ih)
        else:
            h = max(1, int(round(iw / ra)))
            crop = QRect(0, (ih - h) // 2, iw, h)
        target = QRectF(rect)
    else:
        crop = QRect(0, 0, iw, ih)
        pa = iw / ih
        if rot:
            pa = 1 / pa
        if pa > rect.width() / rect.height():
            tw, th = rect.width(), rect.width() / pa
        else:
            tw, th = rect.height() * pa, rect.height()
        target = QRectF(rect.x() + (rect.width() - tw) / 2, rect.y() + (rect.height() - th) / 2, tw, th)

    part = img.copy(crop) if crop != img.rect() else img
    if max_ppm:
        tw_mm = (target.height() if rot else target.width()) / scale
        th_mm = (target.width() if rot else target.height()) / scale
        want_w, want_h = int(tw_mm * max_ppm), int(th_mm * max_ppm)
        if part.width() > want_w * 1.05 and want_w > 0 and want_h > 0:
            part = part.scaled(want_w, want_h, Qt.AspectRatioMode.IgnoreAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
    if rot:
        part = part.transformed(QTransform().rotate(90), Qt.TransformationMode.SmoothTransformation)
    p.drawImage(target, part)


def render_page(p: QPainter, page, cells, cap, s: Settings, scale, ox, oy, get_image, max_ppm=None):
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    for i, cell in enumerate(cells):
        if i >= len(page):
            break
        path = page[i]
        r = QRectF(ox + cell.x() * scale, oy + cell.y() * scale, cell.width() * scale, cell.height() * scale)
        photo_r = QRectF(r.x(), r.y(), r.width(), r.height() - cap * scale)
        draw_photo(p, get_image(path), photo_r, s, scale, max_ppm)
        if cap > 0:
            f = QFont()
            f.setPixelSize(max(1, int(cap * 0.5 * scale)))
            p.setFont(f)
            p.setPen(QColor(40, 40, 40))
            tr = QRectF(r.x(), r.bottom() - cap * scale, r.width(), cap * scale)
            name = QFontMetricsF(f).elidedText(os.path.basename(path), Qt.TextElideMode.ElideMiddle, tr.width())
            p.drawText(tr, Qt.AlignmentFlag.AlignCenter, name)
        if s.cutlines:
            pen = QPen(QColor(150, 150, 150))
            pen.setWidthF(max(1.0, 0.15 * scale))
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(r)


