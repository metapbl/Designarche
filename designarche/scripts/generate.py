# 앱 프로젝트에 테마를 넣는다: 의미 색 기준값이 든 테마 파일 하나. 원본 폴더 이름은 남지 않는다.
# 실행: python generate.py <프로젝트> [--theme ui/theme.py] [--rust src/theme.rs] [--force]

import argparse
import json
import sys
from pathlib import Path, PurePosixPath

SOURCE = Path(__file__).resolve().parent.parent / "assets" / "arche"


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


def main() -> None:
    # 영어 콘솔(cp1252)에서도 비ASCII 경로를 출력하다 죽지 않게
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--theme", help="PySide6 theme file to create, relative to the project (default ui/theme.py)")
    parser.add_argument("--rust", help="Rust theme file to create, relative to the project (e.g. src/theme.rs)")
    parser.add_argument("--force", action="store_true", help="overwrite files that already exist")
    args = parser.parse_args()

    # 아무것도 고르지 않으면 지금까지처럼 PySide6 테마만
    theme = args.theme if args.theme or args.rust else "ui/theme.py"
    outputs = [(args.project / relative(path), make) for path, make in ((theme, render), (args.rust, render_rust)) if path]
    if len(outputs) == 2 and outputs[0][0].resolve() == outputs[1][0].resolve():
        sys.exit(f"--theme and --rust name the same file: {outputs[0][0]}")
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
