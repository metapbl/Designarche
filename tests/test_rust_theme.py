# Rust 테마(PRD F5): 생성 Rust 파일이 PySide6 판 derive 와 같은 색을 내는지, 앱의 엄격한 lint 를 통과하는지.
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QPalette

from arche import theme

_REPO = Path(__file__).resolve().parent.parent
_GENERATE = _REPO / "designarche" / "scripts" / "generate.py"
_SOURCE = _REPO / "designarche" / "assets" / "arche"
_REQUIRE = os.environ.get("DESIGNARCHE_REQUIRE_RUST") == "1"  # CI: 도구가 없으면 skip 대신 실패
# MyWinTweaks 의 workspace lint (2026-12-07): 생성 파일이 그 앱에서 경고를 내면 안 된다
_CLIPPY = [
    "-D", "warnings", "-W", "clippy::all", "-W", "clippy::pedantic", "-W", "clippy::unwrap_used",
    "-W", "clippy::allow_attributes_without_reason", "-W", "clippy::wildcard_enum_match_arm", "-D", "unsafe_code",
]


def generate(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(_GENERATE), str(project), *args], check=False, capture_output=True, text=True, encoding="utf-8"
    )


def _tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        if _REQUIRE:
            pytest.fail(f"{name} 가 없다 (DESIGNARCHE_REQUIRE_RUST=1)")
        pytest.skip(f"{name} 없음")
    return path


def _vectors() -> list[dict]:
    return json.loads((_SOURCE / "rust_vectors.json").read_text(encoding="utf-8"))


def _rust(tmp_path: Path) -> Path:
    assert generate(tmp_path, "--rust", "src/theme.rs").returncode == 0
    return tmp_path / "src" / "theme.rs"


# --- F5-4 (보안): F4-3 과 같은 규칙 ---

def test_rust_only_makes_the_rust_file(tmp_path):
    result = generate(tmp_path, "--rust", "src/theme.rs")
    assert result.returncode == 0, result.stderr
    assert [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()] == ["src/theme.rs"]


def test_existing_rust_file_stops_without_force(tmp_path):
    rust_file = tmp_path / "src" / "theme.rs"
    rust_file.parent.mkdir()
    rust_file.write_text("// 앱의 파일\n", encoding="utf-8")

    assert generate(tmp_path, "--rust", "src/theme.rs").returncode != 0
    assert rust_file.read_text(encoding="utf-8") == "// 앱의 파일\n"

    assert generate(tmp_path, "--rust", "src/theme.rs", "--force").returncode == 0
    assert "pub fn derive" in rust_file.read_text(encoding="utf-8")


def test_same_path_for_both_themes_is_refused(tmp_path):
    # 하나를 쓴 뒤 다른 하나가 덮어쓰면 안 된다
    assert generate(tmp_path, "--theme", "src/theme.rs", "--rust", "src/theme.rs").returncode != 0
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("bad", ["../theme.rs", "C:/x/theme.rs", "/x/theme.rs"])
def test_rust_paths_outside_project_are_refused(tmp_path, bad):
    assert generate(tmp_path, "--rust", bad).returncode != 0
    assert not list(tmp_path.iterdir())


def test_rust_file_is_pure(tmp_path):
    # D066: unsafe·OS 호출·파일 쓰기·의존성 없음
    code = _rust(tmp_path).read_text(encoding="utf-8")
    for banned in ("unsafe", "extern", "#[link", "std::fs", "std::process", "std::env", "std::net", "std::os", "std::io",
                   "std::thread", "windows::", "use crate"):
        assert banned not in code, banned
    assert "tokens.json" not in code and "rust_vectors.json" not in code


# --- F5-1~F5-3: 기대값은 PySide6 판 derive 로 따로 계산한다 ---

def _palette(system: dict[str, str]) -> QPalette:
    role = QPalette.ColorRole
    palette = QPalette()
    for name, r in (("surface", role.Window), ("base", role.Base), ("text", role.WindowText), ("button", role.Button),
                    ("highlight", role.Highlight), ("on_highlight", role.HighlightedText), ("link", role.Link)):
        palette.setColor(r, QColor(system[name]))
    palette.setColor(QPalette.ColorGroup.Disabled, role.WindowText, QColor(system["faint"]))
    return palette


