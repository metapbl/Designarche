// Arche Light/Dark theme @VERSION@ for Rust. Copyright (c) 2026 metapbl. MIT License.
// Values only: pure code with no OS calls, std only. The app reads the system colors and paints its controls.
// `derive` computes the same colors as the PySide6 theme's `derive` for the same input.
#![allow(dead_code, reason = "an app uses only part of the theme")]

/// An sRGB color.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rgb {
    pub r: u8,
    pub g: u8,
    pub b: u8,
}

impl Rgb {
    #[must_use]
    pub const fn new(r: u8, g: u8, b: u8) -> Self {
        Self { r, g, b }
    }
}

/// The system colors `derive` reads. Same roles as the Qt palette the `PySide6` theme reads.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct System {
    /// Window background (Qt Window).
    pub surface: Rgb,
    /// Input and list background (Qt Base).
    pub base: Rgb,
    /// Text (Qt `WindowText`).
    pub text: Rgb,
    /// Button background (Qt Button).
    pub button: Rgb,
    /// System accent (Qt Highlight).
    pub highlight: Rgb,
    /// Text on the accent (Qt `HighlightedText`).
    pub on_highlight: Rgb,
    /// Link (Qt Link).
    pub link: Rgb,
    /// Disabled text (Qt disabled `WindowText`).
    pub faint: Rgb,
}

impl System {
    /// Windows light, as Qt (Fusion) reads it. Replace `highlight` and `link` with the user's accent.
    pub const LIGHT: System = System {
        surface: Rgb::new(0xf0, 0xf0, 0xf0),
        base: Rgb::new(0xff, 0xff, 0xff),
        text: Rgb::new(0x00, 0x00, 0x00),
        button: Rgb::new(0xf0, 0xf0, 0xf0),
        highlight: Rgb::new(0x00, 0x78, 0xd4),
        on_highlight: Rgb::new(0xff, 0xff, 0xff),
        link: Rgb::new(0x00, 0x3e, 0x92),
        faint: Rgb::new(0x78, 0x78, 0x78),
    };
    /// Windows dark, as Qt (Fusion) gives it. Replace `highlight` and `link` with the user's accent.
    pub const DARK: System = System {
        surface: Rgb::new(0x1e, 0x1e, 0x1e),
        base: Rgb::new(0x2d, 0x2d, 0x2d),
        text: Rgb::new(0xff, 0xff, 0xff),
        button: Rgb::new(0x3c, 0x3c, 0x3c),
        highlight: Rgb::new(0x00, 0x78, 0xd4),
        on_highlight: Rgb::new(0xff, 0xff, 0xff),
        link: Rgb::new(0x99, 0xeb, 0xff),
        faint: Rgb::new(0x9d, 0x9d, 0x9d),
    };
}

/// Every color name of the theme. Same names as the `PySide6` theme.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Colors {
    pub base: Rgb,
    pub surface: Rgb,
    pub raised: Rgb,
    pub btn: Rgb,
    pub btn2: Rgb,
    pub line: Rgb,
    pub line2: Rgb,
    pub track: Rgb,
    pub text: Rgb,
    pub text2: Rgb,
    pub muted: Rgb,
    pub faint: Rgb,
    pub accent: Rgb,
    pub accent2: Rgb,
    pub on_accent: Rgb,
    pub on_strong: Rgb,
    pub sel: Rgb,
    pub on_sel: Rgb,
    pub ext: Rgb,
    pub danger: Rgb,
    pub on_danger: Rgb,
    pub success: Rgb,
    pub success2: Rgb,
    pub warn: Rgb,
}

// Sizes in device-independent pixels (multiply by DPI / 96). No font sizes: use the system font.
pub const BORDER: i32 = 1;
/// Focus ring width. Shrink the padding by one while it shows, to keep the size.
pub const FOCUS_RING: i32 = 2;
pub const BUTTON_RADIUS: i32 = 6;
pub const BUTTON_PADDING_Y: i32 = 6;
pub const BUTTON_PADDING_X: i32 = 14;
pub const INPUT_RADIUS: i32 = 4;
pub const INPUT_PADDING_Y: i32 = 4;
pub const INPUT_PADDING_X: i32 = 8;
pub const CARD_RADIUS: i32 = 6;
pub const BAR_RADIUS: i32 = 3;
pub const BAR_HEIGHT: i32 = 6;
pub const ROW_HEIGHT: i32 = 22;

// Base values for the semantic colors; `derive` adjusts them to 4.5:1 on the current background.
@TOKENS@

fn luminance(c: Rgb) -> f64 {
    let channel = |v: u8| {
        let c = f64::from(v) / 255.0;
        if c <= 0.039_28 {
            c / 12.92
        } else {
            ((c + 0.055) / 1.055).powf(2.4)
        }
    };
    0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b)
}

/// Contrast ratio (WCAG).
#[must_use]
pub fn ratio(a: Rgb, b: Rgb) -> f64 {
    let (la, lb) = (luminance(a), luminance(b));
    let (hi, lo) = if la >= lb { (la, lb) } else { (lb, la) };
    (hi + 0.05) / (lo + 0.05)
}

