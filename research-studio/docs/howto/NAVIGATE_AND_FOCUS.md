# How to navigate the Studio and stay focused

This guide covers the sidebar views, the Jump to dialog, focus mode, appearance and the help dialog. It takes about five minutes. It needs no model, no network and no KiroCrew: everything here also works in the standalone controller, and none of it changes a research record.

## Goal

Move between views and projects quickly, hide distractions while you work, and set the appearance you can read comfortably.

## Before you start

- Open Research Studio, either in KiroCrew (Apps → Research Studio) or from the standalone controller's private URL. See [the tutorial](../TUTORIAL.md), step 0.
- Create or choose a project. Most views need one; without it you see the welcome screen.

## Steps

### Find your way around the sidebar

1. Look at the sidebar. Under **PROJECTS**, the drop-down lists your projects; **＋ New project** creates one, and the pencil button (tooltip **Edit project details**) opens **Refine the project brief**.
2. Below it, the views sit in three groups:
   - **Your workspace**: **Workspace**, **Learn by doing**, **Foundations & practice**, **Learning record**.
   - **The investigation**: **Evidence**, **Documents & review**, **Methods**, **Experiments**, **Research runs**, **Manuscript**.
   - **Studio**: **Improve the harness**, **Reference library**, **Activity & diagnostics**, **Data & recovery**.
3. Choose a view. The breadcrumb in the top bar (**Studio** › view name) and the heading above the page tell you where you are. A number beside **Evidence**, **Experiments**, **Research runs** or **Manuscript** counts that view's records.
4. On a narrow window the sidebar folds away. Use the menu button at the top left (its label reads **Open navigation**) to show it again.

### Jump to a view or project

1. Press **Alt+/**, or choose the search button in the top bar (tooltip **Jump to a view or project (Alt+/)**) or in the sidebar (tooltip **Find a view or project (Alt+/)**).
2. The **Find your next place.** dialog opens. Type into **Find a view or project**, for example *experiments*, *writing* or part of a project name.
3. Choose a result. Jumping only navigates; it never changes research records.

### Use focus mode

1. Choose the focus button at the right of the top bar. Its tooltip reads Enter focus mode, and Exit focus mode once it is on.
2. Choose it again to leave focus mode. The setting is remembered in this browser, together with your appearance choice.

### Change the appearance

1. At the bottom of the sidebar, choose **Appearance** (tooltip **Change appearance**). Each press switches between light and dark.
2. To follow your surroundings instead, open help (next section) and choose **Follow the KiroCrew appearance** inside KiroCrew, or **Follow the system appearance** in the standalone controller.

### Open help and the walkthrough

1. Choose **How it works** in the top bar, or the help button at the bottom of the sidebar (label **Open workspace help**).
2. The **How Research Studio works** dialog lists the steps of a project, explains **What can I do in chat?** and **What happens to unsaved text?**, and lists the shortcuts.
3. Choose **Start guided walkthrough** to take the six-step tour. **Close** keeps your place in it.
4. Choose **Return to my project**, **Close** or press Escape to leave the dialog.

## What you should see

- The active view is highlighted in the sidebar and named in the breadcrumb.
- After **Appearance** the sun or moon icon changes with the palette.
- Help shows **Shortcuts:** Tab and Shift+Tab move through controls, Escape closes a dialog, Alt+/ opens Jump to.
- The footer always reads that model output is provisional and nothing is published automatically.

## Common errors and fixes

- **Alt+/ does nothing** -- the shortcut works only while focus is inside the Studio, no dialog is open and no action is in progress. Click into the page, close any open dialog, then press it again, or use the search button.
- **This view could not be displayed.** -- your records are unchanged. Open another view or reload the app.
- **The Studio stylesheet could not load. Check the served ui/studio.css path; your research records are unchanged.** -- the page is unstyled because the stylesheet did not load. Reload; if it persists, check the app installation ([operations](../OPERATIONS.md)).
- **Appearance does not follow KiroCrew** -- **Appearance** sets an explicit light or dark palette. Choose **Follow the KiroCrew appearance** in help to hand control back.
- **Focus mode or appearance is forgotten after reload** -- they are saved in browser storage. If the browser blocks storage, they reset to the defaults.

## Where to go next

- [Working modes](WORKING_MODES.md)
- [Unsaved drafts](UNSAVED_DRAFTS.md)
- [History and activity reference](HISTORY_ACTIVITY_REFERENCE.md)
- [GUI guide](../GUI_GUIDE.md) and [the tutorial](../TUTORIAL.md)

<!-- Verified against: ui/presentation.mjs:48-68 (GROUPS, VIEW_META); ui/app.mjs:51 (NAV), 61-75 (preferences, applyAppearance), 160, 225-237 (navButton, frame, top bar, sidebar), 415-416 (jump, help dialogs), 561-565 (theme, theme-auto, navigation, focus), 633 (Alt+/); ui/extensions.mjs:1 (EXTRA_NAV) (Research Studio 0.5.1) -->
