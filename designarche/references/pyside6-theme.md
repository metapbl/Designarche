# Arche Light / Dark theme for PySide6

Applies or updates the Arche Light/Dark theme in a PySide6 desktop app or a PyInstaller exe/app project on Windows or macOS. The theme follows the system colors and high contrast: it reads every color from the OS palette at runtime and holds no fixed light or dark colors of its own.

The app gets only one theme file (default `ui/theme.py`). The check, radio and arrow icons are drawn in the current colors into a temporary folder at runtime, which the theme removes when the app exits. Nothing in the app names this skill or its source folder, so the file reads as part of the app.

Paths below are relative to this skill folder: the generator is `scripts/generate.py`, the theme source is `assets/arche/`. Write `<skill>` for this skill folder's absolute path when you run a command from the app.

Targets: Python 3.10 or later, PySide6 6.8 or later. Detecting high contrast needs PySide6 6.10 or later; below that the theme still follows the system palette but cannot tell high contrast apart. If the app uses another GUI toolkit, stop and tell the user. If a low PySide6 pin has to be raised, ask before raising it.

`python` below is the app's virtual-environment Python: `venv\Scripts\python` on Windows, `venv/bin/python` on macOS and Linux.

Apps with this theme have been checked on macOS 26 in an Intel virtual machine, not on a physical Mac. The macOS screenshot commands in step 5 come from documentation. The first time you use them, report the results together with that fact.

If the app already has a theme file with `Arche Light/Dark` or the older `Graphite/Paper` near its first line, go to **Update** at the end.

## 1. Generate

Look at the app's layout and choose where the theme file goes. Follow folders the app already has, such as `ui/`.

```text
python "<skill>/scripts/generate.py" "<app root>" --theme ui/theme.py
```

If the theme file already exists, it writes nothing and stops. If that file is other app code, pick another path or ask the user. `--force` overwrites.

Done when: run from the app root, `python -c "from ui import theme; print(sorted(theme.TOKENS))"` prints `['danger', 'success', 'success2', 'warn']` (adjust the import if you changed the path).

## 2. Connect

Call it right after creating the `QApplication`, before creating any window.

```python
from ui import theme
theme.apply_theme(app, mode)  # "system" / "dark" / "light"
```

- Remove `app.setStyle(...)`, hand-made `QPalette`s and any app-wide `app.setStyleSheet`; they fight the module. Move app-specific rules into the window's own QSS.
- If the app has a settings store, save `mode` there (see **Settings**). If not, fix it to `"system"` and tell the user.
- `theme.color()` and `theme.qss()` have no colors before `apply_theme` runs and raise `KeyError`. Tests that build windows need it too: give them one helper that creates the `QApplication` and calls `apply_theme`. A test that builds windows in a child process needs the same call inside that process.

Done when: the app starts and the console shows no `Could not parse stylesheet` warning.

## 3. Move hard-coded colors

Search with a regular expression, case-insensitive, over `*.py`, `*.qss` and `*.ui`, excluding the theme file. When running `rg` in a shell, always pass the path `.` (without it, rg waits on standard input).

```text
#[0-9a-fA-F]{3,8}\b|(rgba?|hsla?|hsva?)\(|QColor\(|QPalette\b|Qt\.(GlobalColor\.)?[a-zA-Z]*(white|black|red|green|blue|cyan|magenta|yellow|gray)\b|(color|background|border[a-z-]*)\s*:[^;"']*\b(white|black|red|green|blue|cyan|magenta|yellow|orange|purple|pink|brown|gray|grey|silver|navy|teal)\b
```

Issue numbers such as `#123` match too, so read each hit. Replace each color with the color name of the same role (**Color names**).

