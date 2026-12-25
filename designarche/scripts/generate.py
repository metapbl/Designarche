# 앱 프로젝트에 테마를 넣는다: 기술마다 테마 파일 하나. 원본 폴더 이름은 남지 않는다.
# 실행: python generate.py <프로젝트> [--theme ui/theme.py] [--rust src/theme.rs]
#       [--css public/arche.css [--accent 0066ff] [--scope "#my-panel"]] [--force]

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

SOURCE = Path(__file__).resolve().parent.parent / "assets" / "arche"
sys.path.insert(0, str(SOURCE))
from colors import derive_colors


def relative(value: str) -> PurePosixPath:
    path = PurePosixPath(value.replace("\\", "/"))
    if path.is_absolute() or ":" in value or ".." in path.parts:
        sys.exit(f"Must be a relative path inside the project: {value}")
    return path


def render() -> str:
    """원본 theme.py 에 색 계산(colors.py)과 tokens.json 값을 넣어 파일 하나로 만든다. 아이콘은 테마가 실행 중에 만든다 (D064)."""
    code = (SOURCE / "theme.py").read_text(encoding="utf-8")
    tokens = json.loads((SOURCE / "tokens.json").read_text(encoding="utf-8"))
    version = (SOURCE / "__init__.py").read_text(encoding="utf-8").split('"')[1]
    colors = (SOURCE / "colors.py").read_text(encoding="utf-8")
    for old, new in (
        (next(line for line in code.splitlines(keepends=True) if line.startswith("from .colors import")) + "\n", ""),
        ("def derive(", colors[colors.index("def "):] + "\n\ndef derive("),
        ("import json\n", ""),
        (
            "# 색 원본은 tokens.json. 창별 QSS 는",
            f"# Arche Light/Dark 테마 {version}. Copyright (c) 2026 metapbl. MIT License.\n# 창별 QSS 는",
        ),
        ('_DIR = Path(__file__).resolve().parent\n', ""),
        (
            'TOKENS: dict = json.loads((_DIR / "tokens.json").read_text(encoding="utf-8"))\n',
            f"TOKENS: dict = {json.dumps(tokens, indent=4)}\n",
        ),
    ):
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    return code


def _rgb(value: str) -> str:
    return f"Rgb::new(0x{value[1:3]}, 0x{value[3:5]}, 0x{value[5:7]})"


def _literal(variable: str, kind: str, colors: dict[str, str]) -> str:
    # rustfmt 가 바꾸지 않는 모양: 한 줄에 필드 하나 (앱 훅이 rustfmt --check 를 돌림)
    fields = "".join(f"            {name}: {_rgb(value)},\n" for name, value in colors.items())
    return f"        let {variable} = {kind} {{\n{fields}        }};\n"


def render_rust() -> str:
    """원본 theme.rs 에 버전, 의미 색 기준값, 기대값 테스트(rust_vectors.json)를 넣는다 (PRD F5)."""
    code = (SOURCE / "theme.rs").read_text(encoding="utf-8")
    tokens = json.loads((SOURCE / "tokens.json").read_text(encoding="utf-8"))
    vectors = json.loads((SOURCE / "rust_vectors.json").read_text(encoding="utf-8"))
    version = (SOURCE / "__init__.py").read_text(encoding="utf-8").split('"')[1]
    consts = "\n".join(f"const {name.upper()}: Rgb = {_rgb(value)};" for name, value in tokens.items())
    tests = []
    for v in vectors:
        system = _literal("system", "System", v["system"])
        tests.append(
            f"    #[test]\n    fn {v['name'].replace('-', '_')}() {{\n{system}{_literal('colors', 'Colors', v['colors'])}"
            f"        assert_eq!(derive(&system, {str(v['high_contrast']).lower()}), colors);\n    }}\n"
        )
        if v["name"] in ("light", "dark"):  # 내장 바탕이 이 입력과 같음
            tests.append(
                f"    #[test]\n    fn builtin_{v['name']}() {{\n{system}"
                f"        assert_eq!(System::{v['name'].upper()}, system);\n    }}\n"
            )
    for old, new in (("@VERSION@", version), ("@TOKENS@", consts), ("@TESTS@", "\n".join(tests).rstrip("\n"))):
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    return code


def accent_color(value: str) -> str:
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", value):
        raise argparse.ArgumentTypeError(f"must be a 6-digit hex color such as 0066ff: {value!r}")
    return "#" + value.removeprefix("#").lower()


def css_scope(value: str) -> str:
    # 단순 선택자 하나만: 파일에 다른 규칙을 끼워 넣지 못하게 (PRD F6-6)
    if not re.fullmatch(r":root|:host|[#.][A-Za-z_][A-Za-z0-9_-]*", value):
        raise argparse.ArgumentTypeError(f"must be :root, :host, #id or .class: {value!r}")
    return value


