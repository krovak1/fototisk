"""Hlavní okno FotoTisku – vzhled jako Strážce a Čistič."""
import os
import sys

from PyQt6.QtCore import Qt, QRectF, QSize, QSettings, QUrl, QTimer, QMarginsF, QLockFile, QDir, QThread
from PyQt6.QtGui import (QPainter, QPen, QColor, QIcon, QPixmap, QDesktopServices, QPageLayout,
                         QPageSize, QShortcut, QKeySequence)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtPrintSupport import QPrinter, QPrinterInfo, QPrintDialog
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel,
                             QComboBox, QPushButton, QListWidget, QListWidgetItem, QCheckBox, QSpinBox,
                             QDoubleSpinBox, QFileDialog, QMessageBox, QProgressDialog, QSplitter, QFrame,
                             QStackedWidget, QScrollArea, QAbstractItemView, QSizePolicy, QLineEdit)

from . import theme, integration, winutil
from .config import APP_NAME, VERSION, ORG, URL
from .layout import (LAYOUTS, LAYOUT_BY_ID, PAPERS, Settings, compute_cells, build_pages, read_image,
                     ImageCache, render_page, image_extensions)
from .theme import T, icon

PDF_ID = "__pdf__"


# ------------------------------------------------------------------ pomocníci
def card(layout=None, obj="Card"):
    f = QFrame()
    f.setObjectName(obj)
    if layout is not None:
        f.setLayout(layout)
    return f


def label(text, obj=None, wrap=False):
    l = QLabel(text)
    if obj:
        l.setObjectName(obj)
    l.setWordWrap(wrap)
    return l


def card_header(title, ic):
    h = QHBoxLayout()
    h.setSpacing(8)
    ico = QLabel()
    ico.setProperty("icon", ic)
    ico.setObjectName("CardIcon")
    h.addWidget(ico)
    h.addWidget(label(title, "H3"))
    h.addStretch()
    return h


def czech_pages(n):
    return "stránka" if n == 1 else "stránky" if 2 <= n <= 4 else "stránek"


def czech_photos(n):
    return "fotka" if n == 1 else "fotky" if 2 <= n <= 4 else "fotek"


class Toast(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.hide()
        self._t = QTimer(self)
        self._t.setSingleShot(True)
        self._t.timeout.connect(self.hide)

    def show_text(self, text, ms=4500):
        self.setText(text)
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._t.start(ms)

    def reposition(self):
        p = self.parentWidget()
        if p is not None:
            self.move(p.width() - self.width() - 28, p.height() - self.height() - 28)


# ------------------------------------------------------------------ náhled stránky
class PreviewWidget(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setMinimumSize(300, 340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _):
        pg = self.page
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pw, ph = pg.paper_mm()
        pad = 26
        scale = min((self.width() - 2 * pad) / pw, (self.height() - 2 * pad) / ph)
        if scale <= 0:
            return
        W, H = pw * scale, ph * scale
        ox, oy = (self.width() - W) / 2, (self.height() - H) / 2
        for i, a in enumerate((26, 18, 10)):           # měkký stín
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, a))
            d = 6 - i * 2
            p.drawRoundedRect(QRectF(ox - d / 2 + 2, oy - d / 2 + 5, W + d, H + d), 4, 4)
        p.setBrush(Qt.GlobalColor.white)
        p.drawRoundedRect(QRectF(ox, oy, W, H), 2, 2)
        s = pg.settings()
        cells, cap = compute_cells(pw, ph, s)
        pages = pg.pages()
        p.setPen(QColor("#7a8290"))
        if not cells:
            p.drawText(QRectF(ox + 10, oy, W - 20, H), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                       "Fotka se na zvolený papír nevejde.\nZmenšete okraje nebo zvolte větší papír.")
            return
        if not pages:
            pen = QPen(QColor("#c9ced6"))
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(QColor("#f3f4f6"))
            for c in cells:
                p.drawRoundedRect(QRectF(ox + c.x() * scale, oy + c.y() * scale, c.width() * scale, c.height() * scale), 3, 3)
            p.setPen(QColor("#6b7280"))
            p.drawText(QRectF(ox + 10, oy, W - 20, H), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                       "Přetáhněte sem fotky\nnebo klikněte na „Přidat fotky“")
            return
        idx = min(pg.page_index, len(pages) - 1)
        p.setClipRect(QRectF(ox, oy, W, H))
        render_page(p, pages[idx], cells, cap, s, scale, ox, oy, pg.preview_cache.get)


