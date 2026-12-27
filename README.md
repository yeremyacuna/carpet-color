<div align="center">

# 📁 Carpet Color

**Customize Windows 11 folder icons with colors that fit your workflow.**

A Python desktop application that generates color-tinted folder icons and applies them to selected folders through Windows Explorer metadata.

[![Platform](https://img.shields.io/badge/platform-Windows%2011-0078D4?style=for-the-badge&logo=windows11&logoColor=white)](#getting-started)
[![Language](https://img.shields.io/badge/language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](#tech-stack)
[![License](https://img.shields.io/badge/license-GPL--3.0-3DA639?style=for-the-badge&logo=gnu&logoColor=white)](https://github.com/yeremyacuna/carpet-color/blob/main/LICENSE)
[![Release](https://img.shields.io/badge/release-no%20published%20build-64748B?style=for-the-badge)](https://github.com/yeremyacuna/carpet-color/releases)

[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-6.0.0-2B7A78?style=flat-square)](https://pypi.org/project/customtkinter/)
[![Pillow](https://img.shields.io/badge/Pillow-11.3.0-3776AB?style=flat-square)](https://pypi.org/project/pillow/)
[![tkinterdnd2](https://img.shields.io/badge/tkinterdnd2-0.4.3-64748B?style=flat-square)](https://pypi.org/project/tkinterdnd2/)
[![PyInstaller](https://img.shields.io/badge/PyInstaller-6.22.1-4B5563?style=flat-square)](https://pyinstaller.org/)

[**Source**](https://github.com/yeremyacuna/carpet-color) · [**Issues**](https://github.com/yeremyacuna/carpet-color/issues) · [**Releases**](https://github.com/yeremyacuna/carpet-color/releases)

</div>

---

## 📑 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Preview](#preview)
- [How It Works](#how-it-works)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Using the App](#using-the-app)
- [Project Structure](#project-structure)
- [Safety and Current Limitations](#safety-and-current-limitations)
- [Distribution](#distribution)
- [License](#license)

---

<a id="overview"></a>
## 📋 Overview

**Carpet Color** is a Windows 11 desktop application for customizing folder icons with colors of your choice. It generates a Windows `.ico` file from a base folder image, then applies that icon to a selected folder using the `desktop.ini` mechanism supported by Windows Explorer.

Choose a folder, select one of the preset colors or enter a custom HEX value, preview the result, and apply the generated icon. The interface also includes a folder restoration action, light and dark appearance modes, and adjustable UI scaling.

<a id="features"></a>
## ✨ Features

- **Folder selection:** choose a folder with the Windows folder picker or drag and drop it into the application.
- **Preset color palette:** select from ten built-in colors.
- **Custom HEX colors:** enter a six-digit HEX color value.
- **Icon preview:** preview the tinted folder icon before applying it.
- **ICO generation:** create a multi-resolution `.ico` file from the bundled base PNG using Pillow.
- **Windows Explorer integration:** write `desktop.ini` metadata and set the required file and folder attributes with the Windows `attrib` command.
- **Restore action:** remove the folder customization files created by the current implementation.
- **Appearance settings:** switch between light and dark themes.
- **UI scaling:** choose 90%, 100%, 110%, or 125% widget scaling.

<a id="preview"></a>
## 🖼️ Preview

Application screenshots are not published in the repository yet. Verified Windows 11 screenshots will be added after the current local build has been reviewed and captured.

`assets/base_folder.png` is the source image used to generate folder icons; it is not an application screenshot or the product logo.

<a id="how-it-works"></a>
## 🏗️ How It Works

The application is organized into three main layers:

| Layer | Implementation | Responsibility |
|---|---|---|
| Desktop UI | `src/ui/main_window.py` | Folder selection, color palette, HEX input, preview, appearance and scaling controls |
| Icon generation | `src/core/icon_generator.py` | Tint the base PNG and generate the `.ico` file |
| Windows integration | `src/core/folder_manager.py` | Write `desktop.ini` and manage Windows file and folder attributes |

The current apply flow is:

```text
CustomTkinter UI
      │
      ▼
FolderIconGenerator (Pillow)
      │
      ├── assets/base_folder.png
      │
      ▼
.carpet-color.ico
      │
      ▼
FolderManager
      │
      ├── desktop.ini
      └── Windows attrib command
      │
      ▼
Windows Explorer
```

The generated icon is stored in the selected folder as `.carpet-color.ico`. Windows Explorer reads the folder's `desktop.ini` metadata to display the custom icon. If the icon does not refresh immediately, press **F5** in File Explorer.

<a id="tech-stack"></a>
## 🛠️ Tech Stack

<div align="center">

<table align="center">
<thead>
<tr>
<th align="center">Application</th>
<th align="center">Development Tooling</th>
</tr>
</thead>
<tbody>
<tr>
<td align="center"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" /></td>
<td align="center"><img alt="Git" src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&amp;logo=git&amp;logoColor=white" /></td>
</tr>
<tr>
<td align="center"><img alt="Lucide app-window functional icon for CustomTkinter" src="https://raw.githubusercontent.com/lucide-icons/lucide/d12716834ef2abe45c351e72f023ab69b6738fe2/icons/app-window.svg" width="20" height="20" />&nbsp; **CustomTkinter** <code>6.0.0</code></td>
<td align="center"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&amp;logo=github&amp;logoColor=white" /></td>
</tr>
<tr>
<td align="center"><img alt="Lucide image functional icon for Pillow" src="https://raw.githubusercontent.com/lucide-icons/lucide/d12716834ef2abe45c351e72f023ab69b6738fe2/icons/image.svg" width="20" height="20" />&nbsp; **Pillow** <code>11.3.0</code></td>
<td align="center"><img alt="Lucide package functional icon for PyInstaller" src="https://raw.githubusercontent.com/lucide-icons/lucide/d12716834ef2abe45c351e72f023ab69b6738fe2/icons/package.svg" width="20" height="20" />&nbsp; **PyInstaller** <code>6.22.1</code></td>
</tr>
<tr>
<td align="center"><img alt="Lucide file-input functional icon for tkinterdnd2 drag and drop" src="https://raw.githubusercontent.com/lucide-icons/lucide/d12716834ef2abe45c351e72f023ab69b6738fe2/icons/file-input.svg" width="20" height="20" />&nbsp; **tkinterdnd2** <code>0.4.3</code></td>
<td align="center"></td>
</tr>
<tr>
<td align="center"><img alt="Lucide folder-open functional icon for Windows 11 and File Explorer integration" src="https://raw.githubusercontent.com/lucide-icons/lucide/d12716834ef2abe45c351e72f023ab69b6738fe2/icons/folder-open.svg" width="20" height="20" />&nbsp; **Windows 11 / File Explorer**</td>
<td align="center"></td>
</tr>
</tbody>
</table>

</div>

**Application:** Python 3.10+ is the runtime. CustomTkinter 6.0.0 provides the desktop interface, Pillow 11.3.0 handles image processing and multi-resolution ICO generation, and tkinterdnd2 0.4.3 provides optional drag-and-drop support. Windows 11 and File Explorer are the target environment; folder customization uses the `desktop.ini` mechanism and the Windows `attrib` command.

**Development tooling:** Git and GitHub are used for source control and repository hosting. PyInstaller 6.22.1 is declared in `requirements.txt`, and the source includes bundle-aware resource-path handling. However, an executable build and release package have not been verified or published.

**Icon note:** the five functional pictograms are Lucide icons pinned to [commit d12716834ef2abe45c351e72f023ab69b6738fe2](https://github.com/lucide-icons/lucide/tree/d12716834ef2abe45c351e72f023ab69b6738fe2/icons). They indicate each technology's role and are not presented as official logos of the named libraries or Windows.

<a id="getting-started"></a>
## 🚀 Getting Started

### For End Users

A verified Windows executable has not been published yet, so there is currently no `.exe` available to download.

Once a verified, self-contained Windows release is available:

1. Open [GitHub Releases](https://github.com/yeremyacuna/carpet-color/releases).
2. Download the `.exe` asset from the release.
3. Run the downloaded executable.

A packaged `.exe` is intended to run without requiring a separate Python installation.

### For Developers (Run from Source)

#### Prerequisites

- Windows 11.
- Python 3.10 or newer installed and available from the terminal.
- Git.

#### Clone and Install

Open PowerShell and run:

```powershell
# 1. Clone the repository
git clone https://github.com/yeremyacuna/carpet-color.git
cd carpet-color

# 2. Create a virtual environment
py -m venv .venv

# 3. Activate the environment
.\.venv\Scripts\Activate.ps1

# 4. Install the pinned dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

#### Run from Source

From the repository root, with the virtual environment active:

```powershell
python -m src.main
```

If you prefer not to activate the environment, run the interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m src.main
```

<a id="using-the-app"></a>
## 🖱️ Using the App

1. Launch Carpet Color.
2. Select a destination folder using **Browse** or drag and drop a folder into the drop area.
3. Choose a preset color or enter a custom HEX value.
4. Select **Preview** to inspect the generated folder icon.
5. Select **Apply Color** to write the icon and Windows folder metadata.
6. If File Explorer does not refresh immediately, press **F5**.
7. Use **Restore Folder** to remove the customization files handled by the current implementation.

<a id="project-structure"></a>
## 🗂️ Project Structure

The tree below reflects the files currently visible on the public [`main` branch](https://github.com/yeremyacuna/carpet-color/tree/main), inspected at commit [`d5fcb63`](https://github.com/yeremyacuna/carpet-color/commit/d5fcb6323f3e3b8699cb7ee5d592341e9cb4e3b0). It is a snapshot of the remote repository, not a verified inventory of the newer local working copy.

```text
carpet-color/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── assets/
│   ├── base_folder.png
│   └── logo.ico
├── requirements.txt
└── src/
    ├── __init__.py
    ├── core/
    │   ├── __init__.py
    │   ├── folder_manager.py
    │   └── icon_generator.py
    ├── main.py
    └── ui/
        ├── __init__.py
        └── main_window.py
```

**Remote inventory notes:**

- `.env.example` and `assets/logo.ico` are present in the public tree, but both are currently empty (0 bytes). They are listed for inventory accuracy; neither should be treated as a usable configuration template or application logo.
- Yeremy and Tria have reported that the local working copy is one commit ahead of remote `main` and contains four modified files. The paths and contents of those local changes have not been independently inspected for this correction, so they are intentionally excluded from the tree above.
- This remote tree must not be treated as the definitive structure of the current local working copy.

<a id="safety-and-current-limitations"></a>
## 🔒 Safety and Current Limitations

> **Important:** use disposable test folders only until the restoration behavior has been made safe and independently validated. Do not use the current implementation on personal, system, shared, or production folders.

The public implementation currently has the following limitations:

- Applying a color writes to the selected folder's `desktop.ini`. If a `desktop.ini` already exists, the current code overwrites it; it does not back up or preserve the previous contents.
- The restore operation deletes `desktop.ini` and `.carpet-color.ico` from the selected folder. It does not distinguish an application-created `desktop.ini` from a pre-existing one.
- Applying a color sets the folder's read-only attribute. Restoration clears that attribute instead of restoring its previous state.
- Unicode paths, permission edge cases, and the full apply/restore lifecycle still require independent validation on Windows 11.

These behaviors must be addressed or explicitly accepted before recommending the application for use on non-test folders.

<a id="distribution"></a>
## 📦 Distribution

No official Windows executable or ZIP package is currently published. PyInstaller is listed in the project dependencies, but a reproducible packaging workflow and a Windows 11 release build have not yet been verified.

When a release is ready, downloads will be published on [GitHub Releases](https://github.com/yeremyacuna/carpet-color/releases).

<a id="license"></a>
## 📄 License

Carpet Color is distributed under the **GNU General Public License v3.0**. See the [LICENSE](https://github.com/yeremyacuna/carpet-color/blob/main/LICENSE) file for the complete license text.

---

<div align="center">

**Carpet Color** · A small utility for a more personal Windows desktop.

Made by [@yeremyacuna](https://github.com/yeremyacuna)

</div>
