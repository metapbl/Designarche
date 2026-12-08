# Arche Light / Dark theme for Rust

Gives a Rust app the Arche Light/Dark colors and sizes as one generated file of pure Rust: no OS calls, no `unsafe`, no dependencies (std only). It holds no painting code. The app reads a few system colors, passes them in, and paints its own controls with the result.

`derive` computes the same colors as the PySide6 theme (`pyside6-theme.md`) for the same system colors, so a Rust app and a PySide6 app look alike on the same machine. The generated file carries tests that check this.

Paths below are relative to this skill folder: the generator is `scripts/generate.py`, the source is `assets/arche/theme.rs`. Write `<skill>` for this skill folder's absolute path. The generator needs Python 3.10 or later and nothing else.

The built-in base colors are the Windows ones. On another OS, pass that OS's colors in a `System` (see **Inputs**).

## 1. Generate

Pick a place that fits the app's module layout, such as `src/theme.rs`.

```text
python "<skill>/scripts/generate.py" "<app root>" --rust src/theme.rs
```

If the file already exists, it writes nothing and stops. `--force` overwrites. Then add `mod theme;` where the app declares its modules.

Done when: `cargo test` runs the file's tests (names such as `theme::tests::light`) and they pass, and `cargo clippy` adds no warnings. The file is checked against clippy pedantic and `rustfmt`, and starts with `#![allow(dead_code, ...)]` so a binary crate that uses only part of it stays clean.

## 2. Inputs

```rust
use theme::{derive, System};

let mut system = if dark { System::DARK } else { System::LIGHT };
system.highlight = accent; // the user's accent color, if the app reads it
let colors = derive(&system, high_contrast);
```

Read these from the OS. Read only: never change a system setting to get them.

| Input | Windows source | When the app cannot read it |
|---|---|---|
| `dark` | `AppsUseLightTheme` (0 = dark) under `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize` | light |
| `highlight` (accent) | `UISettings.GetColorValue(Accent)` | keep the built-in `#0078d4` |
| `link` | `UISettings` `AccentDark2` in light, `AccentLight3` in dark (the built-in values are these for the default blue accent) | keep the built-in value |
| `high_contrast` | `SystemParametersInfo(SPI_GETHIGHCONTRAST)`, flag `HCF_HIGHCONTRASTON` | false |

In high contrast, build the whole `System` from `GetSysColor` instead of the built-in bases, and pass `high_contrast = true`:

| `System` field | `GetSysColor` index |
|---|---|
| `surface`, `button` | `COLOR_BTNFACE` |
| `base` | `COLOR_WINDOW` |
| `text` | `COLOR_WINDOWTEXT` |
| `highlight` | `COLOR_HIGHLIGHT` |
| `on_highlight` | `COLOR_HIGHLIGHTTEXT` |
| `link` | `COLOR_HOTLIGHT` |
| `faint` | `COLOR_GRAYTEXT` |

`GetSysColor` returns light colors while Windows is in dark mode, so outside high contrast use the built-in `System::DARK`.

Re-read the inputs, call `derive` again and repaint when the settings change: `WM_SETTINGCHANGE` with `"ImmersiveColorSet"` (dark mode, accent), `WM_SYSCOLORCHANGE` and `WM_THEMECHANGED` (high contrast).

In high contrast, keep any light/dark choice in the app's settings but show it disabled with "Changed in system settings", as the PySide6 theme guide does.

## 3. Which color goes where

`Colors` has the same names as the PySide6 theme. This table is the theme's own stylesheet in words; follow it when painting by hand.

| Control | Normal | Hover | Pressed | Focus | Disabled |
|---|---|---|---|---|---|
| Window | background `surface`, text `text` | | | | text `faint` |
| Secondary text, hints | `text2`; less important hints `muted` | | | | `faint` |
| Button | background `surface`, border `muted`, text `text` | background `raised` | background `line` | border `FOCUS_RING` in `accent` | background `raised`, border `line`, text `faint` |
| Primary button (and a toggle that is on) | background and border `accent`, text `on_accent` | `accent2` | `accent` | ring `on_accent` | as Button |
| Danger button | background and border `danger`, text `on_danger` | border `text` | | ring `on_danger` | as Button |
| Text input | background `base`, border `line2`, text `text` | | | border `accent` | text `faint` |
| List | background `base`, border `line2` | row `raised` | | border `accent` | text `faint` |
| Selected list row | background `sel`, text `on_sel` | | | | |
| Card (group) | border `line2`, title `text2`, background the window's | | | | |
| Progress bar | track `line2`, fill `accent`; no text on the bar (put a percentage beside it) | | | | |
| Check box, radio | box `base`, border `muted`; checked: fill `accent`, mark `on_accent` | border `accent`; checked fill `accent2` | | border `FOCUS_RING` in `accent` (`on_accent` when checked) | box `surface`, border `line2`; checked fill `faint` |
| Scroll bar handle | `btn2` | `muted` | | | |
| Tooltip | background `raised`, border `line2`, text `text` | | | | |
| Status text | `success`, `warn`, `danger` on `base` or `surface` | | | | |

Put buttons on `surface`, not on a `base` card: on `base` an enabled button reads like a disabled one. Which of the two is darker is the system's choice.

In high contrast the names collapse to the few system colors (mixed tones and status colors become `text`). Tell states apart with borders, text and icons, never by color alone.

## 4. Sizes

Constants in device-independent pixels; multiply by the window's DPI / 96. There are no font sizes: use the system message font and its size, so the user's text size setting applies.

| Constant | Value | Use |
|---|---|---|
| `BORDER` | 1 | control borders |
| `FOCUS_RING` | 2 | focus border; shrink the padding by 1 while it shows so the size stays |
| `BUTTON_RADIUS`, `BUTTON_PADDING_Y`, `BUTTON_PADDING_X` | 6, 6, 14 | buttons |
| `INPUT_RADIUS`, `INPUT_PADDING_Y`, `INPUT_PADDING_X` | 4, 4, 8 | text inputs |
| `CARD_RADIUS` | 6 | cards and lists |
| `BAR_RADIUS`, `BAR_HEIGHT` | 3, 6 | progress bars |
| `ROW_HEIGHT` | 22 | list rows |

## 5. Check

Look at the app in Windows light, dark and at least one high contrast theme (Aquatic or Desert), and switch while it runs:

1. Every surface follows the mode; no light patch is left in dark.
2. All text reads, including disabled text and text on the accent.
3. The focus ring shows on every control that takes focus.
4. Switching dark mode, the accent or high contrast repaints without a restart.

## Update

The first line names the version (`Arche Light/Dark theme 2.1.0 for Rust`). To update, regenerate with `--force` and run `cargo test` and `cargo clippy`. Within 2.x the names and constants stay; a change to them raises the major version.
