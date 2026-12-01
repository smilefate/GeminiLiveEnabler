<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="Gemini Live Enabler v2.0: Windows utility for Chrome's built-in Gemini features, with channel detection, flag discovery, and backups">
</p>

<h1 align="center">Gemini Live Enabler for Chrome on Windows</h1>

<p align="center">
  <a href="https://github.com/smilefate/GeminiLiveEnabler/releases"><img src="https://img.shields.io/github/v/release/smilefate/GeminiLiveEnabler?style=flat-square&color=4C8DF6" alt="Latest Release"></a>
  <a href="https://github.com/smilefate/GeminiLiveEnabler/releases"><img src="https://img.shields.io/github/downloads/smilefate/GeminiLiveEnabler/total?style=flat-square&color=2ECC71&label=downloads" alt="Total Downloads"></a>
  <img src="https://img.shields.io/badge/platform-Windows-1A1D24?style=flat-square&logo=windows&logoColor=4C8DF6" alt="Windows">
  <img src="https://img.shields.io/badge/UI-English%20%2F%20TÃ¼rkÃ§e-1A1D24?style=flat-square" alt="English and Turkish interface">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ECC71?style=flat-square" alt="MIT License"></a>
</p>

**Gemini Live Enabler** is a Windows desktop utility for managing Chrome's built-in **Gemini Live (GLIC)** and **Ask Gemini** flags. It detects Chrome Stable, Beta, Dev, and Canary, discovers flags supported by each installed build, and backs up the local files it changes.

> This tool changes local Chrome configuration; it cannot guarantee that Google will make a feature available to a particular account, region, or Chrome build. It is an independent community project and is not affiliated with Google.

<p align="center">
  <a href="./assets/readme/glic-demo.mp4"><img src="./assets/readme/glic-demo-poster.jpg" width="100%" alt="Illustrative Gemini Live Enabler demo showing GLIC disabled, the Ask Gemini toolbar button appearing, and the Gemini panel opening"></a>
</p>

<p align="center"><sub>Illustrative UI mockup; this is not live Chrome footage.</sub></p>

## Quick Start

1. Download **`GeminiLiveEnabler.exe`** from [GitHub Releases](https://github.com/smilefate/GeminiLiveEnabler/releases).
2. Double-click the file; no installer or Python setup is needed.
3. Choose **Enable Gemini Live on All**, or open **Details** to manage one Chrome channel.
4. Confirm the browser-close prompt, then sign in to a Google account in the Chrome profile where you want to use Gemini.

The app closes the target Chrome channel before editing its files. Save any work in that browser first. Since the release executable is not code-signed, Windows SmartScreen may show an **Unknown Publisher** warning; review the source or build the app yourself before choosing whether to run it.

## What It Changes

<p align="center">
  <img src="./assets/readme/workflow.svg" width="100%" alt="Workflow: detect a Chrome channel, discover GLIC flags in chrome.dll, back up and patch local settings, then verify or restore">
</p>

- **Channel-aware changes:** Select Stable, Beta, Dev, or Canary. The app targets the selected channel's Chrome processes rather than closing every Chrome channel.
- **Channel-aware flag choices:** The main editor combines flags discovered across installed Chrome channels; global apply filters choices against each target channel's own catalog. A browser detail editor shows only that channel's discovered flags. Flags unsupported by a specific Chrome build are skipped for that channel. If a DLL catalog cannot be read, only the primary `#glic` option is shown and unverified extras are skipped.
- **Profile, region, and language settings:** Applies GLIC-specific eligibility preferences and sets Chrome region metadata and language to United States / English (en-US) during enable operations. It leaves unrelated browser settings unchanged.
- **Backups and recovery:** Creates `.bak` copies of Chrome `Local State` and profile `Preferences` before changing them. **Disable** explicitly sets the primary `#glic` flag to **Disabled** (`glic@2`); other GLIC flags changed by the app return to their recorded prior values, or to **Default** if they were not previously set. Unrelated flags are retained. **Reset to Default** restores recorded pre-existing GLIC flags and region/language values from the backup; if the backup already uses English (en-US) and the US region, it remains set to English / en-US.
- **Account status:** Shows whether a Google account is present in the detected Chrome profiles.

## New in v2.0

v2.0 fixes compatibility issues caused by Chrome updates and refreshes the interface. It also detects whether GLIC is already active, so you can apply flag changes or disable it without treating every browser as a fresh setup.

| Feature | Details |
| --- | --- |
| Channel-aware flag discovery | Reads each installed channel's `chrome.dll` and lists the GLIC, Spark, and Actor flags supported by that build. |
| Presets and flag editor | Choose **#glic Only**, **Essential**, **Essential + Spark/Actor**, or **All Safe**; search and set individual flags to Default, Enabled, or Disabled. Saving a changed selection while GLIC is active exposes an **Apply Flag Changes** action on the browser detail and main screens. |
| Enable, apply, or disable | Detects an already-enabled `#glic`, applies changed flags on request, and lets you disable GLIC. Unsupported flags are skipped for each channel. |
| Region and language backup | Records the original browser region and language before changing them, so **Reset to Default** can restore those saved values. |
| Profile account alerts | Highlights profiles without a detected Google account. |
| Update notice | Checks the GitHub latest-release redirect no more than once every 24 hours during normal operation. |
| English and Turkish UI | Chooses a default from Chrome's UI language (or Windows language), and lets you switch in the app. |
| Single-instance guard | Prevents a second copy of the utility from running at the same time. |

## Privacy and Limitations

- Chrome profile configuration is read and edited **locally**; the app does not need an API key or Google password.
- The flag editor's custom choices are stored in `%LOCALAPPDATA%\GeminiLiveEnabler\.glic_user_config.json`, not beside the EXE. This keeps the release folder to a single executable while preserving choices between launches.
- No analytics or telemetry code was found in the release source. The app does make limited network requests: it checks GitHub Releases for an update and may download Chrome channel icons from `raw.githubusercontent.com` on first use. These requests do not upload Chrome profile files.
- The app supports Windows and the standard Chrome Stable, Beta, Dev, and Canary install locations. Custom Chrome profiles or nonstandard install paths may not be detected.
- Google account status, server-side eligibility, staged rollouts, and Chrome updates can affect whether Gemini appears. Re-run the app after Chrome updates if needed; a local configuration change is not a service-availability guarantee.

## Frequently Asked Questions

### Should I use a U.S. VPN for Ask Gemini or GLIC?

To use Ask Gemini and other GLIC features, these features must be officially supported by Google in your region, or you must use a U.S.-location VPN service. A VPN is optional and cannot guarantee access: Google's Gemini web app availability is separate from Chrome's built-in GLIC rollout, which can also depend on account eligibility and Chrome version. Check [Google's current country and language availability](https://support.google.com/gemini/answer/13575153?hl=en) and follow applicable Google terms and local laws.

### Does enabling GLIC leave all existing Chrome settings unchanged?

Not entirely: enabling intentionally changes GLIC-related flags, sets Chrome region metadata to the United States, and sets GLIC-related profile language preferences to English (en-US). It leaves unrelated browser settings unchanged. The original files are backed up; use **Restore Backup** for a full file-level rollback. **Disable** sets the primary `#glic` flag to **Disabled** (`glic@2`) and returns other app-changed GLIC flags to their recorded prior values, or to **Default** when they had no prior value. **Reset to Default** restores recorded original GLIC, region, and language values from the backup. Neither is a substitute for restoring the complete backup.

The executable is written to `dist\GeminiLiveEnabler.exe`. PyInstaller builds are platform-specific, so create the Windows release on Windows.

## License

Released under the [MIT License](LICENSE).