- In QSS strings write `@name` and wrap the string in `theme.qss(...)`. For `QColor` and `QPainter`, use `QColor(theme.color("name"))`.
- A window or widget that paints its own colors collects that code in one method and connects the method to `theme.notifier.changed`. A custom `paintEvent` connects `self.update`. A lambda that captures a widget raises `RuntimeError` when the theme changes after the widget is deleted, so use a method.
- Rules the shared style already covers (buttons, inputs, scroll bars, and so on) are deleted, not moved. Emphasized buttons get `setProperty("role", "primary")`, destructive ones `"danger"` (**Button roles**).
- The shared style sets list rows to 22 px. Only if the app needs another height, set `::item { height: ...; }` in the window QSS.
- For text use `text` and `text2`, and `muted` only on `base`, `surface` or `raised`. Keep `faint` out of normal text.
- Leave data colors (chart series, user-picked colors, logos) as they are, and list them for the user.

Done when: every remaining search hit is in the "left as is" list or is not a color, and every window that calls `theme.qss` or `theme.color` has its repaint method connected to `notifier.changed`.

## 4. Add to the spec

If the app uses PyInstaller, the spec needs no data files for the theme. If `excludes` lists `qsvg` or `PySide6.QtSvg`, remove it; the SVG plugin draws the check marks. If an older version added an icon folder to `Analysis(datas=[...])`, remove that line.

If there is no spec and the user wants an executable, create one with `pyi-makespec --windowed main.py`. On macOS `--windowed` adds the `BUNDLE` block that builds the `.app`. Build on each OS for that OS.

Done when: the spec does not exclude `qsvg` and has no theme icon folder.

## 5. Check with screenshots

Insert this temporarily right before `app.exec()`. Replace `window` with the app's main window.

```python
import os
if os.environ.get("THEME_SHOT"):  # temporary: remove after checking
    from pathlib import Path
    from PySide6.QtCore import QTimer
    def _shots():
        for mode in ("dark", "light"):
            theme.apply_theme(app, mode)
            app.processEvents()
            window.grab().save(str(Path(os.environ["THEME_SHOT"]) / f"{mode}.png"))
        app.quit()
    QTimer.singleShot(500, _shots)
```

Create an output folder, put its absolute path in the `THEME_SHOT` environment variable, and run both the source and the build. With a spec, build with `pyinstaller --noconfirm <app>.spec`.

- Windows onedir: `dist\<app>\<app>.exe`
- macOS: run `dist/<app>.app/Contents/MacOS/<app>` directly from a terminal. Launched from Finder, the environment is reduced and the screenshots do not run.

Open the PNGs and look at both themes: the check marks, text against its background, and any color left over from the previous theme after switching. If the check marks are empty in the build, the `qsvg` plugin is missing; look for `*qsvg*` in the build folder.

The screenshot covers the main window only. Dialogs, menus and the title bar are not captured.

Capture a window that is shown and active, as the code above does. A window grabbed off screen (for example with `WA_DontShowOnScreen`) paints as inactive, so its menu bar text comes out in the disabled gray.

On Windows, also turn on a high-contrast theme (Settings > Accessibility > Contrast themes, for example Aquatic and Desert) and look at the running app: backgrounds and text use the contrast colors and the app's dark/light choice is disabled. The screenshot code cannot switch high contrast, so ask the user to do it if you cannot.

When done, remove the temporary code and **build again**, or the shipped build keeps it.

Done when: you have looked at both PNGs from both the source and the build and sent them to the user, the app code has no `THEME_SHOT`, and you rebuilt after removing it. Say which screens were not captured and which OS was not run.

## 6. Tests

Run the project's tests and linter. Tests that asserted color strings switch to `theme.color(...)`.

Under `QT_QPA_PLATFORM=offscreen` (common in CI) the platform has no color scheme, so `apply_theme(app, "dark")` does not change the palette and `theme.current()` stays whatever the platform gives. Do not assert `current()` after a mode switch there; assert the mode your code passed to `apply_theme`. For the same reason, screenshots meant to show dark and light (for example in a README) must be drawn on the real Windows or macOS platform, not offscreen; they then carry that machine's accent color.

Done when: you report the results as printed.

## Update