# ------------------------------------------------------------------ stránka Tisk
class PrintPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.cfg = win.cfg
        self.preview_cache = ImageCache(max_side=1000)
        self.page_index = 0
        self.printer_objs = {}
        self._loading = True
        self.exts = image_extensions()

        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(16)

        # hlavička
        top = QHBoxLayout()
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        tcol.addWidget(label("Tisk fotografií", "H1"))
        self.summary = label("", "Muted")
        tcol.addWidget(self.summary)
        top.addLayout(tcol)
        top.addStretch()
        self.b_add_top = QPushButton("  Přidat fotky")
        self.b_add_top.setProperty("icon_name", "plus")
        self.b_add_top.clicked.connect(self.add_dialog)
        self.print_btn = QPushButton("  Vytisknout")
        self.print_btn.setObjectName("Primary")
        self.print_btn.setMinimumHeight(40)
        self.print_btn.setMinimumWidth(170)
        self.print_btn.clicked.connect(self.do_print)
        for b in (self.b_add_top, self.print_btn):
            b.setIconSize(QSize(18, 18))
            top.addWidget(b)
        v.addLayout(top)

        split = QSplitter()
        split.setChildrenCollapsible(False)
        v.addWidget(split, 1)

        # --- fotky
        pl = QVBoxLayout()
        pl.setContentsMargins(14, 14, 14, 12)
        pl.setSpacing(8)
        ph = card_header("Fotky", "photos")
        self.count_lbl = label("", "Muted")
        ph.addWidget(self.count_lbl)
        pl.addLayout(ph)
        self.photo_list = QListWidget()
        self.photo_list.setObjectName("Photos")
        self.photo_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.photo_list.setIconSize(QSize(92, 92))
        self.photo_list.setGridSize(QSize(112, 124))
        self.photo_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.photo_list.setMovement(QListWidget.Movement.Snap)
        self.photo_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.photo_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.photo_list.setWordWrap(True)
        self.photo_list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.photo_list.itemChanged.connect(self.refresh)
        self.photo_list.model().rowsMoved.connect(self.refresh)
        pl.addWidget(self.photo_list, 1)
        bl = QHBoxLayout()
        bl.setSpacing(2)
        self.ghosts = []
        for text, ic, fn in (("Odebrat", "trash", self.remove_selected),
                             ("Vše", "check", lambda: self.check_all(True)),
                             ("Nic", "minus", lambda: self.check_all(False))):
            b = QPushButton(text)
            b.setObjectName("Small")
            b.setIconSize(QSize(15, 15))
            b.setToolTip({"Vše": "Zaškrtnout všechny fotky", "Nic": "Odškrtnout všechny fotky"}.get(text, "Odebrat označené fotky"))
            b.setProperty("icon_name", ic)
            b.clicked.connect(fn)
            bl.addWidget(b)
            self.ghosts.append(b)
        bl.addStretch()
        pl.addLayout(bl)
        photos_card = card(pl)
        photos_card.setMinimumWidth(270)
        split.addWidget(photos_card)

        # --- náhled
        hl = QVBoxLayout()
        hl.setContentsMargins(10, 10, 10, 12)
        self.preview = PreviewWidget(self)
        hl.addWidget(self.preview, 1)
        nav = QHBoxLayout()
        self.b_prev = QPushButton()
        self.b_next = QPushButton()
        for b, ic, d in ((self.b_prev, "left", -1), (self.b_next, "right", 1)):
            b.setObjectName("Icon")
            b.setProperty("icon_name", ic)
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(38, 34)
            b.clicked.connect(lambda _c=False, dd=d: self.goto(dd))
        self.page_lbl = label("", "PageNo")
        self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_lbl.setMinimumWidth(140)
        nav.addStretch()
        nav.addWidget(self.b_prev)
        nav.addWidget(self.page_lbl)
        nav.addWidget(self.b_next)
        nav.addStretch()
        hl.addLayout(nav)
        hero = card(hl, "Hero")
        hero.setMinimumWidth(340)
        split.addWidget(hero)

        # --- nastavení vpravo
        col = QWidget()
        cv = QVBoxLayout(col)
        cv.setContentsMargins(0, 0, 6, 0)
        cv.setSpacing(12)

        g = QGridLayout()
        g.setContentsMargins(16, 14, 16, 16)
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.addLayout(card_header("Tiskárna a papír", "printer"), 0, 0, 1, 2)
        self.printer_cb = QComboBox()
        self.printer_cb.addItem("Uložit jako PDF", PDF_ID)
        for name in QPrinterInfo.availablePrinterNames():
            self.printer_cb.addItem(name, name)
        self.paper_cb = QComboBox()
        for name, _f in PAPERS:
            self.paper_cb.addItem(name)
        self.orient_cb = QComboBox()
        self.orient_cb.addItems(["Na výšku", "Na šířku"])
        self.dpi_cb = QComboBox()
        for d in (150, 300, 600):
            self.dpi_cb.addItem(f"{d} DPI" + ("  · doporučeno" if d == 300 else ""), d)
        for r, (t, w) in enumerate((("Tiskárna", self.printer_cb), ("Papír", self.paper_cb),
                                    ("Orientace", self.orient_cb), ("Kvalita", self.dpi_cb)), start=1):
            g.addWidget(label(t, "Muted"), r, 0)
            g.addWidget(w, r, 1)
        self.b_props = QPushButton("Vlastnosti tiskárny…")
        self.b_props.setObjectName("Ghost")
        self.b_props.setProperty("icon_name", "sliders")
        self.b_props.clicked.connect(self.printer_properties)
        g.addWidget(self.b_props, 5, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        g.setColumnStretch(1, 1)
        cv.addWidget(card(g))

        ll = QVBoxLayout()
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(8)
        ll.addLayout(card_header("Rozvržení", "layout"))
        self.layout_list = QListWidget()
        self.layout_list.setObjectName("Layouts")
        self.layout_list.setIconSize(QSize(34, 44))
        self.layout_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.layout_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for lid, lab, *_r in LAYOUTS:
            it = QListWidgetItem(lab)
            it.setData(Qt.ItemDataRole.UserRole, lid)
            it.setSizeHint(QSize(100, 50))
            self.layout_list.addItem(it)
        self.layout_list.setFixedHeight(50 * len(LAYOUTS) + 6)
        ll.addWidget(self.layout_list)
        cw = QHBoxLayout()
        self.cw_sp = QDoubleSpinBox()
        self.ch_sp = QDoubleSpinBox()
        for sp in (self.cw_sp, self.ch_sp):
            sp.setRange(10, 1000)
            sp.setDecimals(0)
            sp.setSuffix(" mm")
        cw.addWidget(label("Vlastní", "Muted"))
        cw.addWidget(self.cw_sp, 1)
        cw.addWidget(label("×", "Muted"))
        cw.addWidget(self.ch_sp, 1)
        ll.addLayout(cw)
        cv.addWidget(card(ll))

        ol = QGridLayout()
        ol.setContentsMargins(16, 14, 16, 16)
        ol.setHorizontalSpacing(10)
        ol.setVerticalSpacing(8)
        ol.addLayout(card_header("Možnosti", "settings"), 0, 0, 1, 2)
        self.copies_sp = QSpinBox()
        self.copies_sp.setRange(1, 999)
        self.margin_sp = QDoubleSpinBox()
        self.gap_sp = QDoubleSpinBox()
        for sp in (self.margin_sp, self.gap_sp):
            sp.setRange(0, 50)
            sp.setDecimals(1)
            sp.setSuffix(" mm")
        for r, (t, w) in enumerate((("Kopií každé fotky", self.copies_sp), ("Okraje", self.margin_sp),
                                    ("Mezera mezi fotkami", self.gap_sp)), start=1):
            ol.addWidget(label(t, "Muted"), r, 0)
            ol.addWidget(w, r, 1)
        self.fill_chk = QCheckBox("Oříznout fotku do rámečku")
        self.rot_chk = QCheckBox("Automaticky otáčet fotky")
        self.cap_chk = QCheckBox("Popisky (název souboru)")
        self.cut_chk = QCheckBox("Vodítka pro stříhání")
        self.rep_chk = QCheckBox("Vyplnit stránku jednou fotkou")
        for i, c in enumerate((self.fill_chk, self.rot_chk, self.cap_chk, self.cut_chk, self.rep_chk)):
            ol.addWidget(c, 4 + i, 0, 1, 2)
        ol.setColumnStretch(1, 1)
        cv.addWidget(card(ol))
        cv.addStretch()

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setWidget(col)
        sc.setMinimumWidth(330)
        split.addWidget(sc)
        split.setSizes([280, 600, 350])
        split.setStretchFactor(1, 1)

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

    # ------------------------------------------------ ikony podle motivu
    def refresh_icons(self):
        for w in self.findChildren(QPushButton):
            n = w.property("icon_name")
            if n:
                col = ("#ffffff" if w.objectName() == "Primary" else T["accent"] if w.objectName() in ("Ghost", "Small")
                       else T["text"])
                w.setIcon(icon(n, col, 15 if w.objectName() == "Small" else 18))
        self.print_btn.setIcon(icon("pdf" if self.is_pdf() else "printer", "#ffffff", 18))
        self.update_layout_icons()
        self.preview.update()

    # ------------------------------------------------ nastavení
    def load_settings(self):
        c = self.cfg
        prn = c.value("printer", QPrinterInfo.defaultPrinterName() or PDF_ID)
        i = self.printer_cb.findData(prn)
        if i < 0:
            i = self.printer_cb.findData(QPrinterInfo.defaultPrinterName())
        self.printer_cb.setCurrentIndex(max(0, i))
        self.paper_cb.setCurrentIndex(min(int(c.value("paper", 0)), self.paper_cb.count() - 1))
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
        self.update_custom_enabled()

    def save_settings(self):
        c = self.cfg
        c.setValue("printer", self.printer_cb.currentData())
        c.setValue("paper", self.paper_cb.currentIndex())
        c.setValue("orient", self.orient_cb.currentIndex())
        c.setValue("dpi", self.dpi_cb.currentData())
        c.setValue("layout", self.current_layout())
        c.setValue("custom_w", self.cw_sp.value())
        c.setValue("custom_h", self.ch_sp.value())
        c.setValue("margin", self.margin_sp.value())
        c.setValue("gap", self.gap_sp.value())
        c.setValue("fill", self.fill_chk.isChecked())
        c.setValue("autorotate", self.rot_chk.isChecked())
        c.setValue("captions", self.cap_chk.isChecked())
        c.setValue("cutlines", self.cut_chk.isChecked())

    def current_layout(self):
        it = self.layout_list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else "full"

    def settings(self):
        return Settings(layout=self.current_layout(), custom_w=self.cw_sp.value(), custom_h=self.ch_sp.value(),
                        margin=self.margin_sp.value(), gap=self.gap_sp.value(), fill=self.fill_chk.isChecked(),
                        autorotate=self.rot_chk.isChecked(), captions=self.cap_chk.isChecked(),
                        cutlines=self.cut_chk.isChecked(), repeat=self.rep_chk.isChecked(),
                        copies=self.copies_sp.value())

    def is_pdf(self):
        return self.printer_cb.currentData() == PDF_ID

    def page_size(self):
        return PAPERS[max(0, self.paper_cb.currentIndex())][1]()

    def landscape(self):
        return self.orient_cb.currentIndex() == 1

    def paper_mm(self):
        sz = self.page_size().size(QPageSize.Unit.Millimeter)
        w, h = sorted((sz.width(), sz.height()))
        return (h, w) if self.landscape() else (w, h)

    def photos(self):
        return [self.photo_list.item(r).data(Qt.ItemDataRole.UserRole) for r in range(self.photo_list.count())
                if self.photo_list.item(r).checkState() == Qt.CheckState.Checked]

    def pages(self):
        pw, ph = self.paper_mm()
        cells, _c = compute_cells(pw, ph, self.settings())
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
            thumb = read_image(f, 220)
            if thumb is None:
                bad.append(os.path.basename(f))
                continue
            existing.add(f)
            pm = QPixmap.fromImage(thumb).scaled(92, 92, Qt.AspectRatioMode.KeepAspectRatio,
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
        files, _f = QFileDialog.getOpenFileNames(self, "Přidat fotky", self.cfg.value("lastdir", os.path.expanduser("~")),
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

    # ------------------------------------------------ změny
    def update_custom_enabled(self):
        on = self.current_layout() == "custom"
        self.cw_sp.setEnabled(on)
        self.ch_sp.setEnabled(on)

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
            cells, _c = compute_cells(pw, ph, s)
            it.setIcon(self.layout_icon(pw, ph, cells))
            text = lay[1]
            if lay[2] == "size":
                text += f"   ×{len(cells)}" if cells else "   · nevejde se"
            it.setText(text)

    @staticmethod
    def layout_icon(pw, ph, cells):
        W, H = 34, 44
        pm = QPixmap(W * 2, H * 2)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(2, 2)
        k = min((W - 3) / pw, (H - 3) / ph)
        w, h = pw * k, ph * k
        ox, oy = (W - w) / 2, (H - h) / 2
        p.setPen(QPen(QColor(T["border"]), 1))
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(QRectF(ox, oy, w, h), 2, 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(T["accent"]))
        for c in cells:
            p.drawRoundedRect(QRectF(ox + c.x() * k, oy + c.y() * k, max(1.0, c.width() * k), max(1.0, c.height() * k)), 1, 1)
        p.end()
        pm.setDevicePixelRatio(2)
        return QIcon(pm)

    def refresh(self, *_a):
        if self._loading:
            return
        pages = self.pages()
        n = len(pages)
        self.page_index = max(0, min(self.page_index, n - 1))
        self.page_lbl.setText(f"Stránka {self.page_index + 1} z {n}" if n else "Žádná stránka")
        self.b_prev.setEnabled(self.page_index > 0)
        self.b_next.setEnabled(self.page_index < n - 1)
        pw, ph = self.paper_mm()
        cells, _c = compute_cells(pw, ph, self.settings())
        nph = len(self.photos())
        total = self.photo_list.count()
        self.count_lbl.setText(f"{nph} / {total}" if total else "")
        if nph:
            self.summary.setText(f"{nph} {czech_photos(nph)} · {len(cells)} na stránku · {n} {czech_pages(n)}")
        else:
            self.summary.setText("Vyberte fotky, rozvržení a tiskárnu")
        self.print_btn.setEnabled(n > 0)
        self.print_btn.setText("  Uložit PDF" if self.is_pdf() else "  Vytisknout")
        self.print_btn.setIcon(icon("pdf" if self.is_pdf() else "printer", "#ffffff", 18))
        self.b_props.setEnabled(not self.is_pdf())
        self.preview.update()

    def goto(self, d):
        self.page_index += d
        self.refresh()

    # ------------------------------------------------ tisk
    def printer_for(self, name):
        if name not in self.printer_objs:
            self.printer_objs[name] = QPrinter(QPrinterInfo.printerInfo(name), QPrinter.PrinterMode.HighResolution)
        return self.printer_objs[name]

    def apply_page(self, pr):
        lay = QPageLayout(self.page_size(),
                          QPageLayout.Orientation.Landscape if self.landscape() else QPageLayout.Orientation.Portrait,
                          QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
        lay.setMode(QPageLayout.Mode.FullPageMode)
        pr.setFullPage(True)
        pr.setPageLayout(lay)

    def printer_properties(self):
        name = self.printer_cb.currentData()
        if name == PDF_ID:
            return
        pr = self.printer_for(name)
        self.apply_page(pr)
        dlg = QPrintDialog(pr, self)
        dlg.setWindowTitle(f"Vlastnosti – {name}")
        for opt in (QPrintDialog.PrintDialogOption.PrintToFile, QPrintDialog.PrintDialogOption.PrintPageRange,
                    QPrintDialog.PrintDialogOption.PrintSelection):
            dlg.setOption(opt, False)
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
            start = self.cfg.value("pdfdir", "") or os.path.expanduser("~")
            pdf_path, _f = QFileDialog.getSaveFileName(self, "Uložit jako PDF", os.path.join(start, "Fotky.pdf"), "PDF (*.pdf)")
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
                render_page(painter, page, cells, cap, s, scale, 0, 0, cache.get, dpi / 25.4)
        finally:
            painter.end()
            prog.setValue(len(pages))
        self.save_settings()
        if cancelled:
            if pr.outputFormat() != QPrinter.OutputFormat.PdfFormat:
                pr.abort()
            return
        if pdf_path:
            self.win.toast.show_text("✓  PDF uloženo: " + os.path.basename(pdf_path))
            if str(self.cfg.value("openpdf", True)).lower() in ("true", "1"):
                QDesktopServices.openUrl(QUrl.fromLocalFile(pdf_path))
        else:
            self.win.toast.show_text(f"✓  Odesláno na tiskárnu {name} · {len(pages)} {czech_pages(len(pages))}")


# ------------------------------------------------------------------ Nastavení
class SettingsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        cfg = win.cfg
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(16)
        v.addWidget(label("Nastavení", "H1"))

        g = QVBoxLayout()
        g.setContentsMargins(18, 16, 18, 18)
        g.setSpacing(10)
        g.addLayout(card_header("PDF", "pdf"))
        self.open_chk = QCheckBox("Po uložení PDF ho otevřít")
        self.open_chk.setChecked(str(cfg.value("openpdf", True)).lower() in ("true", "1"))
        self.open_chk.toggled.connect(lambda on: cfg.setValue("openpdf", on))
        g.addWidget(self.open_chk)
        row = QHBoxLayout()
        row.addWidget(label("Výchozí složka", "Muted"))
        self.dir_ed = QLineEdit(cfg.value("pdfdir", "") or os.path.expanduser("~"))
        self.dir_ed.editingFinished.connect(lambda: cfg.setValue("pdfdir", self.dir_ed.text()))
        row.addWidget(self.dir_ed, 1)
        b = QPushButton("Vybrat…")
        b.clicked.connect(self.pick_dir)
        row.addWidget(b)
        g.addLayout(row)
        v.addWidget(card(g))

        g2 = QVBoxLayout()
        g2.setContentsMargins(18, 16, 18, 18)
        g2.setSpacing(10)
        g2.addLayout(card_header("Integrace do systému", "menu"))
        self.menu_chk = QCheckBox("Položka „Vytisknout fotky“ v kontextovém menu fotek a složek")
        self.menu_note = label("", "Muted", wrap=True)
        g2.addWidget(self.menu_chk)
        g2.addWidget(self.menu_note)
        self.update_menu_state()
        self.menu_chk.toggled.connect(self.toggle_menu)
        v.addWidget(card(g2))
        v.addStretch()

    def pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Výchozí složka pro PDF", self.dir_ed.text())
        if d:
            self.dir_ed.setText(d)
            self.win.cfg.setValue("pdfdir", d)

    def update_menu_state(self):
        self.menu_chk.blockSignals(True)
        sysw = integration.is_system()
        self.menu_chk.setChecked(integration.is_enabled())
        self.menu_chk.setEnabled(not sysw)
        if sysw:
            self.menu_note.setText("Nainstalováno instalátorem / balíčkem pro všechny uživatele.")
        elif os.name == "nt":
            self.menu_note.setText("Ve Windows 11 je položka pod „Zobrazit další možnosti“ (Shift+F10).")
        else:
            self.menu_note.setText("Dolphin (KDE), Nautilus (GNOME) a Nemo (Cinnamon).")
        self.menu_chk.blockSignals(False)

    def toggle_menu(self, on):
        try:
            integration.set_enabled(on)
            self.win.toast.show_text("✓  Kontextové menu " + ("zapnuto" if on else "vypnuto"))
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, f"Nepodařilo se změnit kontextové menu:\n{e}")
        self.update_menu_state()


# ------------------------------------------------------------------ O aplikaci
class AboutPage(QWidget):
    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(16)
        v.addWidget(label("O aplikaci", "H1"))
        h = QHBoxLayout()
        h.setContentsMargins(24, 24, 24, 24)
        h.setSpacing(22)
        logo = QLabel()
        logo.setPixmap(theme.app_pixmap(96))
        h.addWidget(logo, alignment=Qt.AlignmentFlag.AlignTop)
        c = QVBoxLayout()
        c.setSpacing(6)
        c.addWidget(label(APP_NAME, "H2"))
        c.addWidget(label(f"Verze {VERSION}", "Muted"))
        c.addSpacing(6)
        c.addWidget(label("Tisk fotografií jako „Tisk obrázků“ ve Windows – 9×13, 10×15, 13×18, celá stránka, "
                          "kontaktní list, pasové fotky… na tiskárnu nebo do PDF. Pro Linux i Windows.", wrap=True))
        c.addSpacing(10)
        r = QHBoxLayout()
        gh = QPushButton("  GitHub")
        gh.setObjectName("Primary")
        gh.setProperty("icon_name", "external")
        gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(URL)))
        r.addWidget(gh)
        r.addStretch()
        c.addLayout(r)
        c.addSpacing(10)
        c.addWidget(label("© 2026 Marek Chromý · licence MIT", "Muted"))
        h.addLayout(c, 1)
        hero = card(h, "Hero")
        v.addWidget(hero)
        v.addStretch()


# ------------------------------------------------------------------ hlavní okno
class MainWindow(QMainWindow):
    def __init__(self, files):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} – tisk fotografií")
        self.setAcceptDrops(True)
        self.cfg = QSettings(ORG, APP_NAME)
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(220)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(14, 18, 14, 14)
        sv.setSpacing(4)
        brand = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(theme.app_pixmap(38))
        brand.addWidget(logo)
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        bcol.addWidget(label(APP_NAME, "Brand"))
        bcol.addWidget(label("tisk fotografií", "BrandSub"))
        brand.addSpacing(6)
        brand.addLayout(bcol)
        brand.addStretch()
        sv.addLayout(brand)
        sv.addSpacing(18)

        self.toast = None
        self.stack = QStackedWidget()
        self.print_page = PrintPage(self)
        self.settings_page = SettingsPage(self)
        self.about_page = AboutPage()
        self.nav = []
        for i, (t, ic, page) in enumerate((("Tisk", "printer", self.print_page),
                                           ("Nastavení", "settings", self.settings_page),
                                           ("O aplikaci", "info", self.about_page))):
            b = QPushButton("  " + t)
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setIconSize(QSize(20, 20))
            b.setToolTip(f"{t}  (Ctrl+{i + 1})")
            b.clicked.connect(lambda _c=False, k=i: self.go(k))
            sv.addWidget(b)
            self.nav.append((b, ic))
            self.stack.addWidget(page)
        sv.addStretch()
        sv.addWidget(label("Vzhled", "BrandSub"))
        self.theme_cb = QComboBox()
        for k, n in theme.THEME_NAMES.items():
            self.theme_cb.addItem(n, k)
        self.theme_cb.setCurrentIndex(max(0, self.theme_cb.findData(self.cfg.value("theme", "dark"))))
        self.theme_cb.currentIndexChanged.connect(self.change_theme)
        sv.addWidget(self.theme_cb)
        sv.addWidget(label(f"v{VERSION}", "Version"))
        h.addWidget(side)
        h.addWidget(self.stack, 1)
        self.toast = Toast(root)

        for i in range(len(self.nav)):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self).activated.connect(lambda k=i: self.go(k))
        QShortcut(QKeySequence.StandardKey.Print, self).activated.connect(self.print_page.do_print)
        QShortcut(QKeySequence("PgDown"), self).activated.connect(lambda: self.print_page.goto(1))
        QShortcut(QKeySequence("PgUp"), self).activated.connect(lambda: self.print_page.goto(-1))
        QShortcut(QKeySequence("Ctrl+O"), self).activated.connect(self.print_page.add_dialog)
        QShortcut(QKeySequence("Ctrl+Q"), self).activated.connect(self.close)
        for w in self.findChildren(QPushButton) + self.findChildren(QComboBox):
            w.setCursor(Qt.CursorShape.PointingHandCursor)

        self.apply_theme(self.theme_cb.currentData())
        self.go(0)
        self.print_page.add_paths(files)
        self.print_page.update_layout_icons()
        self.print_page.refresh()
        self.setMinimumSize(1000, 660)
        geo = self.cfg.value("geometry")
        if geo:
            self.restoreGeometry(geo)
        else:
            self.resize(1320, 840)

    def go(self, i):
        self.stack.setCurrentIndex(i)
        for k, (b, _ic) in enumerate(self.nav):
            b.setChecked(k == i)
        self.refresh_icons()

    def refresh_icons(self):
        for b, ic in self.nav:
            b.setIcon(icon(ic, T["accent"] if b.isChecked() else T["muted"]))

    def change_theme(self):
        k = self.theme_cb.currentData()
        self.cfg.setValue("theme", k)
        self.apply_theme(k)

    def apply_theme(self, k):
        theme.set_theme(k)
        QApplication.instance().setStyleSheet(theme.full_stylesheet())
        self.refresh_icons()
        self.print_page.refresh_icons()
        for l in self.findChildren(QLabel, "CardIcon"):
            l.setPixmap(theme.pixmap(l.property("icon"), T["accent"], 18))
        for w in self.about_page.findChildren(QPushButton):
            if w.property("icon_name"):
                w.setIcon(icon(w.property("icon_name"), "#ffffff", 18))
        winutil.dark_titlebar(self.winId(), k == "dark")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.toast:
            self.toast.reposition()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.go(0)
        self.print_page.add_paths([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    def closeEvent(self, e):
        self.print_page.save_settings()
        self.cfg.setValue("geometry", self.saveGeometry())
        super().closeEvent(e)


# ------------------------------------------------------------------ spuštění
def main(argv=None):
    argv = sys.argv if argv is None else argv
    winutil.set_app_id()
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(ORG)
    app.setDesktopFileName("fototisk")
    app.setWindowIcon(QIcon.fromTheme("fototisk", theme.app_icon()))

    # jedna instance: více fotek z kontextového menu = jedno okno
    files = [os.path.abspath(f) for f in argv[1:] if not f.startswith("-")]
    user = (os.environ.get("USER") or os.environ.get("USERNAME") or "u").replace(" ", "_")
    srv_name = f"fototisk-{user}"
    lock = QLockFile(os.path.join(QDir.tempPath(), f"{srv_name}.lock"))
    lock.setStaleLockTime(0)
    primary = lock.tryLock(0)
    if not primary:
        for _i in range(60):
            sock = QLocalSocket()
            sock.connectToServer(srv_name)
            if sock.waitForConnected(200):
                sock.write("\n".join(files or ["__show__"]).encode("utf-8"))
                sock.flush()
                sock.waitForBytesWritten(1000)
                sock.disconnectFromServer()
                return 0
            QThread.msleep(100)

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
                    w.go(0)
                    w.print_page.add_paths(paths)
                w.setWindowState(w.windowState() & ~Qt.WindowState.WindowMinimized)
                w.raise_()
                w.activateWindow()
            c.readyRead.connect(read)
        server.newConnection.connect(on_conn)
    w.show()
    rc = app.exec()
    if primary:
        lock.unlock()
    return rc
