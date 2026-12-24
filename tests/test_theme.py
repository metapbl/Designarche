# 시스템 팔레트에서 읽은 색, @이름, 대비, 고대비, 전환, 아이콘.
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, Qt, QtMsgType, qInstallMessageHandler
from PySide6.QtGui import QActionGroup, QColor, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QStyle,
    QStyleOptionButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from arche import theme

MODES = ["dark", "light"]
# 1.4.3 의 색 이름. 앱 QSS 가 그대로 돌도록 2.0.0 도 모두 가진다 (D062)
NAMES_143 = {
    "base", "surface", "raised", "line", "line2", "btn", "btn2", "accent", "accent2", "on_accent", "text",
    "text2", "muted", "faint", "danger", "success", "success2", "warn", "ext", "track", "sel", "on_strong",
}
# 일반 글자로 쓰는 쌍. 기준 4.5 (WCAG AA 본문). 위험 버튼 글자는 on_danger
TEXT_PAIRS = [
    ("text", "base"), ("text", "surface"), ("text", "raised"), ("text", "sel"),
    ("text2", "base"), ("text2", "surface"), ("text2", "raised"), ("text2", "btn"), ("text2", "btn2"), ("text2", "sel"),
    ("muted", "base"), ("muted", "surface"), ("muted", "raised"),
    ("accent", "base"), ("accent", "surface"), ("ext", "base"), ("ext", "surface"),
    ("on_accent", "accent"), ("on_accent", "accent2"), ("on_danger", "danger"),
    ("danger", "base"), ("danger", "surface"),
]


def _palette(window, text, base, button, highlight, highlighted_text, link, gray):
    """가짜 시스템 팔레트. 테스트에서만 쓰는 값이고 테마는 이 값을 모른다."""
    pal = QPalette()
    role = QPalette.ColorRole
    for r, value in (
        (role.Window, window), (role.WindowText, text), (role.Base, base), (role.Text, text),
        (role.Button, button), (role.ButtonText, text), (role.Highlight, highlight),
        (role.HighlightedText, highlighted_text), (role.Link, link),
    ):
        pal.setColor(r, QColor(value))
    for r in (role.WindowText, role.Text, role.ButtonText):
        pal.setColor(QPalette.ColorGroup.Disabled, r, QColor(gray))
    return pal


# 여러 모양의 시스템 팔레트: 다크, 라이트, 거의 흰색·검정, 색이 있는 바탕
SYSTEM_PALETTES = {
    "dark": _palette("#1e1e1e", "#ffffff", "#2d2d2d", "#3c3c3c", "#0078d4", "#ffffff", "#0078d4", "#6d6d6d"),
    "light": _palette("#f0f0f0", "#000000", "#ffffff", "#f0f0f0", "#0078d4", "#ffffff", "#0066cc", "#a0a0a0"),
    "white": _palette("#ffffff", "#1d1d1f", "#ffffff", "#ffffff", "#b3d7ff", "#000000", "#0068da", "#bfbfbf"),
    "black": _palette("#000000", "#e8e8e8", "#101010", "#202020", "#ffcc00", "#000000", "#ffcc00", "#555555"),
    "violet": _palette("#3b2f5c", "#f0e6ff", "#2a2142", "#4a3d70", "#ff7a00", "#000000", "#ff9e40", "#8a7fa8"),
}
# 고대비 테마처럼 색 몇 개뿐인 팔레트
CONTRAST_PALETTE = _palette("#202020", "#ffffff", "#202020", "#202020", "#8ee3f0", "#263b50", "#75e9fc", "#a6a6a6")


def luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _platform_palette(app) -> QPalette:
    """앱 팔레트를 비워 Qt 가 OS 에서 읽은 팔레트를 얻는다. 테마가 칠한 색은 지워진다."""
    app.setPalette(QPalette())
    return QPalette(app.palette())


def _hex(pal: QPalette, r: QPalette.ColorRole) -> str:
    # macOS 는 글자색도 반투명으로 준다: 창 바탕 위에 보이는 색이 기대값 (2.1.3)
    c, w = pal.color(r), pal.color(QPalette.ColorRole.Window)
    return QColor(*(round(x * c.alphaF() + y * (1 - c.alphaF())) for x, y in zip(c.getRgb()[:3], w.getRgb()[:3]))).name()