1. Compare the version in the theme file's header with `__version__` in `assets/arche/__init__.py`. If they match, stop.
2. Generate the new version into an empty temporary folder with the app's `--theme`, and compare it with the app's theme file. The difference mixes changes in the theme with edits made in the app; if the skill came from a git repository, read its history alongside. Tell the user about direct edits in the app, and move app-specific rules into window QSS.
3. Generate again at the app root with `--force`.
4. From 1.x (Graphite/Paper) to 2.x: the generator no longer takes `--icons`; delete the old icon folder and its spec line (step 4), and every other place that names it: package data in `pyproject.toml`, `setup.cfg` or `MANIFEST.in`, and license or third-party notices (which also carry the old theme name). Color names stay the same, so window QSS keeps working; colors now come from the system, so expect the screens to look different. Add the high-contrast handling in **Settings**.
5. Run steps 5 and 6.

Done when: the header version matches the source, no old icon folder is left, and steps 5 and 6 are done.

## Using colors in window code

Write colors as `@name`, never as values. An unknown name raises `KeyError`. A window that has its own QSS must repaint on a theme change.

```python
class MyDialog(QDialog):
    def __init__(self):
        super().__init__()
        theme.notifier.changed.connect(self._apply_style)
        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet(theme.qss("QLabel#hint { color: @muted; }"))
```

Connect a method of the window as above; deleting the window also drops the connection. `notifier.changed` fires only when the colors actually change (mode switch, system dark/light, high contrast on or off, another contrast theme, a new accent color), not on the first apply or when nothing changed. The shared widget style and the palette are repainted by the module and need no connection.

One color value: `theme.color("accent")`. Whether the current colors are dark or light: `theme.current()`. Whether high contrast is on: `theme.high_contrast()`.

## Button roles

```python
btn.setProperty("role", "primary")  # primary / secondary / danger; secondary when unset
```

If you change the role after the button is shown, also call `btn.style().unpolish(btn); btn.style().polish(btn)`.

