#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FotoTisk – tisk fotografií ve stylu „Tisk obrázků“ z Windows.
Rozvržení (9×13, 10×15, 13×18, celá stránka, N na stránku, kontaktní list,
peněženka, pasové fotky…), tisk na tiskárnu i do PDF.

Použití:  fototisk [soubory nebo složky…]
"""
import os
import sys
from dataclasses import dataclass

from PyQt6.QtCore import QLockFile, QDir, QThread, Qt, QRectF, QRect, QSizeF, QSize, QMarginsF, QSettings, QUrl, QPointF
from PyQt6.QtGui import (QImage, QImageReader, QPainter, QPen, QColor, QFont, QIcon, QPixmap,
                         QTransform, QPalette, QDesktopServices, QPageSize, QPageLayout,
                         QFontMetricsF, QAction, QKeySequence)
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                             QGridLayout, QLabel, QComboBox, QPushButton, QListWidget,
                             QListWidgetItem, QCheckBox, QSpinBox, QDoubleSpinBox, QGroupBox,
                             QFileDialog, QMessageBox, QProgressDialog, QSplitter, QStyleFactory,
                             QAbstractItemView, QSizePolicy)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtPrintSupport import QPrinter, QPrinterInfo, QPrintDialog

APP_NAME = "FotoTisk"
VERSION = "1.2.0"
PDF_ID = "__pdf__"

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


# ---------------------------------------------------------------- náhled
class PreviewWidget(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setMinimumSize(320, 360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(CURRENT["_preview"]))
        w = self.win
        pw, ph = w.paper_mm()
        pad = 24
        scale = min((self.width() - 2 * pad) / pw, (self.height() - 2 * pad) / ph)
        if scale <= 0:
            return
        W, H = pw * scale, ph * scale
        ox, oy = (self.width() - W) / 2, (self.height() - H) / 2
        p.fillRect(QRectF(ox + 4, oy + 4, W, H), QColor(0, 0, 0, 90))
        p.fillRect(QRectF(ox, oy, W, H), Qt.GlobalColor.white)
        s = w.settings()
        cells, cap = compute_cells(pw, ph, s)
        pages = w.pages()
        p.setPen(QColor(120, 120, 120))
        if not cells:
            p.drawText(QRectF(ox, oy, W, H), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                       "Fotka se na zvolený papír nevejde.\nZmenšete okraje nebo zvolte větší papír.")
            return
        if not pages:
            # prázdné rámečky
            pen = QPen(QColor(200, 200, 200)); pen.setStyle(Qt.PenStyle.DashLine); p.setPen(pen)
            for c in cells:
                p.drawRect(QRectF(ox + c.x() * scale, oy + c.y() * scale, c.width() * scale, c.height() * scale))
            p.setPen(QColor(120, 120, 120))
            p.drawText(QRectF(ox, oy, W, H), Qt.AlignmentFlag.AlignCenter,
                       "Přidejte fotky\n(přetažením nebo tlačítkem Přidat)")
            return
        idx = min(w.page_index, len(pages) - 1)
        p.setClipRect(QRectF(ox, oy, W, H))
        render_page(p, pages[idx], cells, cap, s, scale, ox, oy, w.preview_cache.get)


# ---------------------------------------------------------------- hlavní okno
class MainWindow(QMainWindow):
    def __init__(self, files):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} – Tisk fotografií")
        self.resize(1250, 780)
        self.setAcceptDrops(True)
        self.cfg = QSettings("MarekChromy", APP_NAME)
        self.preview_cache = ImageCache(max_side=1000)
        self.thumb_cache = {}
        self.page_index = 0
        self.printer_objs = {}
        self._loading = True
        self.exts = image_extensions()

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        split = QSplitter()
        root.addWidget(split)

        # --- levý panel: fotky
        left = QWidget(); lv = QVBoxLayout(left); lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(QLabel("<b>Fotky</b>"))
        self.photo_list = QListWidget()
        self.photo_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.photo_list.setIconSize(QSize(96, 96))
        self.photo_list.setGridSize(QSize(118, 128))
        self.photo_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.photo_list.setMovement(QListWidget.Movement.Snap)
        self.photo_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.photo_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.photo_list.setWordWrap(True)
        self.photo_list.itemChanged.connect(self.refresh)
        self.photo_list.model().rowsMoved.connect(self.refresh)
        lv.addWidget(self.photo_list)
        bl = QGridLayout()
        b_add = QPushButton("Přidat…"); b_add.clicked.connect(self.add_dialog)
        b_rem = QPushButton("Odebrat"); b_rem.clicked.connect(self.remove_selected)
        b_all = QPushButton("Vybrat vše"); b_all.clicked.connect(lambda: self.check_all(True))
        b_none = QPushButton("Zrušit výběr"); b_none.clicked.connect(lambda: self.check_all(False))
        bl.addWidget(b_add, 0, 0); bl.addWidget(b_rem, 0, 1)
        bl.addWidget(b_all, 1, 0); bl.addWidget(b_none, 1, 1)
        lv.addLayout(bl)
        split.addWidget(left)

        # --- střed: náhled
        mid = QWidget(); mv = QVBoxLayout(mid); mv.setContentsMargins(0, 0, 0, 0)
        self.preview = PreviewWidget(self)
        mv.addWidget(self.preview, 1)
        nav = QHBoxLayout()
        self.b_prev = QPushButton("◀"); self.b_prev.setFixedWidth(44); self.b_prev.clicked.connect(lambda: self.goto(-1))
        self.b_next = QPushButton("▶"); self.b_next.setFixedWidth(44); self.b_next.clicked.connect(lambda: self.goto(1))
        self.page_lbl = QLabel(); self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addStretch(); nav.addWidget(self.b_prev); nav.addWidget(self.page_lbl); nav.addWidget(self.b_next); nav.addStretch()
        mv.addLayout(nav)
        self.summary = QLabel(); self.summary.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary.setObjectName("summary")
        mv.addWidget(self.summary)
        split.addWidget(mid)

        # --- pravý panel: nastavení
        right = QWidget(); rv = QVBoxLayout(right); rv.setContentsMargins(0, 0, 0, 0)
        gp = QGroupBox("Tiskárna a papír"); gl = QGridLayout(gp)
        self.printer_cb = QComboBox()
        self.printer_cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.printer_cb.setMinimumWidth(170)
        self.printer_cb.addItem("📄  Uložit jako PDF", PDF_ID)
        for name in QPrinterInfo.availablePrinterNames():
            self.printer_cb.addItem("🖨  " + name, name)
        b_props = QPushButton("Vlastnosti…"); b_props.clicked.connect(self.printer_properties)
        gl.addWidget(QLabel("Tiskárna:"), 0, 0); gl.addWidget(self.printer_cb, 0, 1); gl.addWidget(b_props, 0, 2)
        self.paper_cb = QComboBox()
        for name, _ in PAPERS:
            self.paper_cb.addItem(name)
        gl.addWidget(QLabel("Papír:"), 1, 0); gl.addWidget(self.paper_cb, 1, 1, 1, 2)
        self.orient_cb = QComboBox(); self.orient_cb.addItems(["Na výšku", "Na šířku"])
        gl.addWidget(QLabel("Orientace:"), 2, 0); gl.addWidget(self.orient_cb, 2, 1, 1, 2)
        self.dpi_cb = QComboBox()
        for d in (150, 300, 600):
            self.dpi_cb.addItem(f"{d} DPI" + ("  (doporučeno)" if d == 300 else ""), d)
        gl.addWidget(QLabel("Kvalita:"), 3, 0); gl.addWidget(self.dpi_cb, 3, 1, 1, 2)
        rv.addWidget(gp)

        gl2 = QGroupBox("Rozvržení"); ll = QVBoxLayout(gl2)
        self.layout_list = QListWidget()
        self.layout_list.setIconSize(QSize(44, 56))
        self.layout_list.setSpacing(2)
        for lid, label, *_ in LAYOUTS:
            it = QListWidgetItem(label); it.setData(Qt.ItemDataRole.UserRole, lid)
            self.layout_list.addItem(it)
        ll.addWidget(self.layout_list)
        cw = QHBoxLayout()
        self.cw_sp = QDoubleSpinBox(); self.cw_sp.setRange(10, 1000); self.cw_sp.setSuffix(" mm"); self.cw_sp.setDecimals(0)
        self.ch_sp = QDoubleSpinBox(); self.ch_sp.setRange(10, 1000); self.ch_sp.setSuffix(" mm"); self.ch_sp.setDecimals(0)
        cw.addWidget(QLabel("Vlastní:")); cw.addWidget(self.cw_sp); cw.addWidget(QLabel("×")); cw.addWidget(self.ch_sp)
        ll.addLayout(cw)
        rv.addWidget(gl2, 1)

        go = QGroupBox("Možnosti"); ol = QGridLayout(go)
        self.copies_sp = QSpinBox(); self.copies_sp.setRange(1, 999)
        ol.addWidget(QLabel("Kopií každé fotky:"), 0, 0); ol.addWidget(self.copies_sp, 0, 1)
        self.margin_sp = QDoubleSpinBox(); self.margin_sp.setRange(0, 50); self.margin_sp.setSuffix(" mm"); self.margin_sp.setDecimals(1)
        ol.addWidget(QLabel("Okraje:"), 1, 0); ol.addWidget(self.margin_sp, 1, 1)
        self.gap_sp = QDoubleSpinBox(); self.gap_sp.setRange(0, 50); self.gap_sp.setSuffix(" mm"); self.gap_sp.setDecimals(1)
        ol.addWidget(QLabel("Mezera mezi fotkami:"), 2, 0); ol.addWidget(self.gap_sp, 2, 1)
        self.fill_chk = QCheckBox("Přizpůsobit obrázek rámečku (oříznout)")
        self.rot_chk = QCheckBox("Automaticky otáčet fotky")
        self.cap_chk = QCheckBox("Popisky (název souboru)")
        self.cut_chk = QCheckBox("Vodítka pro stříhání")
        self.rep_chk = QCheckBox("Vyplnit stránku jednou fotkou")
        self.open_chk = QCheckBox("Otevřít PDF po uložení")
        for i, c in enumerate((self.fill_chk, self.rot_chk, self.cap_chk, self.cut_chk, self.rep_chk, self.open_chk)):
            ol.addWidget(c, 3 + i, 0, 1, 2)
        rv.addWidget(go)

        btns = QHBoxLayout()
        self.print_btn = QPushButton("Tisk"); self.print_btn.setDefault(True)
        self.print_btn.setMinimumHeight(36)
        self.print_btn.setObjectName("printBtn")
        self.print_btn.clicked.connect(self.do_print)
        b_close = QPushButton("Zavřít"); b_close.setMinimumHeight(36); b_close.clicked.connect(self.close)
        self.theme_cb = QComboBox()
        for key, label in THEME_NAMES:
            self.theme_cb.addItem(label, key)
        i = self.theme_cb.findData(self.cfg.value("theme", "system"))
        self.theme_cb.setCurrentIndex(max(0, i))
        self.theme_cb.currentIndexChanged.connect(self.on_theme_change)
        btns.addWidget(QLabel("Vzhled:")); btns.addWidget(self.theme_cb)
        btns.addStretch(); btns.addWidget(self.print_btn); btns.addWidget(b_close)
        rv.addLayout(btns)
        split.addWidget(right)
        split.setSizes([260, 640, 350])
        split.setStretchFactor(1, 1)

        self.addAction(QAction(self, shortcut=QKeySequence.StandardKey.Print, triggered=self.do_print))
        self.addAction(QAction(self, shortcut=QKeySequence("PgDown"), triggered=lambda: self.goto(1)))
        self.addAction(QAction(self, shortcut=QKeySequence("PgUp"), triggered=lambda: self.goto(-1)))

        self.load_settings()
        for w in (self.printer_cb, self.paper_cb, self.orient_cb, self.dpi_cb):
            w.currentIndexChanged.connect(self.on_paper_change)
        self.layout_list.currentRowChanged.connect(self.on_layout_change)
        for w in (self.cw_sp, self.ch_sp, self.margin_sp, self.gap_sp):
            w.valueChanged.connect(self.on_paper_change)
        self.copies_sp.valueChanged.connect(self.refresh)
        for c in (self.fill_chk, self.rot_chk, self.cap_chk, self.cut_chk, self.rep_chk):
            c.toggled.connect(self.refresh)
        self._loading = False

        self.add_paths(files)
        self.on_paper_change()

    # ------------------------------------------------ nastavení
    def load_settings(self):
        c = self.cfg
        prn = c.value("printer", QPrinterInfo.defaultPrinterName() or PDF_ID)
        i = self.printer_cb.findData(prn)
        if i < 0:
            i = self.printer_cb.findData(QPrinterInfo.defaultPrinterName())
        self.printer_cb.setCurrentIndex(max(0, i))
        self.paper_cb.setCurrentIndex(int(c.value("paper", 0)))
        self.orient_cb.setCurrentIndex(int(c.value("orient", 0)))
        self.dpi_cb.setCurrentIndex(max(0, self.dpi_cb.findData(int(c.value("dpi", 300)))))
        lid = c.value("layout", "full")
        for r in range(self.layout_list.count()):
            if self.layout_list.item(r).data(Qt.ItemDataRole.UserRole) == lid:
                self.layout_list.setCurrentRow(r)
        if self.layout_list.currentRow() < 0:
            self.layout_list.setCurrentRow(0)
        self.cw_sp.setValue(float(c.value("custom_w", 100)))
        self.ch_sp.setValue(float(c.value("custom_h", 150)))
        self.margin_sp.setValue(float(c.value("margin", 5)))
        self.gap_sp.setValue(float(c.value("gap", 3)))
        b = lambda k, d: str(c.value(k, d)).lower() in ("true", "1")
        self.fill_chk.setChecked(b("fill", True))
        self.rot_chk.setChecked(b("autorotate", True))
        self.cap_chk.setChecked(b("captions", False))
        self.cut_chk.setChecked(b("cutlines", False))
        self.rep_chk.setChecked(False)
        self.open_chk.setChecked(b("openpdf", True))
        self.update_custom_enabled()

    def save_settings(self):
        c = self.cfg
        c.setValue("printer", self.printer_cb.currentData())
        c.setValue("paper", self.paper_cb.currentIndex())
        c.setValue("orient", self.orient_cb.currentIndex())
        c.setValue("dpi", self.dpi_cb.currentData())
        c.setValue("layout", self.current_layout())
        c.setValue("custom_w", self.cw_sp.value()); c.setValue("custom_h", self.ch_sp.value())
        c.setValue("margin", self.margin_sp.value()); c.setValue("gap", self.gap_sp.value())
        c.setValue("fill", self.fill_chk.isChecked()); c.setValue("autorotate", self.rot_chk.isChecked())
        c.setValue("captions", self.cap_chk.isChecked()); c.setValue("cutlines", self.cut_chk.isChecked())
        c.setValue("openpdf", self.open_chk.isChecked())

    def on_theme_change(self):
        key = self.theme_cb.currentData()
        self.cfg.setValue("theme", key)
        apply_theme(QApplication.instance(), key)
        self.preview.update()

    def closeEvent(self, e):
        self.save_settings()
        super().closeEvent(e)

    def current_layout(self):
        it = self.layout_list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else "full"

    def settings(self):
        return Settings(layout=self.current_layout(), custom_w=self.cw_sp.value(), custom_h=self.ch_sp.value(),
                        margin=self.margin_sp.value(), gap=self.gap_sp.value(), fill=self.fill_chk.isChecked(),
                        autorotate=self.rot_chk.isChecked(), captions=self.cap_chk.isChecked(),
                        cutlines=self.cut_chk.isChecked(), repeat=self.rep_chk.isChecked(),
                        copies=self.copies_sp.value())

    def page_size(self):
        return PAPERS[max(0, self.paper_cb.currentIndex())][1]()

    def landscape(self):
        return self.orient_cb.currentIndex() == 1

    def paper_mm(self):
        sz = self.page_size().size(QPageSize.Unit.Millimeter)
        w, h = sz.width(), sz.height()
        if w > h:
            w, h = h, w
        return (h, w) if self.landscape() else (w, h)

    def photos(self):
        out = []
        for r in range(self.photo_list.count()):
            it = self.photo_list.item(r)
            if it.checkState() == Qt.CheckState.Checked:
                out.append(it.data(Qt.ItemDataRole.UserRole))
        return out

    def pages(self):
        pw, ph = self.paper_mm()
        cells, _ = compute_cells(pw, ph, self.settings())
        return build_pages(self.photos(), len(cells), self.settings())

    # ------------------------------------------------ fotky
    def add_paths(self, paths):
        existing = {self.photo_list.item(r).data(Qt.ItemDataRole.UserRole) for r in range(self.photo_list.count())}
        files = []
        for p in paths:
            p = os.path.abspath(os.path.expanduser(p))
            if os.path.isdir(p):
                for n in sorted(os.listdir(p), key=str.lower):
                    fp = os.path.join(p, n)
                    if os.path.isfile(fp) and os.path.splitext(n)[1].lower() in self.exts:
                        files.append(fp)
            elif os.path.isfile(p):
                files.append(p)
        self.photo_list.blockSignals(True)
        bad = []
        for f in files:
            if f in existing:
                continue
            thumb = read_image(f, 200)
            if thumb is None:
                bad.append(os.path.basename(f))
                continue
            existing.add(f)
            pm = QPixmap.fromImage(thumb).scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatio,
                                                 Qt.TransformationMode.SmoothTransformation)
            it = QListWidgetItem(QIcon(pm), os.path.basename(f))
            it.setData(Qt.ItemDataRole.UserRole, f)
            it.setToolTip(f)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked)
            self.photo_list.addItem(it)
        self.photo_list.blockSignals(False)
        if bad:
            QMessageBox.warning(self, APP_NAME, "Tyto soubory nelze otevřít jako obrázek:\n\n" + "\n".join(bad[:20]))
        self.refresh()

    def add_dialog(self):
        pat = " ".join("*" + e for e in sorted(self.exts))
        files, _ = QFileDialog.getOpenFileNames(self, "Přidat fotky", self.cfg.value("lastdir", os.path.expanduser("~")),
                                                f"Obrázky ({pat});;Všechny soubory (*)")
        if files:
            self.cfg.setValue("lastdir", os.path.dirname(files[0]))
            self.add_paths(files)

    def remove_selected(self):
        for it in self.photo_list.selectedItems():
            self.photo_list.takeItem(self.photo_list.row(it))
        self.refresh()

    def check_all(self, on):
        self.photo_list.blockSignals(True)
        for r in range(self.photo_list.count()):
            self.photo_list.item(r).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.photo_list.blockSignals(False)
        self.refresh()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add_paths([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    # ------------------------------------------------ reakce na změny
    def update_custom_enabled(self):
        on = self.current_layout() == "custom"
        self.cw_sp.setEnabled(on); self.ch_sp.setEnabled(on)

    def on_layout_change(self):
        if self._loading:
            return
        lay = LAYOUT_BY_ID.get(self.current_layout())
        if lay:
            self.cap_chk.blockSignals(True)
            self.cap_chk.setChecked(lay[4])
            self.cap_chk.blockSignals(False)
        self.update_custom_enabled()
        self.page_index = 0
        self.refresh()

    def on_paper_change(self):
        if self._loading:
            return
        self.update_layout_icons()
        self.refresh()

    def update_layout_icons(self):
        pw, ph = self.paper_mm()
        base = self.settings()
        for r in range(self.layout_list.count()):
            it = self.layout_list.item(r)
            lid = it.data(Qt.ItemDataRole.UserRole)
            lay = LAYOUT_BY_ID[lid]
            s = Settings(**{**base.__dict__, "layout": lid, "captions": False})
            cells, _ = compute_cells(pw, ph, s)
            it.setIcon(self.layout_icon(pw, ph, cells))
            label = lay[1]
            if lay[2] == "size":
                label += f"   ×{len(cells)}" if cells else "   (nevejde se)"
            it.setText(label)

    @staticmethod
    def layout_icon(pw, ph, cells):
        W, H = 44, 56
        pm = QPixmap(W, H); pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = min((W - 4) / pw, (H - 4) / ph)
        w, h = pw * k, ph * k
        ox, oy = (W - w) / 2, (H - h) / 2
        p.setPen(QColor(90, 90, 90)); p.setBrush(QColor(245, 245, 245))
        p.drawRect(QRectF(ox, oy, w, h))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(80, 140, 230))
        for c in cells:
            p.drawRect(QRectF(ox + c.x() * k, oy + c.y() * k, max(1, c.width() * k), max(1, c.height() * k)))
        p.end()
        return QIcon(pm)

    def refresh(self, *_):
        if self._loading:
            return
        pages = self.pages()
        n = len(pages)
        self.page_index = max(0, min(self.page_index, n - 1))
        self.page_lbl.setText(f"Stránka {self.page_index + 1} z {n}" if n else "Žádná stránka")
        self.b_prev.setEnabled(self.page_index > 0)
        self.b_next.setEnabled(self.page_index < n - 1)
        pw, ph = self.paper_mm()
        cells, _ = compute_cells(pw, ph, self.settings())
        nph = len(self.photos())
        self.summary.setText(f"{nph} fotek · {len(cells)} na stránku · {n} "
                             + ("stránka" if n == 1 else "stránky" if 2 <= n <= 4 else "stránek"))
        self.print_btn.setEnabled(n > 0)
        self.print_btn.setText("Uložit PDF" if self.printer_cb.currentData() == PDF_ID else "Tisk")
        self.preview.update()

    def goto(self, d):
        self.page_index += d
        self.refresh()

    # ------------------------------------------------ tisk
    def printer_for(self, name):
        if name not in self.printer_objs:
            pr = QPrinter(QPrinterInfo.printerInfo(name), QPrinter.PrinterMode.HighResolution)
            self.printer_objs[name] = pr
        return self.printer_objs[name]

    def apply_page(self, pr):
        layout = QPageLayout(self.page_size(),
                             QPageLayout.Orientation.Landscape if self.landscape() else QPageLayout.Orientation.Portrait,
                             QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
        layout.setMode(QPageLayout.Mode.FullPageMode)
        pr.setFullPage(True)
        pr.setPageLayout(layout)

    def printer_properties(self):
        name = self.printer_cb.currentData()
        if name == PDF_ID:
            QMessageBox.information(self, APP_NAME, "Pro uložení do PDF nejsou žádné vlastnosti tiskárny.\n"
                                    "Kvalitu nastavíte volbou Kvalita (DPI).")
            return
        pr = self.printer_for(name)
        self.apply_page(pr)
        dlg = QPrintDialog(pr, self)
        dlg.setWindowTitle(f"Vlastnosti – {name}")
        dlg.setOption(QPrintDialog.PrintDialogOption.PrintToFile, False)
        dlg.setOption(QPrintDialog.PrintDialogOption.PrintPageRange, False)
        dlg.setOption(QPrintDialog.PrintDialogOption.PrintSelection, False)
        if dlg.exec():
            nm = pr.printerName()
            if nm and nm != name:
                self.printer_objs[nm] = pr
                i = self.printer_cb.findData(nm)
                if i >= 0:
                    self.printer_cb.setCurrentIndex(i)
            self.orient_cb.setCurrentIndex(1 if pr.pageLayout().orientation() == QPageLayout.Orientation.Landscape else 0)

    def do_print(self):
        pages = self.pages()
        if not pages:
            return
        dpi = int(self.dpi_cb.currentData())
        name = self.printer_cb.currentData()
        pdf_path = None
        if name == PDF_ID:
            start = self.cfg.value("pdfdir", os.path.join(os.path.expanduser("~"), "Fotky.pdf"))
            if os.path.isdir(start):
                start = os.path.join(start, "Fotky.pdf")
            pdf_path, _ = QFileDialog.getSaveFileName(self, "Uložit jako PDF", start, "PDF (*.pdf)")
            if not pdf_path:
                return
            if not pdf_path.lower().endswith(".pdf"):
                pdf_path += ".pdf"
            self.cfg.setValue("pdfdir", os.path.dirname(pdf_path))
            pr = QPrinter(QPrinter.PrinterMode.HighResolution)
            pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            pr.setOutputFileName(pdf_path)
            pr.setResolution(dpi)
            pr.setCreator(APP_NAME)
            pr.setDocName(os.path.splitext(os.path.basename(pdf_path))[0])
        else:
            pr = self.printer_for(name)
            pr.setOutputFormat(QPrinter.OutputFormat.NativeFormat)
            pr.setDocName(f"{APP_NAME} – {len(pages)} str.")
        self.apply_page(pr)

        s = self.settings()
        pw, ph = self.paper_mm()
        cells, cap = compute_cells(pw, ph, s)
        scale = pr.resolution() / 25.4
        max_ppm = dpi / 25.4
        cache = ImageCache(max_side=None, limit=2)

        prog = QProgressDialog("Připravuji tisk…", "Zrušit", 0, len(pages), self)
        prog.setWindowTitle(APP_NAME)
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        painter = QPainter()
        if not painter.begin(pr):
            QMessageBox.critical(self, APP_NAME, "Nepodařilo se spustit tisk (tiskárna nebo soubor není dostupný).")
            return
        cancelled = False
        try:
            for i, page in enumerate(pages):
                prog.setValue(i)
                prog.setLabelText(f"Stránka {i + 1} z {len(pages)}…")
                QApplication.processEvents()
                if prog.wasCanceled():
                    cancelled = True
                    break
                if i:
                    pr.newPage()
                render_page(painter, page, cells, cap, s, scale, 0, 0, cache.get, max_ppm)
        finally:
            painter.end()
            prog.setValue(len(pages))
        self.save_settings()
        if cancelled:
            if pr.outputFormat() != QPrinter.OutputFormat.PdfFormat:
                pr.abort()
            return
        if pdf_path:
            if self.open_chk.isChecked():
                QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))
            else:
                QMessageBox.information(self, APP_NAME, f"PDF uloženo:\n{pdf_path}")
        else:
            self.statusBar().showMessage(f"Odesláno na tiskárnu {name}: {len(pages)} str.", 8000)


# ---------------------------------------------------------------- motivy
THEMES = {
    "dark": {
        "Window": "#23272e", "WindowText": "#e6e6e6", "Base": "#1b1e23", "AlternateBase": "#2a2f37",
        "ToolTipBase": "#2a2f37", "ToolTipText": "#e6e6e6", "Text": "#e6e6e6", "Button": "#2d323b",
        "ButtonText": "#e6e6e6", "Highlight": "#2f6fde", "HighlightedText": "#ffffff",
        "Link": "#5aa0ff", "PlaceholderText": "#7d8590", "Mid": "#3a3f47", "Dark": "#15171b",
        "Light": "#3a404a", "Midlight": "#323843",
        "_disabled": "#6b717a", "_preview": "#15181c", "_btn_off": "#3a3f47", "_btn_off_text": "#888888",
    },
    # světlý režim v barvě mušle (seashell) – teplý, ne jasně bílý
    "light": {
        "Window": "#f7ebe1", "WindowText": "#3b2f28", "Base": "#fdf3ec", "AlternateBase": "#f3e4d8",
        "ToolTipBase": "#fff5ee", "ToolTipText": "#3b2f28", "Text": "#3b2f28", "Button": "#efdfd2",
        "ButtonText": "#3b2f28", "Highlight": "#2f6fde", "HighlightedText": "#ffffff",
        "Link": "#2a62c9", "PlaceholderText": "#9a887b", "Mid": "#d9c6b7", "Dark": "#c4ad9c",
        "Light": "#fff8f3", "Midlight": "#f6e9df",
        "_disabled": "#ad9d91", "_preview": "#e6d5c7", "_btn_off": "#e2d2c5", "_btn_off_text": "#a8978a",
    },
}
THEME_NAMES = [("system", "Podle systému"), ("dark", "Tmavý"), ("light", "Světlý (mušle)")]
CURRENT = dict(THEMES["dark"])


def system_is_dark():
    try:
        return QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return True


def apply_theme(app, name):
    key = name if name in THEMES else ("dark" if system_is_dark() else "light")
    t = THEMES[key]
    CURRENT.clear(); CURRENT.update(t)
    app.setStyle(QStyleFactory.create("Fusion"))
    p = QPalette()
    for role_name, col in t.items():
        if not role_name.startswith("_"):
            p.setColor(getattr(QPalette.ColorRole, role_name), QColor(col))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(t["_disabled"]))
    app.setPalette(p)
    app.setStyleSheet(
        "QPushButton#printBtn{background:#2f6fde;color:white;font-weight:bold;border-radius:5px;padding:0 22px}"
        "QPushButton#printBtn:hover{background:#3d7cf0}"
        f"QPushButton#printBtn:disabled{{background:{t['_btn_off']};color:{t['_btn_off_text']}}}"
        f"QLabel#summary{{color:{t['PlaceholderText']}}}")


def dark_palette(app):  # zpětná kompatibilita
    apply_theme(app, "dark")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setDesktopFileName("fototisk")
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fototisk.svg")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        app.setWindowIcon(QIcon.fromTheme("document-print"))
    # --- jedna instance: více vybraných souborů z kontextového menu = jedno okno
    files = [os.path.abspath(f) for f in sys.argv[1:]]
    user = (os.environ.get("USER") or os.environ.get("USERNAME") or "u").replace(" ", "_")
    srv_name = f"fototisk-{user}"
    lock = QLockFile(os.path.join(QDir.tempPath(), f"{srv_name}.lock"))
    lock.setStaleLockTime(0)
    primary = lock.tryLock(0)
    if not primary:
        for _ in range(60):                       # až ~6 s čekání na hlavní okno
            sock = QLocalSocket()
            sock.connectToServer(srv_name)
            if sock.waitForConnected(200):
                sock.write("\n".join(files or ["__show__"]).encode("utf-8"))
                sock.flush(); sock.waitForBytesWritten(1000); sock.disconnectFromServer()
                return
            QThread.msleep(100)
    apply_theme(app, QSettings("MarekChromy", APP_NAME).value("theme", "system"))
    w = MainWindow(files)
    server = None
    if primary:
        QLocalServer.removeServer(srv_name)
        server = QLocalServer()
        server.listen(srv_name)

        def on_conn():
            c = server.nextPendingConnection()
            def read():
                data = bytes(c.readAll()).decode("utf-8", "ignore")
                paths = [x for x in data.split("\n") if x and x != "__show__"]
                if paths:
                    w.add_paths(paths)
                w.setWindowState(w.windowState() & ~Qt.WindowState.WindowMinimized)
                w.raise_(); w.activateWindow()
            c.readyRead.connect(read)
        server.newConnection.connect(on_conn)
    w.show()
    rc = app.exec()
    if primary:
        lock.unlock()
    sys.exit(rc)


if __name__ == "__main__":
    main()
