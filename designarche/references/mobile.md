# Mobile apps (iOS, iPadOS, Android)

Read this for phone and tablet apps, native (SwiftUI, UIKit, Jetpack Compose, Views) or cross-platform (Flutter, React Native). Use [slop-signs.md](slop-signs.md) as well. A mobile website is a web page: use [web.md](web.md), and this file for touch and screen-size rules.

On mobile the slop signs are a web page squeezed into an app, and one platform's habits shipped to the other. A cross-platform framework still runs on a specific phone: follow that phone's platform.

## Rules

Platform first
- Use the platform's navigation and controls: on iOS a tab bar, navigation stack and the system's sheets and alerts; on Android Material components, the top app bar or navigation bar, and the system Back behavior. Flutter and React Native apps adopt the platform's look on each OS (Cupertino or Material widgets, or adaptive components) rather than one design for both.
- Keep system gestures working: edge-swipe back on iOS, predictive Back on Android. Do not hijack them.
- Respect the safe areas and insets: notch, Dynamic Island, status bar, home indicator, navigation bar and the on-screen keyboard. Inputs stay visible above the keyboard.
- Use the platform's icon set (SF Symbols on iOS, Material Symbols on Android), one style throughout.

Touch and type
- Touch targets at least 44 × 44 pt on iOS and 48 × 48 dp on Android, with space between neighbors. A home screen widget with no room has one exception, below.
- Text follows the system text size: Dynamic Type on iOS, `sp` units on Android. Layouts must not clip or overlap at large sizes; aim to stay usable at 200%.
- iOS body text is 17 pt by default, nothing under 11 pt. Android uses the Material type scale.

Buttons and what is not a button
- What can be pressed is filled; what cannot has no box. A row of gray outlines around buttons, table cells and labels alike leaves people guessing which ones react.
- Secondary buttons and choice chips: a quiet neutral fill with no outline. In a native app use the platform's own (the filled tonal button on Android, the gray or tinted button on iOS). Text inputs are filled too, but in a different color from buttons, such as the page background.
- One main action per screen or sheet gets the accent fill. An action inside a list row may be accent-colored text alone.
- Tables, counts and labels carry no fill, border or button-like corners. The one row or cell that applies to the user may have the selection tint.
- A disabled button loses its fill and keeps only faint text.
- The selected tab or segment shows in more than its fill: bolder text in the primary text color, against secondary text for the rest.
- A button known by its text needs no 3:1 boundary (WCAG 1.4.11), so the fill may be soft, but it has to be visible in light and dark on a real phone. Its text still meets 4.5:1 on the fill. A button with only an icon needs the icon at 3:1.
- The visible button may be lower than its touch target: 36 high inside a 44 or 48 target, the rest transparent.

Color and appearance
- Colors through roles: semantic system colors on iOS, Material color roles on Android, or the app's tokens. Light and dark are both first-class, and contrast holds in both.
- Android 12+ may use dynamic color from the wallpaper; keep a static scheme as fallback.
- Offer higher contrast when the system's Increase Contrast setting is on, if the default colors do not meet it.

Motion and adaptivity
- When Reduce Motion is on, replace slides, zooms and parallax with fades or no animation.
- Tablets get a layout built for their width (size classes, window size classes), not a stretched phone screen. Rotation and split-screen or multi-window must not break the layout.

