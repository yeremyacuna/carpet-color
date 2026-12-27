<div align="center">

<img src="assets/branding/banners/github-readme-banner.png" width="100%" alt="Carpet Color — Make every folder yours." />

# Carpet Color

**Customize Windows 11 folder icons with colors that fit your workflow.**

A Python desktop application that generates color-tinted folder icons and applies them to selected folders through Windows Explorer metadata.

[![Platform](https://img.shields.io/badge/Platform-Windows%2011-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48ZyBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMCAwaDd2N0gwek05IDBoN3Y3SDl6TTAgOWg3djdIMHpNOSA5aDd2N0g5eiIvPjwvZz48L3N2Zz4%3D)](#getting-started)
[![Language](https://img.shields.io/badge/language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](#tech-stack)
[![License](https://img.shields.io/badge/license-GPL--3.0-3DA639?style=for-the-badge&logo=gnu&logoColor=white)](https://github.com/yeremyacuna/carpet-color/blob/main/LICENSE)
[![Release](https://img.shields.io/badge/Release-Not%20Published-64748B?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48ZyBmaWxsPSJub25lIiBzdHJva2U9IiNmZmYiIHN0cm9rZS13aWR0aD0iMS41IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xIDRsNy0zIDcgM3Y4bC03IDMtNy0zek0xIDRsNyAzIDctM004IDd2OE00LjUgMi41bDcgMyIvPjwvZz48L3N2Zz4%3D)](https://github.com/yeremyacuna/carpet-color/releases)

[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-6.0.0-187FC1?style=for-the-badge&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAMAAAAoLQ9TAAABemlDQ1BJQ0MgUHJvZmlsZQAAeJx1kcsrxFEUxz9maOTRKBaKxaRhZcSoiY0y0lDSNEZ5bWZ%2B81Lz%2BPX7jSRbZasosfFa8BewVdZKESlZyprYoJ9zZ6Zmkrm3c87nfu89p3vPBVs4rWXM2n7IZPNGKOB3zc0vuBwvNNIhNsBwRDP10WBwiqrj854aFW89qlb1c%2F%2BOxljc1KCmXnhE04288ITw1GpeV7wj3KalIjHhM%2BFeQy4ofKf0aJFfFSeL%2FK3YCIfGwNYi7EpWcLSCtZSREZaX486kV7TSfdRLmuLZ2RmJXWKdmIQI4MfFJOOM4VNdEe%2FDg5c%2BWVElv7%2BQP01OcjXxOmsYLJMkRZ5eUVekelxiQvS4zDRrqv9%2F%2B2omBr3F6k1%2BqHu2rPducGzDz5ZlfR1Z1s8x2J%2FgMlvOzx3C0IfoW2XNfQDODTi%2FKmvRXbjYhPZHPWJECpJdzJZIwNspNM9D6w00LBZ7Vtrn5AHC6%2FJV17C3Dz1y3rn0C8zZaBR0f06zAAAAwFBMVEUTnP0AXaoAAAAWov8AYbAImPgA%2F%2F8Bmvkjov8AXKgAf%2F8BY7MJdccFm%2FsknPcAAP8AWrQAXasAXKgAZq4fj%2F8Gm%2F0mo%2FoAf38Wpv8ime4vpv8uov8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAxAfajAAAAQHRSTlP59wD%2F%2FhMBK%2FyrAin6sf0BECbVFRDQFgIXDyu0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAVffm%2BwAAAH5JREFUeNp1j0kSwyAMBAdBEIuN4zXb%2F%2F8ZRQZzylRxmC5AahCPOFMGE2cCw1YQinHLjFG71eOMi2hVMhiJ9p1vkhxdBWDSrPWGxZGS99Ojg4080UT3%2F%2BAlL3xKDSAc56f5Ap%2B3TH3m5RobQnX5gb56KLo6700OELmMrg%2FV%2FwI6eARZIhLWqQAAAABJRU5ErkJggg%3D%3D)](https://pypi.org/project/customtkinter/)
[![Pillow](https://img.shields.io/badge/Pillow-11.3.0-3776AB?style=for-the-badge&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAAA0AAAAQCAMAAAD6fQULAAABk2lDQ1BJQ0MgUHJvZmlsZQAAeJx9kMtLAlEUxj%2FHwiijRQUREQNZKw2xTcvUQAQDMYOsFo3j6Ag6DjMjFbQM2rQQWvTY9Fq0aV1bF22DoCiCaNVf0GsTMp3rTGhFnsvl%2FPjuOefe%2BwHclqCqhTY%2FUFQMLREJ8fOpBd71jC700xrEsCDqajAej4HiO%2F%2BMjzs4WL7xsVl%2Fz1tGd0bSRcDBE0%2BJqmYQLxOPrBgq4w3iPo0eRbzLOGfxGeO0xdV6TTIRJr4l5kVZyBC%2FEXtFWSsCHJvvyRQzpHPTFiuMZcbppt5cExcLZdF%2BJ%2FuhW1LmZlk97SFEEMUM4uCRRhl5FGDAR1khRUeCzkOGtGqw5nBJXdPyOdngg%2BSQxEcVcdzLB%2FwB8p35%2FdvHhlY6BCbfAWeloaV3gItNYOChoXkOgB7y6vxSFTShLjlpc9ks8HJKNqeA3mugc1HPTgSsH7lDQPuTab6OAq5toFYxzc8j06wdU%2FMjUFUs7%2BxZOLkHkutA7ArY2wfGcnTn0j8eddQ9sn1oWWP7%2BAWPDnfilsbj6gAAAEhQTFRFCQoL%2Bfn6rKCdqIxzk29dmLTlolsfbWtiza6WXy4nmislFRERt8fk3tzPkyZYqKio3sivNCsWampqq3aK1qyj4seyztXnZUAJtSeYmAAAABh0Uk5TCA7y9vr6%2FuPw%2FP5M%2Fl7%2FEfP%2FAv%2BOmYX%2FaNu3WgAAAIJJREFUeNpljkkWwzAIQ8VgjF3bmdP737Q4WfavEOhJAISes%2BpFRAhBWUqp0rEgoJxzMcUzn%2FDjMLP0yFrrGMWsIRG0mo2xfdFSuqcCBykAIsBTa3FhvoGtSNSpBD3ymVXD6nzS7GBxX9c%2B5wUkYfO1v%2FXzKP7%2BCeyxmD%2FuePlM8McPCUoEKs75SxwAAAAASUVORK5CYII%3D)](https://pypi.org/project/pillow/)
[![tkinterdnd2](https://img.shields.io/badge/tkinterdnd2-0.4.3-64748B?style=for-the-badge&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABAAAAAQBAMAAADt3eJSAAAAJFBMVEUAAAD%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F8AAAAAAAAAAAC5IIHXAAAADHRSTlMABPbOj3SwKkwAAADwWu87AAAAjklEQVR42jXBMQrCMBQG4P8lKZmkCQidRKSDZ3BQUIuLg%2FQkHs1j9BAiKBSUUnkJoqSLz8nvI7skGZ0AfWxez2EekvKHjttbBLYgymYEM%2FVCxuVBXQUsIUKNCVUAnOpB39rlQa%2Bb1H7se6frsixEouimT%2FfF%2BVGQI%2Fa88RciAZBNVhp%2B8Hub2IAhQNXh7wfOzzSO8acQgQAAAABJRU5ErkJggg%3D%3D)](https://pypi.org/project/tkinterdnd2/)
[![PyInstaller](https://img.shields.io/badge/PyInstaller-6.22.1-368045?style=for-the-badge&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAAA8AAAAQCAMAAAD%2BiNU2AAAAwFBMVEVYV1tQ2VmTol6j1WYpylnI4mJcm2Ko5DQjKSlfWW9eZVSgoKDX7owfjEpYVmKWlpagnqWtyI0YExwdJCmHh4c8OUQHdj8%2FR0R8ej1Pw1OVlj%2BBgU6%2BvsH%2F%2F%2F%2FCwsLNzc3%2F%2F8LW19YAAADn5%2BeNl23JycmXlpaqqqrI%2BkwHtVm5ubn29vYGqVcB12mOio2Vp2ikpKTG%2FC0OnE4vplNTVU5lalecmaS2trb7%2F7wQDRQTERgAymU4ODgyMjI4ODo9t1WCm9dhAAAAQHRSTlMj%2Fv7%2F%2Fv31%2FuBg81%2F9%2F4ml%2Ff1ntS6s%2F13%2Ft%2F83%2FwN%2Bmvr%2BAPv%2B%2Fvr7%2Fv%2F3%2F%2F7%2F%2Fv%2FK%2F%2F%2F%2F8%2F%2F%2Fr%2Fujjv8NZcv4l4w1ZAAAANNJREFUeNodz9eWgjAUheGThBCkCer0SggEkI4U%2B%2Fu%2F1Rznu%2FvX2jcbJPp4M182m9PRukq4no7bO3m2DqOtxq0Ea1QmKU0zXJbf0PqCW7gQIx9sj7kuswFujUtI2Xtlzlx2AHhquGEYeX9%2FpZxj%2B9hkqHLG37MM977iJO%2BrM8uQuYIVFcyoqrPouk4obCU6MZQepbRRqQ9QK0rrOp2moA70GiCd0s8kiVCgi0fr9L%2BiSBdFC5e20En8sMeVBtlGSbxHcVy0swPSmdfzz7fj7HYXvP4H6xEbRasYplMAAAAASUVORK5CYII%3D)](https://pyinstaller.org/)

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

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/logos/lockup-horizontal-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/branding/logos/lockup-horizontal-light.png">
    <img src="assets/branding/logos/lockup-horizontal-light.png" width="360" alt="Carpet Color brand wordmark" />
  </picture>
  <p></p>
  <img src="assets/branding/icons/app-icon-light.png" width="100" alt="Light app icon" />
  <img src="assets/branding/icons/app-icon-dark.png" width="100" alt="Dark app icon" />
  <img src="assets/branding/icons/app-icon-outline.png" width="100" alt="Outline app icon" />
  <p><em>Color Fold · application icon variants</em></p>
</div>

Explore the [Color Fold brand assets](assets/branding/) and the [brand palette](assets/branding/palette/colors.json).

<details>
<summary>Color palette and typography</summary>

<img src="assets/branding/palette/color-palette.png" width="100%" alt="Color Fold palette — exact color values are also provided in JSON and CSS" />

<img src="assets/branding/typography/typography-board.png" width="100%" alt="Color Fold typography — Inter and Segoe UI Variable" />

</details>

### Desktop design concept

<div align="center">
  <img src="assets/previews/desktop-light-concept.png" width="100%" alt="Carpet Color desktop light theme — design concept, not a screenshot" />
  <p><em>Light theme · design concept, not a screenshot of the running application.</em></p>
</div>

<div align="center">
  <img src="assets/previews/desktop-dark-concept.png" width="100%" alt="Carpet Color desktop dark theme — design concept, not a screenshot" />
  <p><em>Dark theme · design concept, not a screenshot.</em></p>
</div>

<details>
<summary>Mobile exploration (concept only — not a functional mobile app)</summary>

<img src="assets/previews/mobile-exploration-concept.png" width="100%" alt="Mobile exploration — conceptual design only" />

</details>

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
<td align="center"><img alt="CustomTkinter 6.0.0" src="https://img.shields.io/badge/CustomTkinter-6.0.0-187FC1?style=for-the-badge&amp;logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAMAAAAoLQ9TAAABemlDQ1BJQ0MgUHJvZmlsZQAAeJx1kcsrxFEUxz9maOTRKBaKxaRhZcSoiY0y0lDSNEZ5bWZ%2B81Lz%2BPX7jSRbZasosfFa8BewVdZKESlZyprYoJ9zZ6Zmkrm3c87nfu89p3vPBVs4rWXM2n7IZPNGKOB3zc0vuBwvNNIhNsBwRDP10WBwiqrj854aFW89qlb1c%2F%2BOxljc1KCmXnhE04288ITw1GpeV7wj3KalIjHhM%2BFeQy4ofKf0aJFfFSeL%2FK3YCIfGwNYi7EpWcLSCtZSREZaX486kV7TSfdRLmuLZ2RmJXWKdmIQI4MfFJOOM4VNdEe%2FDg5c%2BWVElv7%2BQP01OcjXxOmsYLJMkRZ5eUVekelxiQvS4zDRrqv9%2F%2B2omBr3F6k1%2BqHu2rPducGzDz5ZlfR1Z1s8x2J%2FgMlvOzx3C0IfoW2XNfQDODTi%2FKmvRXbjYhPZHPWJECpJdzJZIwNspNM9D6w00LBZ7Vtrn5AHC6%2FJV17C3Dz1y3rn0C8zZaBR0f06zAAAAwFBMVEUTnP0AXaoAAAAWov8AYbAImPgA%2F%2F8Bmvkjov8AXKgAf%2F8BY7MJdccFm%2FsknPcAAP8AWrQAXasAXKgAZq4fj%2F8Gm%2F0mo%2FoAf38Wpv8ime4vpv8uov8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAxAfajAAAAQHRSTlP59wD%2F%2FhMBK%2FyrAin6sf0BECbVFRDQFgIXDyu0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAVffm%2BwAAAH5JREFUeNp1j0kSwyAMBAdBEIuN4zXb%2F%2F8ZRQZzylRxmC5AahCPOFMGE2cCw1YQinHLjFG71eOMi2hVMhiJ9p1vkhxdBWDSrPWGxZGS99Ojg4080UT3%2F%2BAlL3xKDSAc56f5Ap%2B3TH3m5RobQnX5gb56KLo6700OELmMrg%2FV%2FwI6eARZIhLWqQAAAABJRU5ErkJggg%3D%3D" /></td>
<td align="center"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&amp;logo=github&amp;logoColor=white" /></td>
</tr>
<tr>
<td align="center"><img alt="Pillow 11.3.0" src="https://img.shields.io/badge/Pillow-11.3.0-3776AB?style=for-the-badge&amp;logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAAA0AAAAQCAMAAAD6fQULAAABk2lDQ1BJQ0MgUHJvZmlsZQAAeJx9kMtLAlEUxj%2FHwiijRQUREQNZKw2xTcvUQAQDMYOsFo3j6Ag6DjMjFbQM2rQQWvTY9Fq0aV1bF22DoCiCaNVf0GsTMp3rTGhFnsvl%2FPjuOefe%2BwHclqCqhTY%2FUFQMLREJ8fOpBd71jC700xrEsCDqajAej4HiO%2F%2BMjzs4WL7xsVl%2Fz1tGd0bSRcDBE0%2BJqmYQLxOPrBgq4w3iPo0eRbzLOGfxGeO0xdV6TTIRJr4l5kVZyBC%2FEXtFWSsCHJvvyRQzpHPTFiuMZcbppt5cExcLZdF%2BJ%2FuhW1LmZlk97SFEEMUM4uCRRhl5FGDAR1khRUeCzkOGtGqw5nBJXdPyOdngg%2BSQxEcVcdzLB%2FwB8p35%2FdvHhlY6BCbfAWeloaV3gItNYOChoXkOgB7y6vxSFTShLjlpc9ks8HJKNqeA3mugc1HPTgSsH7lDQPuTab6OAq5toFYxzc8j06wdU%2FMjUFUs7%2BxZOLkHkutA7ArY2wfGcnTn0j8eddQ9sn1oWWP7%2BAWPDnfilsbj6gAAAEhQTFRFCQoL%2Bfn6rKCdqIxzk29dmLTlolsfbWtiza6WXy4nmislFRERt8fk3tzPkyZYqKio3sivNCsWampqq3aK1qyj4seyztXnZUAJtSeYmAAAABh0Uk5TCA7y9vr6%2FuPw%2FP5M%2Fl7%2FEfP%2FAv%2BOmYX%2FaNu3WgAAAIJJREFUeNpljkkWwzAIQ8VgjF3bmdP737Q4WfavEOhJAISes%2BpFRAhBWUqp0rEgoJxzMcUzn%2FDjMLP0yFrrGMWsIRG0mo2xfdFSuqcCBykAIsBTa3FhvoGtSNSpBD3ymVXD6nzS7GBxX9c%2B5wUkYfO1v%2FXzKP7%2BCeyxmD%2FuePlM8McPCUoEKs75SxwAAAAASUVORK5CYII%3D" /></td>
<td align="center"><img alt="PyInstaller 6.22.1" src="https://img.shields.io/badge/PyInstaller-6.22.1-368045?style=for-the-badge&amp;logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAAA8AAAAQCAMAAAD%2BiNU2AAAAwFBMVEVYV1tQ2VmTol6j1WYpylnI4mJcm2Ko5DQjKSlfWW9eZVSgoKDX7owfjEpYVmKWlpagnqWtyI0YExwdJCmHh4c8OUQHdj8%2FR0R8ej1Pw1OVlj%2BBgU6%2BvsH%2F%2F%2F%2FCwsLNzc3%2F%2F8LW19YAAADn5%2BeNl23JycmXlpaqqqrI%2BkwHtVm5ubn29vYGqVcB12mOio2Vp2ikpKTG%2FC0OnE4vplNTVU5lalecmaS2trb7%2F7wQDRQTERgAymU4ODgyMjI4ODo9t1WCm9dhAAAAQHRSTlMj%2Fv7%2F%2Fv31%2FuBg81%2F9%2F4ml%2Ff1ntS6s%2F13%2Ft%2F83%2FwN%2Bmvr%2BAPv%2B%2Fvr7%2Fv%2F3%2F%2F7%2F%2Fv%2FK%2F%2F%2F%2F8%2F%2F%2Fr%2Fujjv8NZcv4l4w1ZAAAANNJREFUeNodz9eWgjAUheGThBCkCer0SggEkI4U%2B%2Fu%2F1Rznu%2FvX2jcbJPp4M182m9PRukq4no7bO3m2DqOtxq0Ea1QmKU0zXJbf0PqCW7gQIx9sj7kuswFujUtI2Xtlzlx2AHhquGEYeX9%2FpZxj%2B9hkqHLG37MM977iJO%2BrM8uQuYIVFcyoqrPouk4obCU6MZQepbRRqQ9QK0rrOp2moA70GiCd0s8kiVCgi0fr9L%2BiSBdFC5e20En8sMeVBtlGSbxHcVy0swPSmdfzz7fj7HYXvP4H6xEbRasYplMAAAAASUVORK5CYII%3D" /></td>
</tr>
<tr>
<td align="center"><img alt="tkinterdnd2 0.4.3" src="https://img.shields.io/badge/tkinterdnd2-0.4.3-64748B?style=for-the-badge&amp;logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABAAAAAQBAMAAADt3eJSAAAAJFBMVEUAAAD%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F%2F8AAAAAAAAAAAC5IIHXAAAADHRSTlMABPbOj3SwKkwAAADwWu87AAAAjklEQVR42jXBMQrCMBQG4P8lKZmkCQidRKSDZ3BQUIuLg%2FQkHs1j9BAiKBSUUnkJoqSLz8nvI7skGZ0AfWxez2EekvKHjttbBLYgymYEM%2FVCxuVBXQUsIUKNCVUAnOpB39rlQa%2Bb1H7se6frsixEouimT%2FfF%2BVGQI%2Fa88RciAZBNVhp%2B8Hub2IAhQNXh7wfOzzSO8acQgQAAAABJRU5ErkJggg%3D%3D" /></td>
<td align="center"></td>
</tr>
<tr>
<td align="center"><img alt="Windows 11 / File Explorer" src="https://img.shields.io/badge/Windows%2011-Explorer-0078D4?style=for-the-badge&amp;logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48ZyBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMCAwaDd2N0gwek05IDBoN3Y3SDl6TTAgOWg3djdIMHpNOSA5aDd2N0g5eiIvPjwvZz48L3N2Zz4%3D" /></td>
<td align="center"></td>
</tr>
</tbody>
</table>

</div>

**Application:** Python 3.10+ is the runtime. CustomTkinter 6.0.0 provides the desktop interface, Pillow 11.3.0 handles image processing and multi-resolution ICO generation, and tkinterdnd2 0.4.3 provides optional drag-and-drop support. Windows 11 and File Explorer are the target environment; folder customization uses the `desktop.ini` mechanism and the Windows `attrib` command.

**Development tooling:** Git and GitHub are used for source control and repository hosting. PyInstaller 6.22.1 is declared in `requirements.txt`, and the source includes bundle-aware resource-path handling. However, an executable build and release package have not been verified or published.

**Icon note:** CustomTkinter, Pillow and PyInstaller badges use symbols from their official project resources. The tkinterdnd2 badge uses a descriptive drag-and-drop symbol; the Windows 11 badge uses the recognizable four-pane mark.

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

The tree below reflects the current public [`main` branch](https://github.com/yeremyacuna/carpet-color/tree/main). Local development changes are pending reconciliation and are not included here.

```text
carpet-color/
├── .env.example
├── .gitignore
├── assets/
│   ├── base_folder.png
│   ├── branding/
│   │   ├── banners/
│   │   │   ├── github-readme-banner.png
│   │   │   ├── github-release-banner.png
│   │   │   └── github-social-preview.png
│   │   ├── icons/
│   │   │   ├── app-icon-dark.png
│   │   │   ├── app-icon-light.png
│   │   │   ├── app-icon-outline.png
│   │   │   └── color-fold-app.ico
│   │   ├── logos/
│   │   │   ├── color-fold-symbol.png
│   │   │   ├── lockup-horizontal-dark.png
│   │   │   ├── lockup-horizontal-light.png
│   │   │   ├── lockup-vertical.png
│   │   │   ├── wordmark-dark.png
│   │   │   └── wordmark-light.png
│   │   ├── palette/
│   │   │   ├── color-palette.png
│   │   │   ├── colors.css
│   │   │   └── colors.json
│   │   └── typography/
│   │       ├── README.md
│   │       └── typography-board.png
│   ├── logo.ico
│   └── previews/
│       ├── desktop-dark-concept.png
│       ├── desktop-light-concept.png
│       └── mobile-exploration-concept.png
├── LICENSE
├── README.md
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

- `assets/base_folder.png`: source image for generated folder icons.
- `assets/branding/`: Color Fold logo, icon, banners, palette and typography assets.
- `assets/previews/`: desktop and mobile design concepts, not runtime screenshots.
- `assets/logo.ico` and `.env.example`: empty legacy placeholders. The new branded application icon, `assets/branding/icons/color-fold-app.ico`, is not yet wired into the public runtime.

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

