# 프로젝트에 만든 테마 파일이 원본 폴더 없이 혼자 동작하는지.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parent.parent
_GENERATE = _REPO / "designarche" / "scripts" / "generate.py"
_SOURCE = _REPO / "designarche" / "assets" / "arche"
_CHECK = """
import json, sys
from importlib import import_module
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QCheckBox
theme = import_module(sys.argv[1])
app = QApplication([])
theme.apply_theme(app, "light")
box = QCheckBox()
box.setChecked(True)
box.adjustSize()
image = box.grab().toImage()
mark = QColor(theme.color("on_accent")).rgb()
drawn = any(image.pixel(x, y) == mark for x in range(image.width()) for y in range(image.height()))
print(json.dumps({"tokens": theme.TOKENS, "drawn": drawn, "exists": theme.icon_path("radio").exists()}))
"""


def generate(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(_GENERATE), str(project), *args], check=False, capture_output=True, text=True, encoding="utf-8"
    )


@pytest.mark.parametrize("args, module, theme_file", [
    ((), "ui.theme", "ui/theme.py"),
    (("--theme", "theme.py"), "theme", "theme.py"),
    (("--theme", "app/ui/theme.py"), "app.ui.theme", "app/ui/theme.py"),
])
def test_generated_theme_works_alone(tmp_path, args, module, theme_file):
    project = tmp_path / "앱 폴더"
    assert generate(project, *args).returncode == 0

    files = {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
    assert files == {theme_file}  # 아이콘은 테마가 실행 중 임시 폴더에 만든다 (D064)

    code = (project / theme_file).read_text(encoding="utf-8")
    assert "arche" not in code  # 원본 폴더 이름. 머리 줄의 "Arche" 는 대문자
    assert "tokens.json" not in code

    # 원본 저장소를 볼 수 없는 위치에서 import 한다
    result = subprocess.run(
        [sys.executable, "-c", _CHECK, module], check=False, cwd=project, capture_output=True, text=True, encoding="utf-8"
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout.splitlines()[-1])
    assert out["tokens"] == json.loads((_SOURCE / "tokens.json").read_text(encoding="utf-8"))
    assert out["drawn"] and out["exists"]


def _files(root: Path) -> dict[str, bytes]:
    # 줄 끝은 git autocrlf 에 따라 OS 마다 다르므로 LF 로 맞춰 비교한다
    return {p.relative_to(root).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in root.rglob("*") if p.is_file()}


def test_output_matches_golden(tmp_path):
    # 지금 버전의 생성 결과를 고정한다. 바뀌면 앱에 생기는 파일이 바뀐다는 뜻 (PRD F4-2, 2.0.0 부터 D062, Rust 는 F5, CSS 는 F6)
    args = ("--theme", "ui/theme.py", "--rust", "src/theme.rs", "--css", "public/arche.css")
    assert generate(tmp_path, *args).returncode == 0
    assert _files(tmp_path) == _files(_REPO / "tests" / "golden")


def test_generated_theme_type_checks(tmp_path):
    # 앱에 들어가는 파일이 타입 검사를 통과해야 앱의 pyright 를 깨뜨리지 않는다 (D034)
    assert generate(tmp_path).returncode == 0
    result = subprocess.run(
        [sys.executable, "-m", "pyright", "--pythonpath", sys.executable, str(tmp_path / "ui" / "theme.py")],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout


def test_generated_theme_passes_strict_lint(tmp_path):
    # 앱 린트가 이 저장소보다 엄격해도(E7·E9·F) 생성 파일 때문에 깨지지 않게. CastPlayer 에서 E731 (2.0.3)
    assert generate(tmp_path).returncode == 0
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--isolated", "--select", "E7,E9,F", str(tmp_path / "ui" / "theme.py")],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout


def test_existing_files_stop_without_force(tmp_path):
    theme_file = tmp_path / "ui" / "theme.py"
    theme_file.parent.mkdir()
    theme_file.write_text("# 앱의 파일\n", encoding="utf-8")

    result = generate(tmp_path)
    assert result.returncode != 0
    assert theme_file.read_text(encoding="utf-8") == "# 앱의 파일\n"
    assert not (tmp_path / "assets").exists()

    assert generate(tmp_path, "--force").returncode == 0
    assert "apply_theme" in theme_file.read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", ["../theme.py", "C:/x/theme.py", "/x/theme.py"])
def test_paths_outside_project_are_refused(tmp_path, bad):
    assert generate(tmp_path, "--theme", bad).returncode != 0
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("option", ["--theme", "--rust", "--css"])
def test_empty_path_is_refused(tmp_path, option):
    # 비어 있는 셸 변수가 넘어오면 기본값으로 가서 앱의 ui/theme.py 를 덮어쓰던 문제
    assert generate(tmp_path, option, "", "--force").returncode != 0
    assert not list(tmp_path.iterdir())


def test_link_out_of_the_project_is_refused(tmp_path):
    # 프로젝트 안의 폴더가 바깥으로 이어진 링크여도 바깥에 쓰지 않는다
    project, outside = tmp_path / "app", tmp_path / "outside"
    project.mkdir()
    outside.mkdir()
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(outside), str(project / "ui"))  # symlink 와 달리 관리자 권한이 필요 없다
    else:
        (project / "ui").symlink_to(outside)
    assert generate(project).returncode != 0
    assert not list(outside.iterdir())


def test_non_utf8_console_does_not_crash(tmp_path):
    # 영어 Windows 콘솔(cp1252)에서 한글 경로를 출력하다 종료 코드 1 이 나던 문제 (CI windows 3.10)
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    result = subprocess.run(
        [sys.executable, str(_GENERATE), str(tmp_path / "앱 폴더")], check=False, capture_output=True, env=env
    )
    assert result.returncode == 0, result.stderr