@pytest.fixture
def app():
    app = QApplication.instance() or QApplication([])
    theme.apply_theme(app, "dark")
    yield app
    theme.apply_theme(app, "dark")


def _activate(window):
    # Windows 는 다른 앱이 앞에 있으면 창 활성화를 거부한다. 활성 창이 아니면 Tab·포커스 검사가 의미 없으므로 건너뛴다 (D052)
    window.activateWindow()
    if not QTest.qWaitForWindowActive(window):
        pytest.skip("OS refused to activate the test window (another app is in front)")


def _tab_from(widget):
    # macOS 는 '키보드 탐색'이 꺼진 기본 설정에서 Tab 이 버튼을 건너뛴다. 그러면 Tab 검사가 의미 없다
    QTest.keyClick(widget, Qt.Key.Key_Tab)
    if widget.hasFocus():
        pytest.skip("OS keyboard navigation does not tab to buttons (macOS default)")


class _FocusedButton(QPushButton):
    """키보드 포커스를 받은 모습으로 그려지는 버튼. 실제 포커스는 다른 창이 앞에 나오면 빼앗겨 가끔 실패했다."""

    def initStyleOption(self, option):
        super().initStyleOption(option)
        option.state |= QStyle.StateFlag.State_HasFocus | QStyle.StateFlag.State_KeyboardFocusChange


def _needs_color_scheme(app):
    # 화면 없는 플랫폼(CI 의 offscreen)은 시스템 색 모드를 보고하지 못한다. 테마 대상 OS 는 Windows·macOS
    if app.platformName() in ("offscreen", "minimal"):
        pytest.skip(f"Qt platform '{app.platformName()}' has no system color scheme")


def test_translucent_system_colors_are_blended_onto_the_window():
    # macOS 는 꺼진 글자색을 옅은 검정(반투명)으로 준다. 투명도를 버리면 꺼진 글자가 검게 나왔다 (2.1.3)
    pal = QPalette(SYSTEM_PALETTES["white"])
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(0, 0, 0, 64))
    assert theme.derive(pal, False)["faint"] == "#bfbfbf"


@pytest.mark.parametrize("contrast_on", [False, True])
def test_derived_names_include_all_1_4_3_names(contrast_on):
    assert theme.derive(SYSTEM_PALETTES["dark"], contrast_on).keys() >= NAMES_143 | {"on_danger"}


def test_app_qss_names_are_defined():
    used = set(re.findall(r"@(\w+)", theme._APP_QSS))
    assert used <= theme.derive(SYSTEM_PALETTES["dark"], False).keys()


def test_qss_replaces_and_rejects_unknown_names(app):
    assert theme.qss("color: @text;") == f"color: {theme.color('text')};"
    with pytest.raises(KeyError):
        theme.qss("color: @nope;")


def test_qss_leaves_at_sign_inside_paths(app):
    assert theme.qss('image: url("a@2x.png");') == 'image: url("a@2x.png");'


def test_app_qss_parses_without_warning(app):
    messages = []
    old = qInstallMessageHandler(lambda kind, _ctx, msg: kind != QtMsgType.QtDebugMsg and messages.append(msg))
    try:
        app.setStyleSheet("")
        app.setStyleSheet(theme.app_qss())
        for cls in (QPushButton, QCheckBox, QRadioButton, QProgressBar):
            cls().ensurePolished()
    finally:
        qInstallMessageHandler(old)
    assert not messages


@pytest.mark.parametrize("name", SYSTEM_PALETTES)
def test_roles_come_from_system_palette(name):
    # F4-5: 바탕·글자·버튼은 시스템 팔레트 그대로 (D059)
    pal = SYSTEM_PALETTES[name]
    colors = theme.derive(pal, False)
    role = QPalette.ColorRole
    assert (colors["surface"], colors["base"], colors["text"], colors["btn"]) == (
        _hex(pal, role.Window), _hex(pal, role.Base), _hex(pal, role.WindowText), _hex(pal, role.Button),
    )