#[expect(
    clippy::cast_possible_truncation,
    clippy::cast_sign_loss,
    reason = "the result stays within 0..=255"
)]
fn mix_channel(a: u8, b: u8, t: f64) -> u8 {
    // Python round() rounds half to even; match it so the colors equal the PySide6 theme's
    (f64::from(a) + (f64::from(b) - f64::from(a)) * t).round_ties_even() as u8
}

/// `a` moved toward `b` by `t` (0..=1).
#[must_use]
pub fn mix(a: Rgb, b: Rgb, t: f64) -> Rgb {
    Rgb {
        r: mix_channel(a.r, b.r, t),
        g: mix_channel(a.g, b.g, t),
        b: mix_channel(a.b, b.b, t),
    }
}

fn step(i: u32, of: u32) -> f64 {
    f64::from(i) / f64::from(of)
}

/// The first color from `start` toward `toward` that reaches `minimum` on every background.
fn readable(start: Rgb, toward: Rgb, backgrounds: &[Rgb], minimum: f64) -> Rgb {
    for i in 0..=50 {
        let candidate = mix(start, toward, step(i, 50));
        if backgrounds
            .iter()
            .all(|&bg| ratio(candidate, bg) >= minimum)
        {
            return candidate;
        }
    }
    toward
}

/// The candidate that reads best on `background` (the first one on a tie).
fn ink(background: Rgb, candidates: &[Rgb]) -> Rgb {
    let mut best = candidates[0];
    for &c in &candidates[1..] {
        if ratio(c, background) > ratio(best, background) {
            best = c;
        }
    }
    best
}

/// A high contrast theme has only a few colors: no mixed tones, semantic colors drawn in the text color.
fn high_contrast_colors(system: &System) -> Colors {
    let System {
        surface,
        base,
        text,
        button,
        highlight,
        on_highlight,
        link,
        faint,
    } = *system;
    Colors {
        base,
        surface,
        raised: surface,
        btn: button,
        btn2: text,
        line: text,
        line2: text,
        track: text,
        text,
        text2: text,
        muted: text,
        faint,
        accent: highlight,
        accent2: highlight,
        on_accent: on_highlight,
        on_strong: on_highlight,
        sel: highlight,
        on_sel: on_highlight,
        ext: link,
        danger: text,
        on_danger: surface,
        success: text,
        success2: text,
        warn: text,
    }
}

/// Every color name from the system colors. With `high_contrast`, uses the system colors as they are.
#[must_use]
pub fn derive(system: &System, high_contrast: bool) -> Colors {
    if high_contrast {
        return high_contrast_colors(system);
    }
    let System {
        surface,
        base,
        text,
        button,
        highlight,
        on_highlight,
        link,
        faint,
    } = *system;
    // Mixed tones go from the background toward the text
    let (raised, line, line2) = (
        mix(surface, text, 0.06),
        mix(surface, text, 0.12),
        mix(surface, text, 0.24),
    );
    let btn2 = mix(surface, text, 0.28);
    let mut sel = mix(base, highlight, 0.30);
    for i in 0..=30 {
        // Mix in less accent until the text on a selected row reads
        if ratio(text, sel) >= 7.0 {
            break;
        }
        sel = mix(base, highlight, 0.30 * (1.0 - step(i, 30)));
    }
    let text2 = readable(
        mix(text, surface, 0.18),
        text,
        &[base, surface, raised, button, btn2, sel],
        4.5,
    );
    let muted = readable(
        mix(text, surface, 0.40),
        text,
        &[base, surface, raised],
        4.5,
    );
    // The accent is also text on the background: move it toward the text until 4.5, then pick the text on it
    let inks = [on_highlight, text, surface, base];
    let (mut accent, mut accent2, mut on_accent) = (highlight, highlight, highlight);
    for i in 0..=50 {
        accent = mix(highlight, text, step(i, 50));
        accent2 = mix(accent, text, 0.2);
        on_accent = ink(accent, &inks);
        if ratio(accent, base).min(ratio(accent, surface)) >= 4.5
            && ratio(on_accent, accent).min(ratio(on_accent, accent2)) >= 4.5
        {
            break;
        }
    }
    let semantic = |token: Rgb| readable(token, text, &[base, surface], 4.5);
    let danger = semantic(DANGER);
    Colors {
        base,
        surface,
        raised,
        btn: button,
        btn2,
        line,
        line2,
        track: line2,
        text,
        text2,
        muted,
        faint,
        accent,
        accent2,
        on_accent,
        on_strong: on_accent,
        sel,
        on_sel: text,
        ext: readable(link, text, &[base, surface], 4.5),
        danger,
        on_danger: ink(danger, &inks),
        success: semantic(SUCCESS),
        success2: semantic(SUCCESS2),
        warn: semantic(WARN),
    }
}

#[cfg(test)]
mod tests {
    use super::{derive, Colors, Rgb, System};

    // Expected values from the PySide6 theme's derive for the same input
@TESTS@
}