Home screen widgets
- An Android widget may let the user make its background transparent. If it does: 0 to 100% in steps of 10, 0% (opaque) by default, alpha = 255 × (1 − transparency) rounded, and the settings show the current percentage.
- Only the background and its border fade. Text, icons and fills that carry meaning (a warning, a selected item) stay opaque.
- Widgets meant to match need the same background color as well as the same percentage.
- Contrast on a see-through widget depends on the wallpaper, so no check can guarantee it. Meet the contrast rules at 0%, and say beside the setting that text may be hard to read on some wallpapers. From about 40% even pure white text on a dark widget can fall below 4.5:1, and secondary text falls sooner.
- On iOS the system removes the background in its clear and tinted appearances. Support those instead of adding a transparency setting.
- Refresh and settings buttons on an Android widget use Material's own `refresh` and `settings` icons, unedited, each in an 18 dp box. They are signs people already know, so they look the same in every app. Do not redraw them or resize one to match the other.
- Side by side, the two 18 dp boxes sit 8 dp apart. Get the touch area from padding on the outer sides, not from a wide gap.
- Their touch targets are 48 × 48 dp. If the row has no room, keep the height at 48 dp and narrow only the width, to 36 dp at the least.
- Show the update time with a word that says what it is ("10:08 갱신", "Updated 10:08"). If the whole text does not fit, first narrow the buttons as above, then drop the word and show the time alone ("10:08"). Neither is ever cut off, and the accessibility label always keeps the word. The word means when the app last fetched, so do not use one that claims the data itself is from that time ("as of", "기준").
- The two icons take the primary text color and the update time the secondary text color, so what can be tapped stands out from what is only information. The time may take the warning color when the data is stale.
- The update time is 12 sp, the word in the same size as the digits.
- Where the buttons and the time go, and their order, are each app's own choice.

## Slop signs

Accessibility
- `must-fix` Touch targets under 44 pt (iOS) or 48 dp (Android) — Instead: grow the tappable area to the minimum, even if the icon stays small. Buttons on an Android widget may be 36 dp wide at 48 dp high when the row has no room.
- `must-fix` Text in fixed sizes that ignore Dynamic Type or `sp` scaling, or layouts that clip at large text — Instead: system text styles that scale, and layouts that wrap.
- `must-fix` Icon buttons and images with no accessibility label, so VoiceOver or TalkBack read nothing useful — Instead: a label that says what the control does.
- `must-fix` Content under the notch, status bar, home indicator or keyboard — Instead: honor the safe areas and keyboard insets.
- `must-fix` System back gesture disabled or overridden — Instead: let the platform's back behavior work.

Buttons
- `should-fix` Buttons and non-buttons in the same outlined box (chips, table cells, counts, a disabled button) — Instead: fill what can be pressed and take the box off the rest.

Web or wrong-platform habits
- `should-fix` Web-shaped controls (HTML-style buttons, custom toggles, hover-only hints) — Instead: the platform's native controls.
- `should-fix` iOS patterns on Android or Android patterns on iOS (a floating action button on iOS, an iOS-style back chevron and tab bar on Android) — Instead: each OS's own navigation and controls.
- `should-fix` A hamburger drawer hiding the main destinations of a small app — Instead: a tab bar (iOS) or navigation bar (Android) with the main destinations.
- `should-fix` Mixed icon sets, or emoji standing in for icons — Instead: SF Symbols or Material Symbols, one style.
- `should-fix` Hard-coded hex colors and a dark mode made by inverting colors — Instead: semantic colors or color roles with real dark variants.
- `should-fix` A stretched phone layout on a tablet — Instead: a two-pane or wider layout from the platform's size classes.
- `should-fix` A splash screen with a long animation, or an onboarding carousel before the app does anything — Instead: the system launch screen and the app's real first screen.
- `consider` A custom design that looks the same on both platforms — Instead: shared brand and content, platform-native controls and navigation.

## Check

1. Screenshots of the key screens in every appearance the app supports (light and dark, or the only one), on a phone size and, if the app supports it, a tablet size.
   - If you can run a simulator or emulator, capture from it (Xcode's simulator, the Android emulator, or the framework's test screenshot tooling).
   - If you cannot, ask the user for those screenshots, and judge the rest from the code.
2. Contrast for each text color on its background with `python scripts/contrast.py "<text>" "<background>"`, in both appearances. Check a widget with adjustable transparency at 0%, and report that higher settings were not verified.
   - Look at a widget on a real phone at its narrowest size: the update time is whole, the two icons are easy to make out, and each button is easy to hit.
3. Large text: the largest accessibility text size (iOS) or font scale 200% (Android); nothing clips or overlaps.
4. Screen reader: every control has a label and the reading order makes sense (VoiceOver, TalkBack), as far as you can check from the code or the user's run.
5. Walk the Slop signs above and in slop-signs.md against the screenshots and the code.
6. Optional tools: Xcode Accessibility Inspector and the accessibility audit in UI tests (iOS), Accessibility Scanner and Compose UI tests (Android). Report which ran.
7. Say which device or simulator you ran. Do not claim a pass for a platform you did not run.