@pytest.mark.parametrize("name", SYSTEM_PALETTES)
@pytest.mark.parametrize("fg, bg", TEXT_PAIRS)
def test_text_contrast(name, fg, bg):
    # F4-8: 어떤 시스템 바탕에서도 글자 쌍은 4.5:1 이상 (D060, D061)
    colors = theme.derive(SYSTEM_PALETTES[name], False)
    assert contrast(colors[fg], colors[bg]) >= 4.5


@pytest.mark.parametrize("name", SYSTEM_PALETTES)
def test_mid_tones_sit_between_background_and_text(name):
    # 섞어 만든 중간 톤은 바탕과 글자 사이 밝기 (D060)
    colors = theme.derive(SYSTEM_PALETTES[name], False)
    lo, hi = sorted((luminance(colors["surface"]), luminance(colors["text"])))
    for key in ("raised", "line", "line2", "muted", "text2"):
        assert lo <= luminance(colors[key]) <= hi, key
    assert contrast(colors["line2"], colors["surface"]) > contrast(colors["line"], colors["surface"])


def test_high_contrast_uses_system_colors_without_blending():
    # F4-7: 고대비는 섞지 않고 대비 조정도 하지 않는다 (D060, D061)
    pal = CONTRAST_PALETTE
    colors = theme.derive(pal, True)
    role = QPalette.ColorRole
    text, window = _hex(pal, role.WindowText), _hex(pal, role.Window)
    assert {colors[k] for k in ("text", "text2", "muted", "line", "line2", "danger", "success", "success2", "warn")} == {text}
    assert {colors[k] for k in ("surface", "raised", "base", "btn")} == {window}
    assert (colors["accent"], colors["on_accent"], colors["sel"]) == (
        _hex(pal, role.Highlight), _hex(pal, role.HighlightedText), _hex(pal, role.Highlight),
    )
    assert colors["ext"] == _hex(pal, role.Link)
    assert colors["faint"] == pal.color(QPalette.ColorGroup.Disabled, role.WindowText).name()


def test_applied_colors_follow_platform_palette(app):
    # F4-5: 실제 플랫폼 팔레트에서 읽는다
    theme.apply_theme(app, "system")
    applied = {k: theme.color(k) for k in ("surface", "base", "text")}
    pal = _platform_palette(app)
    role = QPalette.ColorRole
    assert applied == {"surface": _hex(pal, role.Window), "base": _hex(pal, role.Base), "text": _hex(pal, role.WindowText)}


@pytest.mark.parametrize("mode", MODES)
def test_fixed_mode_asks_the_os_for_that_scheme(app, mode):
    # F4-6: dark·light 는 우리 색이 아니라 OS 의 그 모드 색 (D062)
    _needs_color_scheme(app)
    theme.apply_theme(app, mode)
    applied = theme.color("surface")
    pal = _platform_palette(app)
    assert applied == _hex(pal, QPalette.ColorRole.Window)
    assert theme.current() == mode
    assert (luminance(applied) > 0.5) == (mode == "light")


def test_unknown_mode_acts_like_system(app):
    theme.apply_theme(app, "system")
    expected = theme.color("surface")
    theme.apply_theme(app, "이상한 값")
    assert theme.color("surface") == expected


@pytest.mark.parametrize("mode", ["system", *MODES])
def test_high_contrast_wins_over_mode(app, monkeypatch, mode):
    # F4-7: 고대비가 켜지면 mode 와 관계없이 고대비 색. high_contrast() 로 앱에 알린다 (D062)
    theme.apply_theme(app, "system")
    system_scheme = app.styleHints().colorScheme()
    monkeypatch.setattr(theme, "_contrast_requested", lambda _app: True)
    theme.apply_theme(app, mode)
    assert theme.high_contrast()
    assert theme.color("line") == theme.color("text")
    assert app.styleHints().colorScheme() == system_scheme  # 앱의 다크·라이트 요청을 거뒀다


def test_high_contrast_off_restores_saved_mode(app, monkeypatch):
    _needs_color_scheme(app)
    monkeypatch.setattr(theme, "_contrast_requested", lambda _app: True)
    theme.apply_theme(app, "light")
    monkeypatch.setattr(theme, "_contrast_requested", lambda _app: False)
    app.sendEvent(app, QEvent(QEvent.Type.ThemeChange))
    assert not theme.high_contrast()
    assert theme.current() == "light"


