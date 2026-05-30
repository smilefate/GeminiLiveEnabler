# Gemini Live Enabler 🚀

> A lightweight GUI utility to forcefully enable Google Chrome's region-locked built-in AI (GLIC) and Gemini Live features on Windows.

![Release](https://img.shields.io/github/v/release/smilefate/GeminiLiveEnabler?style=flat-square)
![Platform](https://img.shields.io/badge/platform-Windows-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

## 📌 The Problem
Google restricts its latest built-in AI capabilities (like "Ask Gemini" and GLIC) in specific regions. This tool bypasses these restrictions by patching the internal configurations of **Google Chrome and its official variants (Stable, Beta, Dev, Canary)**.

## ✨ Features
* **Standalone Execution:** No installation required. Just download the release `.exe` and run it with a single click.
* **Auto-Backup:** Automatically creates a backup of your original files (`.bak`) before making any modifications.
* **Multi-Variant Support:** Works with Chrome Stable, Beta, Dev, and Canary.

## 💡 Usage Tip (Important)
Chrome's background updater may silently revert the region settings back to your physical location during future updates. To maintain permanent access to GLIC and Gemini Live features, using a **US-based VPN** is recommended. If features disappear after an update, simply run this tool again.

## 📸 Screenshots

| Main Dashboard | Details & Configuration |
| :---: | :---: |
| <img src="assets/main.png" width="400"> | <img src="assets/details.png" width="400"> |

## ⚠️ Security Notice (False Positives)
This tool is compiled using PyInstaller as a standalone executable. Because it patches internal browser files, **Windows Defender or SmartScreen may flag it as a False Positive (e.g., "Unknown Publisher").**

* **To Run:** Click `More info` ➔ `Run anyway`.
* The codebase is 100% open-source. You can inspect the Python scripts and compile the `.exe` yourself.