def test_vectors_cover_light_dark_and_high_contrast():
    vectors = _vectors()
    assert len(vectors) >= 6
    assert sum(v["high_contrast"] for v in vectors) >= 2
    assert {v["name"] for v in vectors} >= {"light", "dark"}


@pytest.mark.parametrize("vector", _vectors() if (_SOURCE / "rust_vectors.json").exists() else [], ids=lambda v: v["name"])
def test_vectors_match_python_derive(vector):
    assert theme.derive(_palette(vector["system"]), vector["high_contrast"]) == vector["colors"]


def test_vectors_keep_python_rules():
    # F5-2 고대비는 섞지 않음, F5-3 의미 색·강조 4.5:1 — Rust 결과가 기대값과 같으면 같은 규칙을 지킨다
    for v in _vectors():
        c, s = v["colors"], v["system"]
        if v["high_contrast"]:
            assert c["raised"] == s["surface"] and c["line"] == s["text"] and c["danger"] == s["text"]
        else:
            for name in ("accent", "danger", "success", "success2", "warn", "ext"):
                assert theme._ratio(c[name], c["base"]) >= 4.5 and theme._ratio(c[name], c["surface"]) >= 4.5, name
            assert theme._ratio(c["on_accent"], c["accent"]) >= 4.5 and theme._ratio(c["on_danger"], c["danger"]) >= 4.5


def test_rust_derive_equals_python(tmp_path):
    # F5-1: 생성 파일 안의 기대값 테스트를 rustc 로 돌린다
    rustc = _tool("rustc")
    source = _rust(tmp_path)
    binary = tmp_path / "theme_tests.exe"
    built = subprocess.run([rustc, "--edition", "2021", "--test", str(source), "-o", str(binary)],
                           check=False, capture_output=True, text=True, encoding="utf-8")
    assert built.returncode == 0, built.stderr
    ran = subprocess.run([str(binary)], check=False, capture_output=True, text=True, encoding="utf-8")
    assert ran.returncode == 0, ran.stdout + ran.stderr
    passed = int(re.search(r"(\d+) passed", ran.stdout).group(1))  # type: ignore[union-attr]
    assert passed >= len(_vectors())