def test_switch_repaints_and_notifies_once(app):
    _needs_color_scheme(app)
    got = []
    slot = lambda: got.append(theme.current())
    theme.notifier.changed.connect(slot)
    try:
        theme.apply_theme(app, "light")
        assert got == ["light"]
        window = app.palette().color(QPalette.ColorRole.Window).name()
        assert window == theme.color("surface")
        theme.apply_theme(app, "light")  # 같은 색이면 다시 칠하지 않는다
        assert got == ["light"]
    finally:
        theme.notifier.changed.disconnect(slot)


def test_system_mode_follows_color_scheme_signal(app):
    _needs_color_scheme(app)
    # setColorScheme 은 Windows 색 모드가 바뀔 때와 같은 colorSchemeChanged 를 낸다
    hints = app.styleHints()
    theme.apply_theme(app, "system")
    hints.setColorScheme(Qt.ColorScheme.Light)
    assert hints.colorScheme() == Qt.ColorScheme.Light
    assert theme.current() == "light"
    hints.setColorScheme(Qt.ColorScheme.Dark)
    assert theme.current() == "dark"


@pytest.mark.parametrize("contrast_on", [True, False])
def test_system_change_event_repaints_and_notifies_once(app, monkeypatch, contrast_on):
    # F4-9: 고대비 켜고 끄기·고대비 테마 바꾸기·강조색 변경은 ThemeChange 로 온다
    monkeypatch.setattr(theme, "_contrast_requested", lambda _app: not contrast_on)
    theme.apply_theme(app, "dark")
    got = []
    slot = lambda: got.append(theme.high_contrast())
    theme.notifier.changed.connect(slot)
    try:
        monkeypatch.setattr(theme, "_contrast_requested", lambda _app: contrast_on)
        app.sendEvent(app, QEvent(QEvent.Type.ThemeChange))
        app.sendEvent(app, QEvent(QEvent.Type.ThemeChange))  # 바뀐 게 없으면 다시 알리지 않는다
        assert got == [contrast_on]
    finally:
        theme.notifier.changed.disconnect(slot)


def test_title_bar_scheme_is_requested(app):
    _needs_color_scheme(app)
    theme.apply_theme(app, "light")
    assert app.styleHints().colorScheme() == Qt.ColorScheme.Light


def _indicator_colors(widget) -> set[str]:
    """체크·라디오 표시 칸 안의 픽셀 색. 바탕과 on_accent 가 같은 색일 수 있어 칸 안만 본다."""
    option = QStyleOptionButton()
    widget.initStyleOption(option)
    element = QStyle.SubElement.SE_CheckBoxIndicator if isinstance(widget, QCheckBox) else QStyle.SubElement.SE_RadioButtonIndicator
    rect = widget.style().subElementRect(element, option, widget)
    image = widget.grab().toImage()
    return {image.pixelColor(x, y).name() for x in range(rect.left(), rect.right()) for y in range(rect.top(), rect.bottom())}


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("make", [QCheckBox, QRadioButton])
def test_indicator_icon_uses_current_colors(app, mode, make):
    # 체크·라디오 표시가 지금 색(accent 바탕 위 on_accent)으로 실제로 칠해진다. 경로에 공백이 있어도 (D064)
    theme.apply_theme(app, mode)
    box = make()
    box.setChecked(True)
    box.adjustSize()
    colors = _indicator_colors(box)
    assert {theme.color("accent"), theme.color("on_accent")} <= colors


def _menu_indicator(mode, exclusive, checked, enabled=True, selected=False) -> list[str]:
    """메뉴 항목 하나의 체크 칸 자리(왼쪽 30px, 메뉴 테두리 제외) 픽셀 색."""
    menu = QMenu()
    group = QActionGroup(menu)
    group.setExclusive(exclusive)
    action = menu.addAction("item")
    action.setCheckable(True)
    action.setChecked(checked)
    action.setEnabled(enabled)
    group.addAction(action)
    menu.adjustSize()
    if selected:
        menu.popup(menu.pos())
        menu.setActiveAction(action)
        QApplication.processEvents()
    image = menu.grab().toImage()
    menu.close()
    return [image.pixelColor(x, y).name() for x in range(3, 30) for y in range(3, image.height() - 3)]