- An enabled default button is outlined: `surface` background, a strong `muted` outline and `text` lettering. Only disabled buttons are filled gray (`raised` background, `faint` lettering, `line` outline), following the Windows 11 convention that a gray fill reads as "cannot press". Filled colors are only for `primary`, `danger` and checked toggle buttons (`setCheckable(True)`).
- Keyboard focus shows as a 2 px ring (`accent` on default buttons, check boxes and radio buttons; `on_accent` or `on_danger` on filled buttons). Padding shrinks by the same amount, so the button keeps its size.
- Buttons, check boxes and radio buttons take focus from Tab only, as on Windows 11 (`apply_theme` changes Qt's default `StrongFocus` to `TabFocus`), so a clicked button keeps no ring. A button that must take focus on click sets a policy other than `StrongFocus` itself, such as `ClickFocus`.
- Outside dialogs, a focused `QPushButton` also presses on Enter (Qt's default is Space only). Inside dialogs Qt's default-button and `autoDefault` rules apply unchanged.
- Buttons are drawn on `surface`, so place them on `surface` too. On a card painted `base` (white in light mode) an enabled button reads as a gray fill, which looks disabled. The system decides which of the two is darker: on Windows dark `surface` is darker than `base`, so do not assume `base` is the darker or lighter one.
- A window's style sheet beats the application style sheet regardless of selector specificity. Restyling `QPushButton` in window QSS also overrides the role buttons, so leave button shapes to the shared style.

## Help window

The layout and behavior rules are in [desktop.md](desktop.md) (**Help window**). In PySide6 with this theme:

- `setDefault(True)` only decides what Enter presses. Leave Close in the default style unless the app's other windows fill theirs; a filled one also needs the role: `box.button(QDialogButtonBox.StandardButton.Close).setProperty("role", "primary")`.
- `QTextBrowser` fixes link colors when `setHtml` runs. Connect `theme.notifier.changed` to a method that calls `setHtml` again with the selected topic.
- To put the text on the window background, use `theme.qss("QTextBrowser { background: @surface; border: none; }")` on the browser itself.
- `QMenu` hides the tooltips of its items; call `menu.setToolTipsVisible(True)` if they describe the commands.
- On macOS, Qt 6.11.3 did not register the Help menu with the system, so Shift+Cmd+/ did nothing. Qt has no call for it: once the window is active, find the menu in `NSApp.mainMenu` by its current title and pass it to `NSApp`'s `setHelpMenu:` through the Objective-C runtime (`ctypes` is enough). Check the shortcut on a real Mac, also after a language change; offscreen tests do not catch this.
- On macOS, set F1 as the shortcut of the Help menu item (`action.setShortcut`); a `QShortcut` on the window did not fire on macOS 13. Do not set both: with the same key in two places, neither runs.

## Color names

Every color comes from the OS palette when the theme applies; none is fixed. `surface` `base` `text` `btn` are the palette's window, input, text and button colors. Mid tones (`raised` `line` `line2` `btn2` `track` `text2` `muted`) are blends between `surface` and `text`. `accent` and `ext` start from the system highlight and link colors, and `danger` `success` `success2` `warn` from base values in the theme; each is moved toward `text` until it reaches 4.5:1 on `base` and `surface`. Text on filled colors (`on_accent` `on_danger`) is whichever palette color reads best.

In high contrast nothing is blended or adjusted: mid tones and the semantic colors become `text`, backgrounds become `surface`, and `accent` `sel` `on_accent` `on_sel` `ext` `faint` are the system's highlight, highlighted text, link and disabled text colors. Mark meaning with text or an icon, not color alone.

Contrast follows WCAG; normal text needs at least 4.5:1.

| Name | Use | Keep to |
|---|---|---|
| `base` `surface` `raised` | input and list background / window background / headers | |
| `line` `line2` | weak / strong borders | outlines on a white `surface` (group boxes, cards, lists) use `line2` |
| `btn` `btn2` | palette Button / scroll bar handle | the shared button QSS no longer uses them |
| `track` | background of bars the app draws | shared progress and slider grooves use `line2` (light `track` disappears on white) |
| `sel` `on_sel` | selected list row background / its text | |
| `text` `text2` | body / secondary text | on any background |
| `muted` | descriptions, status text | on `base` `surface` `raised` only, never on `btn` `btn2` |
| `faint` | disabled text only (the system's disabled text color) | **never normal text**; empty-state hints use `muted` |
| `accent` `accent2` | emphasis / hover | `accent` text only on `base` `surface` |
| `on_accent` `on_danger` | text on `accent` `accent2` / on `danger` | |
| `danger` | destructive buttons, error text | text only on `base` `surface` |
| `on_strong` | large text and icons on `accent` | same color as `on_accent` |
| `success` `success2` `warn` | bars, icons, status text | text only on `base` `surface` |
| `ext` | links, file extensions and similar secondary emphasis | same as `accent` text |

Progress bars hide their text, because no text color reads on both `line2` and `accent`; put the percentage in a `QLabel` next to it.

## Settings

The app chooses where and under which key to store the mode; the module only takes the `mode` string.

```python
settings = QSettings("MyCompany", "MyApp")
theme.apply_theme(app, settings.value("theme_mode", "system"))

def on_mode_selected(mode: str) -> None:  # e.g. from radio buttons in a settings window
    settings.setValue("theme_mode", mode)
    theme.apply_theme(QApplication.instance(), mode)
```

Unknown values behave like `"system"`.

`dark` and `light` ask the OS for that scheme's colors, so the app can be light while the system is dark. When high contrast is on, the OS colors win over the stored mode; the mode is kept and comes back when high contrast is turned off. Disable the app's dark/light choice meanwhile and say why:

```python
def sync_mode_choice() -> None:  # connect to theme.notifier.changed and call once at start
    for radio in mode_radios:
        radio.setEnabled(not theme.high_contrast())
    contrast_note.setVisible(theme.high_contrast())  # e.g. "High contrast is on. Change it in system settings."
```

When the choice is a menu of checkable actions in a `QActionGroup`, disable the group and show the reason as a disabled action at the top:

```python
def sync_mode_choice() -> None:
    on = theme.high_contrast()
    mode_group.setEnabled(not on)
    contrast_note_action.setVisible(on)  # a disabled QAction above the mode actions
    contrast_note_separator.setVisible(on)
```