def render_css(accent: str | None, scope: str | None) -> str:
    """색·크기 변수만 담은 CSS (PRD F6). 색은 여기서 다 계산하고, 바탕은 Rust 판의 내장 Light/Dark 와 같다."""
    tokens = json.loads((SOURCE / "tokens.json").read_text(encoding="utf-8"))
    vectors = json.loads((SOURCE / "rust_vectors.json").read_text(encoding="utf-8"))
    rust = (SOURCE / "theme.rs").read_text(encoding="utf-8")
    version = (SOURCE / "__init__.py").read_text(encoding="utf-8").split('"')[1]

    def variables(values: dict[str, str]) -> list[str]:
        return [f"--arche-{name.lower().replace('_', '-')}: {value};" for name, value in values.items()]

    def rule(selector: str, scheme: str, lines: list[str], indent: str = "") -> str:
        body = "".join(f"{indent}  {line}\n" for line in [f"color-scheme: {scheme};", *lines])
        return f"{indent}{selector} {{\n{body}{indent}}}\n"

    colors = {}
    for vector in vectors:
        if vector["name"] in ("light", "dark"):
            system = {**vector["system"], **({"highlight": accent} if accent else {})}
            colors[vector["name"]] = variables(derive_colors(system, False, tokens))
    sizes = variables({name: f"{px}px" for name, px in re.findall(r"pub const (\w+): i32 = (\d+);", rust)})
    contrast = variables(derive_colors({
        "surface": "Canvas", "base": "Canvas", "text": "CanvasText", "button": "ButtonFace", "highlight": "Highlight",
        "on_highlight": "HighlightText", "link": "LinkText", "faint": "GrayText",
    }, True, tokens))

    root = scope or ":root"
    not_light, dark = (
        (f":host({condition})" if root == ":host" else root + condition)
        for condition in (':not([data-theme="light"])', '[data-theme="dark"]')
    )
    options = "".join([f" --accent {accent[1:]}" if accent else "", f' --scope "{scope}"' if scope else ""])
    return (
        f"/* Arche Light/Dark theme {version} for the web. Copyright (c) 2026 metapbl. MIT License.\n"
        "   Values only: the app maps these variables and paints its controls.\n"
        "   Elements filled with accent, sel or danger need forced-color-adjust: none, or their text vanishes in high contrast.\n"
        f"   Made with: --css{options} */\n\n"
        + rule(root, "light", colors["light"] + sizes)
        + "\n@media (prefers-color-scheme: dark) {\n" + rule(not_light, "dark", colors["dark"], "  ") + "}\n\n"
        + rule(dark, "dark", colors["dark"])
        + "\n/* High contrast: system colors, whatever data-theme says */\n@media (forced-colors: active) {\n"
        + rule(f"{root}, {not_light}, {dark}", "light dark", contrast, "  ") + "}\n"
    )


def main() -> None:
    # 영어 콘솔(cp1252)에서도 비ASCII 경로를 출력하다 죽지 않게
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--theme", help="PySide6 theme file to create, relative to the project (default ui/theme.py)")
    parser.add_argument("--rust", help="Rust theme file to create, relative to the project (e.g. src/theme.rs)")
    parser.add_argument("--css", help="web theme file to create, relative to the project (e.g. public/arche.css)")
    parser.add_argument("--accent", type=accent_color, help="with --css: the app's accent color, 6 hex digits (e.g. 0066ff)")
    parser.add_argument("--scope", type=css_scope, help="with --css: selector that holds the variables (default :root)")
    parser.add_argument("--force", action="store_true", help="overwrite files that already exist")
    args = parser.parse_args()

    if "" in (args.theme, args.rust, args.css):  # 비어 있는 셸 변수. 기본값으로 가서 다른 파일을 덮어쓰지 않게
        sys.exit("--theme, --rust and --css need a file path")
    if not args.css and (args.accent or args.scope):
        sys.exit("--accent and --scope need --css")

    # 아무것도 고르지 않으면 지금까지처럼 PySide6 테마만
    theme = args.theme if args.theme or args.rust or args.css else "ui/theme.py"
    makers = ((theme, render), (args.rust, render_rust), (args.css, lambda: render_css(args.accent, args.scope)))
    outputs = [(args.project / relative(path), make) for path, make in makers if path]
    if len({target.resolve() for target, _ in outputs}) < len(outputs):
        sys.exit("--theme, --rust and --css must name different files")
    for target, _ in outputs:
        if not target.resolve().is_relative_to(args.project.resolve()):  # 프로젝트 안의 링크가 바깥을 가리킴
            sys.exit(f"Leads outside the project through a link: {target}")
        if target.exists() and not args.force:
            sys.exit(f"Already exists, stopping (use --force to overwrite):\n{target}")

    for target, make in outputs:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(make(), encoding="utf-8", newline="\n")
        print(target)


if __name__ == "__main__":
    main()
