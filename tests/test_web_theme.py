# 웹 테마(PRD F6): 생성 CSS 가 PySide6 판 derive 와 같은 색을 내는지, 모드·고대비·적용 위치 규칙이 맞는지.
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_generate import _GENERATE, _SOURCE, generate
from test_rust_theme import _palette

from arche import theme

_CSS = "public/arche.css"
_BLUE = "#0078d4"  # 강조색을 주지 않았을 때
# PlanTrip·Unclasp 의 파랑과 극단 색(대비를 맞추기 어려운 쪽)
_ACCENTS = [_BLUE, "#0066ff", "#1a68d6", "#ffff00", "#000000", "#ffffff", "#808080", "#ff0000", "#00ff00"]
_SYSTEM_COLORS = {"Canvas", "CanvasText", "ButtonFace", "Highlight", "HighlightText", "LinkText", "GrayText"}


def _css(tmp_path: Path, *args: str) -> str:
    result = generate(tmp_path, "--css", _CSS, *args)
    assert result.returncode == 0, result.stderr
    return (tmp_path / _CSS).read_text(encoding="utf-8")


def _rules(css: str) -> list[tuple[str, str, dict[str, str]]]:
    """(미디어 조건, 선택자, 선언) 목록. 파일에 적힌 순서 그대로."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    rules, media = [], ""
    for token in re.finditer(r"@media ([^{]+)\{|([^{}]+)\{([^{}]*)\}|\}", css):
        if token.group(1):
            media = token.group(1).strip()
        elif token.group(2):
            pairs = (line.split(":", 1) for line in token.group(3).split(";") if line.strip())
            rules.append((media, " ".join(token.group(2).split()), {k.strip(): v.strip() for k, v in pairs}))
        else:
            media = ""
    return rules


def _colors(declarations: dict[str, str]) -> dict[str, str]:
    return {k: v for k, v in declarations.items() if k.startswith("--arche-") and not v.endswith("px")}


def _expected(mode: str, accent: str) -> dict[str, str]:
    vectors = json.loads((_SOURCE / "rust_vectors.json").read_text(encoding="utf-8"))
    system = next(v["system"] for v in vectors if v["name"] == mode)
    colors = theme.derive(_palette({**system, "highlight": accent}), False)
    return {f"--arche-{name.replace('_', '-')}": value for name, value in colors.items()}


def test_css_only_makes_the_css_file(tmp_path):
    _css(tmp_path)
    assert [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()] == [_CSS]


# --- F6-1, F6-3: 색과 모드 ---

@pytest.mark.parametrize("accent", _ACCENTS)
def test_colors_equal_pyside6_derive(tmp_path, accent):
    rules = _rules(_css(tmp_path, *([] if accent == _BLUE else ["--accent", accent])))
    light, dark, forced_dark, _contrast = rules
    assert light[:2] == ("", ":root")
    assert _colors(light[2]) == _expected("light", accent)
    assert light[2]["color-scheme"] == "light"
    for rule in (dark, forced_dark):
        assert _colors(rule[2]) == _expected("dark", accent)
        assert rule[2]["color-scheme"] == "dark"
    # 시스템 다크는 앱이 light 로 정하지 않았을 때만, 앱이 정한 dark 는 시스템과 관계없이
    assert dark[:2] == ("(prefers-color-scheme: dark)", ':root:not([data-theme="light"])')
    assert forced_dark[:2] == ("", ':root[data-theme="dark"]')


def test_default_colors_equal_the_fixed_vectors(tmp_path):
    vectors = {v["name"]: v for v in json.loads((_SOURCE / "rust_vectors.json").read_text(encoding="utf-8"))}
    light, dark, *_ = _rules(_css(tmp_path))
    for rule, mode in ((light, "light"), (dark, "dark")):
        assert _colors(rule[2]) == {f"--arche-{k.replace('_', '-')}": v for k, v in vectors[mode]["colors"].items()}


# --- F6-2: 어떤 강조색이든 읽힌다 ---

@pytest.mark.parametrize("accent", _ACCENTS)
def test_text_contrast_for_any_accent(tmp_path, accent):
    for _media, _selector, declarations in _rules(_css(tmp_path, "--accent", accent))[:3]:
        c = {k.removeprefix("--arche-"): v for k, v in _colors(declarations).items()}
        for name in ("accent", "ext", "danger", "success", "success2", "warn", "text", "text2", "muted"):
            for background in ("base", "surface"):
                assert theme._ratio(c[name], c[background]) >= 4.5, (name, background)
        assert min(theme._ratio(c["on-accent"], c[b]) for b in ("accent", "accent2")) >= 4.5
        assert theme._ratio(c["on-danger"], c["danger"]) >= 4.5
        assert theme._ratio(c["on-sel"], c["sel"]) >= 4.5


# --- F6-4: 고대비 ---

def test_forced_colors_use_only_system_colors(tmp_path):
    rules = _rules(_css(tmp_path))
    media, selector, declarations = rules[-1]
    assert media == "(forced-colors: active)"
    # data-theme 이 있는 규칙과 구체성이 같고 뒤에 있어야 이긴다
    assert selector == ':root, :root:not([data-theme="light"]), :root[data-theme="dark"]'
    assert set(declarations) == set(_colors(rules[0][2])) | {"color-scheme"}
    assert declarations["color-scheme"] == "light dark"
    assert set(_colors(declarations).values()) <= _SYSTEM_COLORS
    assert declarations["--arche-line"] == "CanvasText" and declarations["--arche-raised"] == "Canvas"


# --- F6-5: 적용 위치 ---

@pytest.mark.parametrize("scope, selectors", [
    ("#__uc_pick", ["#__uc_pick", '#__uc_pick:not([data-theme="light"])', '#__uc_pick[data-theme="dark"]']),
    (".my-panel", [".my-panel", '.my-panel:not([data-theme="light"])', '.my-panel[data-theme="dark"]']),
    (":host", [":host", ':host(:not([data-theme="light"]))', ':host([data-theme="dark"])']),
])
def test_scope_replaces_root_everywhere(tmp_path, scope, selectors):
    css = _css(tmp_path, "--scope", scope)
    rules = _rules(css)
    assert [r[1] for r in rules] == [*selectors, ", ".join(selectors)]
    assert ":root" not in css


# --- F6-6 (보안): F4-3 과 같은 규칙, 끼워 넣기 거부 ---

def test_existing_css_stops_without_force(tmp_path):
    css = tmp_path / _CSS
    css.parent.mkdir()
    css.write_text("/* 앱의 파일 */\n", encoding="utf-8")

    assert generate(tmp_path, "--css", _CSS).returncode != 0
    assert css.read_text(encoding="utf-8") == "/* 앱의 파일 */\n"

    assert generate(tmp_path, "--css", _CSS, "--force").returncode == 0
    assert "--arche-text" in css.read_text(encoding="utf-8")


@pytest.mark.parametrize("args", [
    ("--css", "../arche.css"),
    ("--css", "C:/x/arche.css"),
    ("--css", "/x/arche.css"),
    ("--css", "same.txt", "--rust", "same.txt"),
    ("--css", _CSS, "--accent", "red"),
    ("--css", _CSS, "--accent", "#06f"),
    ("--css", _CSS, "--accent", "0066ff;}body{display:none"),
    ("--css", _CSS, "--accent", "0066ff\n"),
    ("--css", _CSS, "--scope", "body{display:none}#x"),
    ("--css", _CSS, "--scope", "#a, body"),
    ("--css", _CSS, "--scope", "#a */ body"),
    ("--css", _CSS, "--scope", "#a\n"),
    ("--css", _CSS, "--scope", "*"),
    ("--css", _CSS, "--scope", ""),
    ("--accent", "0066ff"),  # --css 없이 쓰면 조용히 버려지지 않게
    ("--scope", "#a"),
])
def test_bad_input_writes_nothing(tmp_path, args):
    assert generate(tmp_path, *args, "--force").returncode != 0
    assert not list(tmp_path.iterdir())


# --- 담는 것 (D082) ---

def test_css_holds_values_only(tmp_path):
    css = _css(tmp_path)
    for banned in ("url(", "@import", "font", "light-dark(", "contrast-color(", "expression(", "http"):
        assert banned not in css, banned
    for _media, _selector, declarations in _rules(css):
        assert all(name.startswith("--arche-") or name == "color-scheme" for name in declarations)


def test_sizes_equal_the_rust_constants(tmp_path):
    rust = (_SOURCE / "theme.rs").read_text(encoding="utf-8")
    expected = {
        f"--arche-{name.lower().replace('_', '-')}": f"{value}px"
        for name, value in re.findall(r"pub const (\w+): i32 = (\d+);", rust)
    }
    light = _rules(_css(tmp_path))[0][2]
    assert len(expected) == 12
    assert {k: v for k, v in light.items() if v.endswith("px")} == expected


def test_header_keeps_the_options(tmp_path):
    # 다시 만들 때 같은 값을 쓸 수 있게
    head = _css(tmp_path, "--accent", "0066FF", "--scope", "#__uc_pick").split("*/")[0]
    assert '--accent 0066ff --scope "#__uc_pick"' in head


def test_css_needs_no_pyside6(tmp_path):
    # -S: venv 의 패키지를 볼 수 없는 파이썬
    result = subprocess.run([sys.executable, "-I", "-S", str(_GENERATE), str(tmp_path), "--css", _CSS],
                            check=False, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
