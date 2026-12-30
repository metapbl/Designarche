# Arche Light / Dark theme for the web

Gives a web app, site or browser extension the Arche Light/Dark colors and sizes as one generated CSS file of custom properties. No framework, no script, no fonts, no outside addresses. It holds no rules for controls: the app connects the variables to its own styles.

The colors come from the same calculation as the PySide6 and Rust themes, done once when the file is generated. The rules for a good web screen are in [web.md](web.md); this file only covers the theme.

Paths below are relative to this skill folder: the generator is `scripts/generate.py`. Write `<skill>` for this skill folder's absolute path. The generator needs Python 3.10 or later and nothing else.

## 1. Generate

```text
python "<skill>/scripts/generate.py" "<app root>" --css public/arche.css --accent 0066ff
```

| Option | Meaning |
|---|---|
| `--css` | the file to create, relative to the app root |
| `--accent` | the app's accent color, six hex digits. Without it, a default blue. The generator moves it toward the text color where needed, separately for light and dark, until it reads at 4.5:1 |
| `--scope "#my-panel"` | the selector that holds the variables: `:root` (default), `:host`, one `#id` or one `.class`. See **Inside other sites**. Keep the quotes: `#` starts a comment in some shells |

If the file already exists, it writes nothing and stops. `--force` overwrites. Do not edit the generated file; the next update would undo it.

Browsers do not reliably give a site the system accent color, so the app passes its own. If the app has an accent color already, use that one; if not, ask the user or keep the default.

## 2. Connect it

Load the file before the app's own styles, then point the app's variables at it, a few at a time:

```css
:root {
  --bg: var(--arche-surface);
  --panel: var(--arche-base);
  --ink: var(--arche-text);
  --accent: var(--arche-accent);
  --link: var(--arche-ext);
}
```

If the app uses its accent variable for link text too, give links their own variable as above: `ext` is made for text, while `accent` only just meets 4.5:1 on some backgrounds. `ext` is always a blue, whatever the accent.

Delete the app's own dark value for every variable you connect; the theme switches it. A leftover dark rule keeps overriding the theme.

The file also sets `color-scheme`, so scroll bars and unstyled form controls follow the mode as soon as it loads. Check them if the app did not set `color-scheme` before.

`<meta name="theme-color">` colors the browser's own bar and cannot read variables. If the app has one, give it the `surface` values, which are the same for every accent:

```html
<meta name="theme-color" content="#f0f0f0" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1e1e1e" media="(prefers-color-scheme: dark)">
```

These follow the system only. If the user can choose the mode (section 4), the script that sets `data-theme` must also set the `content` of both tags.

If the app keeps its own background, do not assume the text still reads: the 4.5:1 is computed against `surface` and `base` only. Check each text color on that background with `scripts/contrast.py`.

## 3. Which color goes where

Names are the PySide6 and Rust names with `--arche-` in front and `-` for `_`.

| Element | Normal | Hover | Pressed | Disabled |
|---|---|---|---|---|
| Page | background `surface`, text `text` | | | text `faint` |
| Secondary text, hints | `text2`; less important hints `muted` | | | `faint` |
| Link | `ext`, underlined in running text | | | |
| Button | background `surface`, border `muted`, text `text` | background `raised` | background `line` | background `raised`, border `line`, text `faint` |
| Primary button (and a toggle that is on) | background and border `accent`, text `on-accent` | `accent2` | `accent` | as Button |
| Danger button | background and border `danger`, text `on-danger` | border `text` | | as Button |
| Text input | background `base`, border `muted`, text `text` | | | text `faint` |
| List | background `base`, border `line2` | row `raised` | | text `faint` |
| Selected row | background `sel`, text `on-sel` | | | |
| Card | border `line2`, title `text2` | | | |
| Progress bar | track `line2`, fill `accent`; the percentage beside it, not on it | | | |
| Tooltip | background `raised`, border `line2`, text `text` | | | |
| Status text | `success`, `warn`, `danger` on `base` or `surface`, not on `sel` | | | |

Focus: `:focus-visible { outline: var(--arche-focus-ring) solid var(--arche-accent); outline-offset: 2px; }`.