def _contrast(colors: list[str]) -> float:
    background = max(set(colors), key=colors.count)
    return max(theme._ratio(c, background) for c in colors)  # 둥근 모양은 안티에일리어싱이라 정확한 색 대신 대비로


@pytest.mark.parametrize("mode", MODES)
def test_menu_check_item_shows_box(app, mode):
    # 체크 항목: 꺼진 칸 테두리가 메뉴 바탕과 3:1 이상, 켜진 칸은 accent 위 on_accent. 다크에서 빈 칸이 바탕에 묻히던 문제 (2.0.1)
    theme.apply_theme(app, mode)
    assert _contrast(_menu_indicator(mode, False, False)) >= 3
    assert {theme.color("accent"), theme.color("on_accent")} <= set(_menu_indicator(mode, False, True))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("selected", [False, True])
def test_menu_exclusive_item_shows_dot_only(app, mode, selected):
    # 배타 항목(테마·언어 고르기): Windows 11 메뉴처럼 골라진 항목에 점만, 안 골라진 항목엔 아무것도 없음 (2.0.2)
    theme.apply_theme(app, mode)
    assert len(set(_menu_indicator(mode, True, False, selected=selected))) == 1
    dot = _menu_indicator(mode, True, True, selected=selected)
    assert _contrast(dot) >= 3
    assert theme.color("accent") not in dot


@pytest.mark.parametrize("mode", MODES)
def test_menu_exclusive_dot_shows_when_disabled(app, mode):
    # 고대비 때 앱이 테마 항목을 끄므로 꺼진 항목에서도 점이 보여야 한다 (비활성 글자색)
    theme.apply_theme(app, mode)
    assert len(set(_menu_indicator(mode, True, False, enabled=False))) == 1
    assert len(set(_menu_indicator(mode, True, True, enabled=False))) > 1


