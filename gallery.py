# 모든 공통 위젯을 두 테마로 보는 확인 앱.
# 실행: python gallery.py [system|dark|light]
# 캡처: python gallery.py dark --shot shots/dark.png

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

# 테마 원본은 스킬 폴더 안에 있다 (designarche/assets/arche)
sys.path.insert(0, str(Path(__file__).resolve().parent / "designarche" / "assets"))
from arche import theme


def _ink(background: str) -> str:
    """견본 이름이 읽히도록 바탕에 맞춰 흑·백 중 대비가 큰 쪽을 고른다 (WCAG 상대 휘도)."""
    channels = [int(background[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return "#000000" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 else "#ffffff"


def _button(text: str, role: str = "", enabled: bool = True) -> QPushButton:
    btn = QPushButton(text)
    if role:
        btn.setProperty("role", role)
    btn.setEnabled(enabled)
    return btn


def _group(title: str, *widgets: QWidget, layout=QVBoxLayout) -> QGroupBox:
    box = QGroupBox(title)
    lay = layout(box)
    for w in widgets:
        lay.addWidget(w)
    return box


class Gallery(QMainWindow):
    def __init__(self, mode: str):
        super().__init__()
        self.setWindowTitle("Arche Light / Dark gallery")
        root = QWidget()
        self.setCentralWidget(root)
        grid = QGridLayout(root)

        grid.addWidget(self._mode_group(mode), 0, 0)
        grid.addWidget(self._buttons(), 1, 0)
        grid.addWidget(self._inputs(), 2, 0)
        grid.addWidget(self._indicators(), 3, 0)
        grid.addWidget(self._ranges(), 4, 0)
        grid.addWidget(self._views(), 0, 1, 4, 1)
        grid.addWidget(self._swatches(), 4, 1)

        theme.notifier.changed.connect(self._paint_swatches)
        theme.notifier.changed.connect(self._sync_modes)
        self._paint_swatches()
        self._sync_modes()

    def _mode_group(self, mode: str) -> QGroupBox:
        row = []
        self._modes = QButtonGroup(self)
        for name in ("system", "dark", "light"):
            radio = QRadioButton(name)
            radio.setChecked(name == mode)
            radio.clicked.connect(lambda _checked, n=name: theme.apply_theme(QApplication.instance(), n))
            self._modes.addButton(radio)
            row.append(radio)
        self._contrast_note = QLabel("High contrast is on. Change it in system settings.")
        box = _group("Theme (switch while running)", *row, layout=QHBoxLayout)
        box.layout().addWidget(self._contrast_note)
        return box

    def _sync_modes(self) -> None:
        # 고대비에서는 OS 가 색을 정한다. 다크·라이트 선택을 끄고 이유를 보인다 (D062)
        contrast = theme.high_contrast()
        for radio in self._modes.buttons():
            radio.setEnabled(not contrast)
        self._contrast_note.setVisible(contrast)

    def _buttons(self) -> QGroupBox:
        tip = _button("secondary (tooltip)")
        tip.setToolTip("QToolTip style check")
        toggle = _button("toggle on")
        toggle.setCheckable(True)
        toggle.setChecked(True)
        focused = _button("focus")
        QTimer.singleShot(0, focused.setFocus)
        return _group(
            "Button roles",
            _button("primary", "primary"),
            tip,
            _button("danger", "danger"),
            _button("disabled", "primary", enabled=False),
            toggle,
            focused,
            layout=QHBoxLayout,
        )

    def _inputs(self) -> QGroupBox:
        placeholder = QLineEdit()
        placeholder.setPlaceholderText("placeholder (@muted)")
        disabled = QLineEdit("disabled")
        disabled.setEnabled(False)
        combo = QComboBox()
        combo.addItems(["Combo box item 1", "Combo box item 2"])
        spin = QSpinBox()
        spin.setValue(42)
        text = QPlainTextEdit("Multi-line input\nQPlainTextEdit")
        text.setFixedHeight(56)
        return _group("Inputs", QLineEdit("한글 입력 값"), placeholder, disabled, combo, spin, text)

    def _indicators(self) -> QGroupBox:
        checked = QCheckBox("checked")
        checked.setChecked(True)
        off = QCheckBox("unchecked")
        off_disabled = QCheckBox("disabled")
        off_disabled.setEnabled(False)
        on_disabled = QCheckBox("disabled checked")
        on_disabled.setChecked(True)
        on_disabled.setEnabled(False)
        radio_on = QRadioButton("radio selected")
        radio_on.setChecked(True)
        radio_disabled = QRadioButton("disabled")
        radio_disabled.setEnabled(False)
        box = QGroupBox("Check boxes and radios")
        grid = QGridLayout(box)
        for i, w in enumerate((checked, off, off_disabled, on_disabled)):
            grid.addWidget(w, 0, i)
        for i, w in enumerate((radio_on, QRadioButton("radio"), radio_disabled)):
            grid.addWidget(w, 1, i)
        return box

    def _ranges(self) -> QGroupBox:
        bar = QProgressBar()
        bar.setValue(60)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setValue(35)
        slider_off = QSlider(Qt.Orientation.Horizontal)
        slider_off.setValue(70)
        slider_off.setEnabled(False)
        return _group("Progress and sliders", bar, slider, slider_off)

    def _views(self) -> QGroupBox:
        items = QListWidget()
        for i in range(30):
            item = QListWidgetItem(f"List item {i + 1}")
            item.setCheckState(Qt.CheckState.Checked if i % 2 else Qt.CheckState.Unchecked)
            items.addItem(item)
        items.setCurrentRow(1)
        table = QTableWidget(30, 8)
        table.setAlternatingRowColors(True)
        table.setHorizontalHeaderLabels([f"Column {c + 1}" for c in range(8)])
        for r in range(30):
            for c in range(8):
                table.setItem(r, c, QTableWidgetItem(f"{r + 1}-{c + 1}"))
        table.selectRow(2)
        return _group("List, table, scroll bars", items, table)

    def _swatches(self) -> QGroupBox:
        names = list(theme._current)  # 갤러리는 이 저장소의 확인용이라 테마 안의 색 표를 직접 읽는다
        box = QGroupBox(f"{len(names)} color names")
        grid = QGridLayout(box)
        grid.setSpacing(2)
        self._swatch_labels = {}
        for i, name in enumerate(names):
            label = QLabel(name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(24)
            grid.addWidget(label, i // 6, i % 6)
            self._swatch_labels[name] = label
        return box

    def _paint_swatches(self) -> None:
        # 창이 스스로 칠하는 위젯은 notifier.changed 에 연결해 다시 칠한다
        for name, label in self._swatch_labels.items():
            ink = _ink(theme.color(name))
            label.setStyleSheet(theme.qss(f"background: @{name}; color: {ink}; border: 1px solid @line;"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", default="system", choices=["system", "dark", "light"])
    parser.add_argument("--shot", type=Path, help="창을 PNG 로 저장하고 끝낸다")
    args = parser.parse_args()

    app = QApplication(sys.argv[:1])
    theme.apply_theme(app, args.mode)
    window = Gallery(args.mode)
    window.show()
    if args.shot:
        args.shot.parent.mkdir(parents=True, exist_ok=True)
        QTimer.singleShot(300, lambda: (window.grab().save(str(args.shot)), app.quit()))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
