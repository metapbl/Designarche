# 색 계산. PySide6 없이 돈다: 테마(theme.py)와 생성기의 웹 CSS 가 함께 쓴다.
# 생성기는 이 파일의 함수를 앱의 theme.py 안에 넣는다.


def _luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _mix(a: str, b: str, t: float) -> str:
    """a 에서 b 쪽으로 t 만큼 섞은 색."""
    pairs = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in pairs)


def _readable(start: str, toward: str, backgrounds: list[str], minimum: float = 4.5) -> str:
    """start 를 toward(글자색) 쪽으로 조금씩 옮겨 모든 바탕 위에서 minimum 대비가 되는 첫 색."""
    for step in range(51):
        candidate = _mix(start, toward, step / 50)
        if all(_ratio(candidate, bg) >= minimum for bg in backgrounds):
            return candidate
    return toward


def _ink(background: str, candidates: list[str]) -> str:
    """background 위에서 가장 잘 읽히는 후보 색."""
    return max(candidates, key=lambda c: _ratio(c, background))


def derive_colors(system: dict[str, str], contrast: bool, tokens: dict[str, str]) -> dict[str, str]:
    """시스템 색(System 이름 8개)에서 색 이름 전부를 만든다. 색 값은 system 과 tokens(의미 색 기준값)에서만 온다."""
    surface, base, text, button = system["surface"], system["base"], system["text"], system["button"]
    highlight, on_highlight, link = system["highlight"], system["on_highlight"], system["link"]
    faint = system["faint"]
    if contrast:
        # 고대비 테마는 색 몇 개뿐이다. 중간 톤과 의미 색을 만들지 않고 글자색·바탕색을 그대로 쓴다 (D060, D061)
        return {
            "base": base, "surface": surface, "raised": surface, "btn": button, "btn2": text,
            "line": text, "line2": text, "track": text, "text": text, "text2": text, "muted": text, "faint": faint,
            "accent": highlight, "accent2": highlight, "on_accent": on_highlight, "on_strong": on_highlight,
            "sel": highlight, "on_sel": on_highlight, "ext": link,
            "danger": text, "on_danger": surface, "success": text, "success2": text, "warn": text,
        }
    # 중간 톤은 바탕에서 글자 쪽으로 섞는다 (D060)
    raised, line, line2 = _mix(surface, text, 0.06), _mix(surface, text, 0.12), _mix(surface, text, 0.24)
    btn2 = _mix(surface, text, 0.28)
    sel = _mix(base, highlight, 0.30)
    for step in range(31):  # 선택 행 위 글자가 읽힐 때까지 강조색을 덜 섞는다
        if _ratio(text, sel) >= 7:
            break
        sel = _mix(base, highlight, 0.30 * (1 - step / 30))
    text_backgrounds = [base, surface, raised, button, btn2, sel]
    text2 = _readable(_mix(text, surface, 0.18), text, text_backgrounds)
    muted = _readable(_mix(text, surface, 0.40), text, [base, surface, raised])
    # 강조색과 의미 색은 바탕 위 글자로도 쓰므로 4.5 가 되게 글자색 쪽으로 옮긴다. 그 위 글자는 계산 (D061)
    inks = [on_highlight, text, surface, base]
    accent = on_accent = accent2 = highlight
    for step in range(51):
        accent = _mix(highlight, text, step / 50)
        accent2 = _mix(accent, text, 0.2)
        on_accent = _ink(accent, inks)
        if min(_ratio(accent, base), _ratio(accent, surface)) >= 4.5 and min(
            _ratio(on_accent, accent), _ratio(on_accent, accent2)
        ) >= 4.5:
            break
    semantic = {name: _readable(value, text, [base, surface]) for name, value in tokens.items()}
    return {
        "base": base, "surface": surface, "raised": raised, "btn": button, "btn2": btn2,
        "line": line, "line2": line2, "track": line2, "text": text, "text2": text2, "muted": muted, "faint": faint,
        "accent": accent, "accent2": accent2, "on_accent": on_accent, "on_strong": on_accent,
        "sel": sel, "on_sel": text, "ext": _readable(link, text, [base, surface]),
        **semantic, "on_danger": _ink(semantic["danger"], inks),
    }