@pytest.mark.parametrize("mode", MODES)
def test_menu_hover_row_is_highlighted(app, mode):
    # 메뉴 항목 규칙을 넣으면 Qt 기본 선택 칠이 사라지므로 선택 행은 sel 로 칠해야 한다
    theme.apply_theme(app, mode)
    menu = QMenu()
    menu.setActiveAction(menu.addAction("item"))
    # 화면에 띄우지 않고 그린다: 띄우면 실제 마우스·창 상태에 따라 가끔 실패했다
    image = menu.grab().toImage()
    row = {image.pixelColor(x, image.height() // 2).name() for x in range(image.width())}
    assert theme.color("sel") in row


def test_icon_files_follow_color_changes(app):
    _needs_color_scheme(app)
    theme.apply_theme(app, "dark")
    dark = theme.icon_path("check")
    theme.apply_theme(app, "light")
    light = theme.icon_path("check")
    assert dark != light  # 색마다 다른 파일: Qt 이미지 캐시가 옛 색을 보여 주지 않게
    assert theme.color("on_accent") in light.read_text(encoding="utf-8")


_ICON_DIR_OF_NEW_APP = """
import sys
from PySide6.QtWidgets import QApplication
from arche import theme
app = QApplication([])
app.setApplicationName(sys.argv[1])
theme.apply_theme(app, "system")
assert theme.icon_path("check").exists()
print(theme.icon_path("check").parent.as_posix())
"""


@pytest.mark.parametrize("name", ["TCP/IP Tool", "Foo: Bar", "Notes @Work"])
def test_icon_folder_works_with_any_app_name_and_is_removed_at_exit(name):
    # Qt 기본 임시 폴더 이름에는 앱 이름이 들어가 / : @ 가 있으면 앱이 시작하지 못했다. 폴더도 종료 뒤 남았다 (2.1.2)
    assets = Path(theme.__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-c", _ICON_DIR_OF_NEW_APP, name], check=False, cwd=assets, capture_output=True, text=True, encoding="utf-8"
    )
    assert result.returncode == 0, result.stderr
    assert not Path(result.stdout.splitlines()[-1]).exists()


def test_icons_come_back_when_the_folder_was_deleted(app, monkeypatch):
    # 켜 둔 동안 정리 프로그램이 임시 폴더를 지우면 테마가 반만 바뀌고 다시 시도해도 그대로였다 (2.1.2)
    monkeypatch.setattr(theme, "_icon_dir", None)  # 다른 테스트가 쓰는 폴더는 두고 새 폴더로
    shutil.rmtree(theme.icon_path("check").parent)
    assert theme.icon_path("check").exists()


@pytest.mark.parametrize("mode", MODES)
def test_button_roles_differ(app, mode):
    # (윤곽, 바탕). 켜진 기본 버튼은 바탕색 + 진한 윤곽, 꺼진 버튼만 회색 채움
    theme.apply_theme(app, mode)
    colors = {}
    for role, enabled in (("primary", True), ("secondary", True), ("danger", True), ("primary", False)):
        btn = QPushButton("x")
        btn.setProperty("role", role)
        btn.setEnabled(enabled)
        btn.resize(60, 30)
        image = btn.grab().toImage()
        colors[role if enabled else "disabled"] = (image.pixelColor(30, 0).name(), image.pixelColor(30, 4).name())
    c = theme.color
    assert colors == {
        "primary": (c("accent"), c("accent")),
        "secondary": (c("muted"), c("surface")),
        "danger": (c("danger"), c("danger")),
        "disabled": (c("line"), c("raised")),
    }


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("role, ring", [("", "accent"), ("primary", "on_accent"), ("danger", "on_accent")])
def test_focus_ring_is_two_pixels_and_keeps_size(app, mode, role, ring):
    # 1px 색 바꿈은 muted→accent 대비가 1.0~1.4 라 보이지 않았다. 안쪽 1px 까지 고리색이어야 한다
    theme.apply_theme(app, mode)
    window = QWidget()
    layout = QVBoxLayout(window)
    focused, other = _FocusedButton("x"), QPushButton("x")
    for btn in (focused, other):
        btn.setProperty("role", role)
        layout.addWidget(btn)
    window.grab()  # 띄우지 않고 배치만 끝낸다
    image = focused.grab().toImage()
    ring_color = theme.color(ring)
    x = image.width() // 2
    assert (image.pixelColor(x, 0).name(), image.pixelColor(x, 1).name()) == (ring_color, ring_color)
    assert focused.size() == other.size()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("role", ["", "primary", "danger"])
def test_focused_button_has_ring_only(app, mode, role):
    # 2px 고리 안쪽은 포커스가 없을 때와 같아야 한다. Fusion 포커스 네모가 글자 둘레에 겹쳐 그려지던 문제
    theme.apply_theme(app, mode)
    window = QWidget()
    layout = QVBoxLayout(window)
    focused, other = _FocusedButton("포커스"), QPushButton("포커스")
    for btn in (focused, other):
        btn.setProperty("role", role)
        layout.addWidget(btn)
    window.grab()  # 띄우지 않고 배치만 끝낸다
    a, b = focused.grab().toImage(), other.grab().toImage()
    inner = [(x, y) for x in range(6, a.width() - 6) for y in range(3, a.height() - 3)]  # 둥근 모서리 안티앨리어싱 제외
    assert [p for p in inner if a.pixel(*p) != b.pixel(*p)] == []


@pytest.mark.parametrize("make", [lambda: QPushButton("x"), lambda: QCheckBox("x"), lambda: QRadioButton("x")])
def test_buttons_take_focus_from_tab_not_click(app, make):
    # Windows 11 처럼 클릭으로는 포커스 고리가 남지 않고, Tab 이동 때만 보인다
    window = QWidget()
    layout = QVBoxLayout(window)
    first, target = QLineEdit(), make()
    layout.addWidget(first)
    layout.addWidget(target)
    window.show()
    _activate(window)
    first.setFocus()
    app.processEvents()
    QTest.mouseClick(target, Qt.MouseButton.LeftButton)
    assert not target.hasFocus()
    _tab_from(first)
    assert target.hasFocus()
    window.close()


def _clicks(btn: QPushButton) -> list:
    clicks: list = []
    btn.clicked.connect(lambda: clicks.append(btn))
    return clicks


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter])
def test_enter_presses_focused_button_outside_dialog(app, key):
    window = QMainWindow()
    btn = QPushButton("x")
    window.setCentralWidget(btn)
    clicks = _clicks(btn)
    window.show()
    _activate(window)
    btn.setFocus()
    app.processEvents()
    QTest.keyClick(btn, key)
    QTest.qWait(200)  # animateClick 은 잠시 뒤 clicked 를 낸다
    assert clicks == [btn]
    window.close()


