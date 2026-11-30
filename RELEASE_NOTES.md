# Gemini Live Enabler v2.0

This release expands the original Chrome GLIC enabler into a channel-aware configuration utility for Windows.

## Highlights

- Ships as a single-file Windows executable; flag-editor choices are stored in the user's local app data folder, not beside the EXE.
- Detects Chrome Stable, Beta, Dev, and Canary installations.
- Discovers supported GLIC-related flags from each installed `chrome.dll`.
- Adds four flag presets and a searchable three-state flag editor.
- Shows an **Apply Flag Changes** action after saving changed flag preferences for an already active browser.
- Combines installed-channel flag catalogs on the global screen, filters application per target channel, and preserves other-channel preferences when saving from a detail screen.
- Excludes `glic-default-tab-context-setting` and `sync-gemini-threads` from Chrome Beta `159.0.8154.33`, which removes those entries on startup; supporting channels retain them.
- Shows Google account status for detected Chrome profiles.
- Detects the default English or Turkish UI language from Chrome, then Windows; Chrome's own language preferences are left unchanged.
- Prevents multiple copies of the utility from running at the same time.
- Refreshes the Windows icon at common DPI sizes for a sharper taskbar and window icon.
- Checks GitHub Releases for updates with a local 24-hour cache.
- Creates backups before changing Chrome `Local State` and profile `Preferences`.
- Sets GLIC-related Chrome region metadata without changing the browser interface language or profile language preferences.
- Sets the primary `#glic` flag to explicit **Disabled** (`glic@2`) when disabling; other app-changed GLIC flags return to their recorded prior values or to **Default** if not previously set, while unrelated flags are preserved.
- Restores recorded pre-existing GLIC flag values when resetting tool-managed flags.
- Stores flag-editor preferences under the user's local app data folder instead of beside the EXE.

## Before You Run

- Close or save work in the Chrome channel you plan to modify; the app asks to close its target browser before patching.
- The executable is unsigned, so Windows SmartScreen may show an **Unknown Publisher** warning.
- Google may still restrict Gemini by account, region, rollout, or Chrome version. This tool changes local configuration and does not guarantee service availability.

## Recovery

Use **Restore Backup** to restore backed-up Chrome files. **Disable** sets `#glic` to **Disabled** and returns other app-changed GLIC flags to their recorded pre-existing values or to **Default** if they were not previously set. **Reset to Default** restores recorded pre-existing GLIC flag values and removes tool-applied flags; it also clears GLIC state and `Local State` region overrides. These actions are not substitutes for **Restore Backup**, which restores the complete backed-up files. Current v2.0 enable/disable operations do not change Chrome's interface language or profile language preferences.

## Build

The source build instructions are in [README.md](README.md#run-or-build-from-source).
