# 앱 프로젝트에 테마를 넣는다: 의미 색 기준값이 든 테마 파일 하나. 원본 폴더 이름은 남지 않는다.
# 실행: python generate.py <프로젝트> [--theme ui/theme.py] [--force]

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
    """원본 theme.py 에서 tokens.json 읽기만 값으로 바꾼다. 아이콘은 테마가 실행 중에 만든다 (D064)."""
    code = (SOURCE / "theme.py").read_text(encoding="utf-8")
    tokens = json.loads((SOURCE / "tokens.json").read_text(encoding="utf-8"))
    version = (SOURCE / "__init__.py").read_text(encoding="utf-8").split('"')[1]
    for old, new in (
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


def main() -> None:
    # 영어 콘솔(cp1252)에서도 비ASCII 경로를 출력하다 죽지 않게
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--theme", default="ui/theme.py", help="theme file to create, relative to the project")
    parser.add_argument("--force", action="store_true", help="overwrite files that already exist")
    args = parser.parse_args()

    theme_file = args.project / relative(args.theme)
    if theme_file.exists() and not args.force:
        sys.exit(f"Already exists, stopping (use --force to overwrite):\n{theme_file}")

    theme_file.parent.mkdir(parents=True, exist_ok=True)
    theme_file.write_text(render(), encoding="utf-8", newline="\n")
    print(theme_file)


if __name__ == "__main__":
    main()
