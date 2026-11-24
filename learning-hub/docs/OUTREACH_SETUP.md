# macOS Reminders and iMessage setup

Outreach is off until you opt in. Previewing is read-only; a write or message is sent only after you review the preview and click its confirmation.

1. In Learning Hub's **Tutor** view, open **Tutor settings** with the gear icon, then choose **Reminders & iMessage**.
2. Opt in by selecting **Allow Apple Reminders sync** and/or **Allow single-handle iMessage check-ins**. Choose the Reminders list if needed, then click **Save preferences**. iMessage also requires KiroCrew's iMessage integration to be enabled with exactly one configured owner handle.
3. For a first check, click **Preview study Reminders** or **Preview iMessage check-in**. Inspect every reminder or the message and recipient. Close/cancel to stop; the preview does not write or send.
4. A **Dry-Run Preview** is the safe setup check. To perform a **Live Test**, enable the relevant opt-in, generate a fresh preview, inspect it, and click **Confirm & add to Reminders** or **Confirm & send iMessage**. The confirmation preview token expires after five minutes and can be used once. For iMessage, use only your configured owner handle and send a test only when you intend to receive it.
5. If macOS blocks automation, open **System Settings → Privacy & Security → Automation**. Find the app/process shown in the permission prompt (often KiroCrew or its host app) and allow it to control **Reminders** or **Messages** as appropriate. Reopen the preview and retry after granting access.

## Troubleshooting error -1743

`-1743` means macOS denied Apple Events automation access. In **Privacy & Security → Automation**, enable the controlling host app for the target app. If the target is not listed, trigger the action again to produce the macOS permission prompt, then allow it. Quit and reopen Learning Hub after changing permissions. If the host is managed by your organization, its policy may prevent the grant; contact that Mac's administrator. Do not repeatedly confirm a preview while permission is denied; create a fresh preview after access is restored.

If Reminders is unavailable, confirm this is macOS and that the **AppleScript Bridge** shortcut is installed and available to the Shortcuts command-line tool. If iMessage preview is unavailable, check the one-owner-handle KiroCrew configuration and iMessage integration setting. A failed live action should be treated as unconfirmed until Learning Hub reports success.
