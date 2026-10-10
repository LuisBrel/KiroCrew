# iPhone, iPad and input conventions

## Adapt available space, not device names
Use layout proposals, size classes and measured content needs. Avoid `UIScreen.main.bounds` as a layout source; a view may occupy a resizable window. Start the bounded V1 with a native stack and readable content width. A split-view editor is a later deliberate navigation decision, not a compulsory dashboard. [D10: iPad design](https://developer.apple.com/videos/play/wwdc2025/208/).

A row can use horizontal composition at regular text sizes and stack metadata at accessibility sizes. Prose has a comfortable maximum width; photo grids can use the rest of a large window when there is genuine useful content. Let columns collapse without losing selection, scroll position, draft data or first responder.

## Safe areas and scrolling
Let navigation and scrolling cooperate. Use system toolbars and `safeAreaInset` for a custom persistent accessory rather than absolute offsets. Test keyboard appearance and interactive dismissal, software and hardware keyboards, bottom home indicator, camera presentation and share popovers. Avoid covering the last form field or primary action.

## Input parity
Every drag, swipe or gesture needs a discoverable menu/button equivalent where necessary. Native Buttons supply keyboard/assistive semantics; a custom `onTapGesture` on a card does not. Give key actions purposeful shortcuts on iPad where supported. Keep focus visible. Context menus supplement, not replace, core actions. Respect platform Back and Escape/dismiss conventions.

## Direction and localization
Use leading/trailing instead of left/right for layout. Use FormatStyle and String Catalogs, pluralization, localized measurement/date/number conventions and descriptive translator comments. Avoid concatenating a sentence from styled fragments. RTL previews exercise geometry, not translation correctness: test real translated text and mixed direction filenames separately.

## Acceptance fixtures
Compact phone with a long client/site name; largest text with all error messages; narrow and wide iPad windows; hardware keyboard focus; RTL notes with Latin serial numbers; long German labels; non-Latin report text; users canceling media selection. No clipping fix by blanket `minimumScaleFactor` or `.dynamicTypeSize(...limited range...)`.

We have not executed these states on native Apple runtimes. The review matrix records them as pending until evidence exists.