def test_enter_ignores_disabled_button(app):
    window = QMainWindow()
    btn = QPushButton("x")
    window.setCentralWidget(btn)
    clicks = _clicks(btn)
    window.show()
    btn.setEnabled(False)
    QTest.keyClick(btn, Qt.Key.Key_Return)
    QTest.qWait(200)
    assert clicks == []
    window.close()


def test_enter_in_dialog_keeps_default_button_rules(app):
    # 삭제 확인 창 같은 안전장치: autoDefault 를 끈 "제거" 에 포커스가 있어도 Enter 는 기본 버튼 "닫기" 를 누른다
    dialog = QDialog()
    layout = QVBoxLayout(dialog)
    close, remove, other = QPushButton("닫기"), QPushButton("제거"), QPushButton("다른")
    close.setDefault(True)
    remove.setAutoDefault(False)
    for btn in (close, remove, other):
        layout.addWidget(btn)
    clicks = {btn.text(): _clicks(btn) for btn in (close, remove, other)}
    dialog.show()
    _activate(dialog)
    remove.setFocus()
    app.processEvents()
    QTest.keyClick(remove, Qt.Key.Key_Return)
    QTest.qWait(200)
    assert {name: len(c) for name, c in clicks.items()} == {"닫기": 1, "제거": 0, "다른": 0}
    dialog.show()
    other.setFocus()
    app.processEvents()
    QTest.keyClick(other, Qt.Key.Key_Return)
    QTest.qWait(200)
    assert {name: len(c) for name, c in clicks.items()} == {"닫기": 1, "제거": 0, "다른": 1}
    dialog.close()


def test_buttons_keep_focus_policy_the_app_chose(app):
    btn = QPushButton("x")
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    btn.show()
    app.processEvents()
    assert btn.focusPolicy() == Qt.FocusPolicy.NoFocus
    btn.close()


@pytest.mark.parametrize("mode", MODES)
def test_checked_toggle_button_is_filled(app, mode):
    theme.apply_theme(app, mode)
    btn = QPushButton("x")
    btn.setCheckable(True)
    btn.resize(60, 30)
    off = btn.grab().toImage().pixelColor(30, 4).name()
    btn.setChecked(True)
    on = btn.grab().toImage().pixelColor(30, 4).name()
    assert (off, on) == (theme.color("surface"), theme.color("accent"))


@pytest.mark.parametrize("own_style, height", [("", 22), ("QListWidget::item { height: 36px; }", 36)])
def test_list_rows_filled_before_layout_do_not_overlap(app, own_style, height):
    # 항목을 채운 뒤 레이아웃에 넣는 순서. 창이 자기 높이를 정해도 같아야 한다
    root = QWidget()
    root.setStyleSheet(own_style)
    items = QListWidget()
    for i in range(3):
        item = QListWidgetItem(str(i))
        item.setCheckState(Qt.CheckState.Checked)
        items.addItem(item)
    QVBoxLayout(root).addWidget(items)
    root.show()
    app.processEvents()
    first, second = items.visualItemRect(items.item(0)), items.visualItemRect(items.item(1))
    root.close()
    assert first.height() == height
    assert second.y() - first.y() == height


def test_tree_rows_filled_before_layout_use_style_height(app):
    root = QWidget()
    tree = QTreeWidget()
    for i in range(3):
        QTreeWidgetItem(tree, [str(i)])
    QVBoxLayout(root).addWidget(tree)
    root.show()
    app.processEvents()
    first, second = tree.visualItemRect(tree.topLevelItem(0)), tree.visualItemRect(tree.topLevelItem(1))
    root.close()
    assert second.y() - first.y() == first.height() == 22