The table assumes controls on a `surface` page. If the app's cards are filled with `base`, use `surface` as the background of the buttons and text inputs inside them, so that they stand out from the card.

On a web app made for phones, buttons follow "Buttons and what is not a button" in [mobile.md](mobile.md) instead of the Button row above: no visible border, and a soft fill the app defines itself. On `base` cards, `#e4e7eb` in light and `#454545` in dark work: `text` on them is 16.9:1 and 9.6:1, but `muted` in dark falls to 3.9:1, so use `text2` for small text there. Keep a transparent border for high contrast (see below).

`sel` is computed from the accent. With a very pale or very dark accent it can come close to `base`, so look at a selected row and mark it with more than the fill if needed.

`line` and `line2` are for separators. They are too faint to be the only sign of a control, which is why inputs use `muted`.

Sizes: `border`, `focus-ring`, `button-radius`, `button-padding-y`, `button-padding-x`, `input-radius`, `input-padding-y`, `input-padding-x`, `card-radius`, `bar-radius`, `bar-height`, `row-height`. They are desktop sizes; on touch screens the 44 px target in web.md wins. There are no font sizes or families.

## 4. Light and dark

The theme follows the system. To let the user choose, set `data-theme` on the element that holds the variables (`<html>` by default): `light` or `dark`. Remove the attribute to follow the system again; any other value also follows it.

If the app stores the choice, set the attribute in a small script in `<head>`, before the first paint, so that the page does not flash in the other mode.

## 5. High contrast

When the user turns on high contrast (`forced-colors: active`), every color variable becomes a system color, whatever `data-theme` says. Three things are left to the app:

- **Every element filled with `accent`, `accent2`, `sel` or `danger` needs `forced-color-adjust: none`.** Browsers paint a plate in the page color behind text in high contrast, and the text on such a fill disappears into it. The property does nothing outside high contrast:

  ```css
  .primary { background: var(--arche-accent); color: var(--arche-on-accent); forced-color-adjust: none; }
  ```

  Set it on those elements only, never on the page: elsewhere the browser's forced colors are what keeps the app readable.
- **Controls drawn only with background colors** (a switch made of a track and a knob, a color bar) can vanish completely: the browser replaces background colors that are not system colors with the page color. Give them `forced-color-adjust: none` too, with every part in theme variables, for example track `muted`, track when on `accent`, knob `surface`.
- Edges made only of a shadow or a background tint vanish. Give such an element a border (`1px solid transparent` is enough; it becomes visible in high contrast).

Status colors all become the text color, so tell states apart with words or icons as well.

## 6. Inside other sites

A browser extension that draws on other people's pages must not touch those pages. Generate a file for the extension's own element:

- With a shadow root: `--scope :host`, and put the stylesheet inside the shadow root.
- Without one: `--scope "#my-panel"` with the extension's own container id. Inherited styles of the page (font, line height, color) still reach the element, so set them on the container.

Put the block from section 2 on that same element (`:host` or `#my-panel`), not on `:root`: the variables do not exist outside it, so a mapping on `:root` comes out empty.

Load the file only while the element is shown. A stylesheet listed under `content_scripts` in the manifest goes into every page, and a page can detect the extension by creating an element with your id and reading a variable from it. Instead, let the background script read the file and pass its text to the content script, which puts it in a `<style>` inside the element.

Popup and options pages are the extension's own pages: use the default `:root`. An extension with both needs two files.

## 7. Check

1. Light and dark by the system setting, then `data-theme` against it (light on a dark system and the other way round).
2. High contrast in a real browser: Windows Settings > Accessibility > Contrast themes. Read every filled button and selected row, and Tab through the page to see the focus ring. Playwright's `forcedColors: "active"` is a good stand-in on ordinary pages, but on `chrome-extension://` pages it switches the media query without forcing any color, so broken controls look fine there; open the same HTML file through `file://` instead. If scripts draw the page, save the rendered HTML and open that; it shows only the state at that moment.
3. For an extension on another site: open a page, show the element, and confirm that the page's own colors did not change.
4. Everything in the **Check** section of web.md.

## Update

The first line names the version, and the header comment keeps the options the file was made with. To update, run the generator again with the same options and `--force`. Within 2.x the variable names stay; a change to them raises the major version.