def test_rust_file_is_clippy_clean(tmp_path):
    clippy = _tool("clippy-driver")
    source = _rust(tmp_path)
    for extra in ([], ["--test"]):
        result = subprocess.run(
            [clippy, "--edition", "2021", "--crate-type", "lib", *extra, str(source), "-o", str(tmp_path / "out"), *_CLIPPY],
            check=False, capture_output=True, text=True, encoding="utf-8",
        )
        assert result.returncode == 0, result.stderr
    # 바이너리 크레이트(MyWinTweaks)에서는 쓰지 않은 pub 항목도 dead_code 경고가 된다
    main = tmp_path / "src" / "main.rs"
    main.write_text("mod theme;\nfn main() {}\n", encoding="utf-8")
    result = subprocess.run([clippy, "--edition", "2021", str(main), "-o", str(tmp_path / "app"), *_CLIPPY],
                            check=False, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr


def test_rust_file_is_rustfmt_clean(tmp_path):
    # MyWinTweaks 는 편집 뒤 훅이 rustfmt --check 를 돌린다
    rustfmt = _tool("rustfmt")
    source = _rust(tmp_path)
    for edition in ("2021", "2024"):  # 2024 는 use 목록 정렬이 다르다 (MyWinTweaks 는 2024)
        result = subprocess.run([rustfmt, "--check", "--edition", edition, str(source)],
                                check=False, capture_output=True, text=True, encoding="utf-8")
        assert result.returncode == 0, (edition, result.stdout[:3000])


# --- 상수 = PySide6 판 QSS 값 (D069) ---

def _qss_px(selector: str, prop: str) -> int:
    block = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", theme._APP_QSS)
    assert block, selector
    value = re.search(rf"(?<![-\w]){re.escape(prop)}:\s*(\d+)px", block.group(1))
    assert value, (selector, prop)
    return int(value.group(1))


@pytest.mark.parametrize("const, selector, prop", [
    ("BUTTON_RADIUS", "QPushButton", "border-radius"),
    ("INPUT_RADIUS", "QComboBox", "border-radius"),  # 입력칸 규칙의 선택자 목록 끝
    ("CARD_RADIUS", "QGroupBox", "border-radius"),
    ("BAR_RADIUS", "QProgressBar", "border-radius"),
    ("BAR_HEIGHT", "QProgressBar", "max-height"),
    ("ROW_HEIGHT", "QAbstractItemView::item", "height"),
])
def test_rust_constants_match_qss(tmp_path, const, selector, prop):
    code = _rust(tmp_path).read_text(encoding="utf-8")
    value = re.search(rf"pub const {const}: i32 = (\d+);", code)
    assert value, const
    assert int(value.group(1)) == _qss_px(selector, prop)


@pytest.mark.parametrize("const, selector", [("BUTTON_PADDING", "QPushButton"), ("INPUT_PADDING", "QComboBox")])
def test_rust_paddings_match_qss(tmp_path, const, selector):
    code = _rust(tmp_path).read_text(encoding="utf-8")
    block = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", theme._APP_QSS)
    assert block
    y, x = re.search(r"padding: (\d+)px (\d+)px;", block.group(1)).groups()  # type: ignore[union-attr]
    assert f"pub const {const}_Y: i32 = {y};" in code and f"pub const {const}_X: i32 = {x};" in code


def test_focus_ring_matches_qss(tmp_path):
    code = _rust(tmp_path).read_text(encoding="utf-8")
    width = re.search(r"QPushButton:focus \{ border: (\d+)px solid", theme._APP_QSS)
    assert width and f"pub const FOCUS_RING: i32 = {width.group(1)};" in code
    assert "pub const BORDER: i32 = 1;" in code


# --- 내장 바탕 = Qt 가 Windows Fusion 에서 주는 값 (PRD F5, [AI]) ---

def _builtin(code: str, name: str) -> dict[str, str]:
    block = re.search(rf"pub const {name}: System = System \{{([^}}]*)\}};", code)
    assert block, name
    pairs = re.findall(r"(\w+): Rgb::new\(0x(\w\w), 0x(\w\w), 0x(\w\w)\)", block.group(1))
    return {k: f"#{r}{g}{b}".lower() for k, r, g, b in pairs}


@pytest.mark.skipif(sys.platform != "win32", reason="Windows 의 Qt 팔레트와 비교")
def test_builtin_base_matches_qt_on_windows(tmp_path):
    code = _rust(tmp_path).read_text(encoding="utf-8")
    script = (
        "import json, sys\n"
        "from PySide6.QtCore import Qt\n"
        "from PySide6.QtGui import QPalette, QGuiApplication\n"
        "from PySide6.QtWidgets import QApplication\n"
        "app = QApplication([]); app.setStyle('Fusion'); R = QPalette.ColorRole; out = {}\n"
        "for name, scheme in (('LIGHT', Qt.ColorScheme.Light), ('DARK', Qt.ColorScheme.Dark)):\n"
        "    app.styleHints().setColorScheme(scheme); app.processEvents(); app.setPalette(QPalette())\n"
        "    p = QGuiApplication.palette()\n"
        "    out[name] = {'surface': p.color(R.Window).name(), 'base': p.color(R.Base).name(),\n"
        "        'text': p.color(R.WindowText).name(), 'button': p.color(R.Button).name(),\n"
        "        'faint': p.color(QPalette.ColorGroup.Disabled, R.WindowText).name()}\n"
        "print(json.dumps(out))\n"
    )
    result = subprocess.run([sys.executable, "-c", script], check=False, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    qt = json.loads(result.stdout.splitlines()[-1])
    for name in ("LIGHT", "DARK"):
        built = _builtin(code, name)
        # 강조·강조 위 글자·링크는 사용자 강조색에서 오므로 비교하지 않는다
        assert {k: built[k] for k in qt[name]} == qt[name], name
