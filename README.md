<div align="center">

<img src="assets/banners/carpet-color-readme-banner.png" width="100%" alt="Carpet Color — Make every folder yours." />

# Carpet Color

**Customize Windows 11 folder icons with colors that fit your workflow.**

A Windows 11 desktop app for recoloring the standard File Explorer folder icon.

[![Platform](https://img.shields.io/badge/Platform-Windows%2011-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48ZyBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMCAwaDd2N0gwek05IDBoN3Y3SDl6TTAgOWg3djdIMHpNOSA5aDd2N0g5eiIvPjwvZz48L3N2Zz4%3D)](#getting-started)
[![Language](https://img.shields.io/badge/language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](#tech-stack)
[![License](https://img.shields.io/badge/license-GPL--3.0-3DA639?style=for-the-badge&logo=gnu&logoColor=white)](https://github.com/yeremyacuna/carpet-color/blob/main/LICENSE)
[![Release](https://img.shields.io/badge/Release-v2.0.1-2EA44F?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNiIgaGVpZ2h0PSIxNiIgdmlld0JveD0iMCAwIDE2IDE2Ij48ZyBmaWxsPSJub25lIiBzdHJva2U9IiNmZmYiIHN0cm9rZS13aWR0aD0iMS41IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xIDRsNy0zIDcgM3Y4bC03IDMtNy0zek0xIDRsNyAzIDctM004IDd2OE00LjUgMi41bDcgMyIvPjwvZz48L3N2Zz4%3D)](https://github.com/yeremyacuna/carpet-color/releases)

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

The screenshots and workflow below describe the development branch. The download links point to the earlier v2.0.1 release. See the [Windows verification report](docs/verification.md) for live Explorer results and remaining limitations.

**Carpet Color** makes folders easier to identify at a glance. Choose a folder, pick a Color Fold preset or enter a HEX value, and preview the result before applying it.

Folder icons use the artwork supplied by the installed Windows shell, preserving its silhouette and transparency at Explorer sizes. The Color Fold symbol identifies the app in the window and on the executable.


<a id="features"></a>
## ✨ Features

- **Folder selection** through the Windows folder picker or drag and drop.
- **30 named Color Fold presets**, an HSV picker, synchronized HEX and RGB, and named favorites.
- **Live preview** using the same rendering as the multi-resolution ICO.
- **Batch apply, restore and session undo** with a local recovery journal and preservation of earlier folder settings.
- **Light, Dark, and System themes** with UI scales of 90%, 100%, 110%, and 125%.
- **English and Spanish** with a collapsible sidebar, compact navigation and reduced motion.
- **Recent colors and optional local folder history** in Recents.
- **Optional classic Explorer menu** for the portable build, with nine shared presets.


<a id="preview"></a>
## 🖼️ Preview

### Windows 11 desktop app

#### Light theme

<img src="assets/previews/carpet-color-light.png" width="100%" alt="Carpet Color on Windows 11 in the light theme" />

#### Dark theme

<img src="assets/previews/carpet-color-dark.png" width="100%" alt="Carpet Color on Windows 11 in the dark theme" />

### Color Fold identity

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logos/carpet-color-wordmark-dark.png">
    <img src="assets/logos/carpet-color-wordmark-light.png" width="360" alt="Carpet Color wordmark" />
  </picture>
</p>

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

**Application.** Python runs the app, CustomTkinter 6.0.0 provides the desktop interface, Pillow 11.3.0 renders the ICO, and tkinterdnd2 0.4.3 supports drag and drop. The app uses the Windows shell and file APIs for Explorer integration and ownership checks.

**Development tooling.** Git and GitHub handle source control. PyInstaller 6.22.1 builds the standalone Windows executable using the recipe in `scripts/build-windows.ps1`.

**Icon note:** CustomTkinter, Pillow and PyInstaller badges use symbols from their official project resources. The tkinterdnd2 badge uses a descriptive drag-and-drop symbol; the Windows 11 badge uses the recognizable four-pane mark.

<a id="getting-started"></a>
## 🚀 Getting Started

### For End Users

The standalone Windows 11 x64 build is available in [Carpet Color v2.0.1](https://github.com/yeremyacuna/carpet-color/releases/tag/v2.0.1).

1. [Download the EXE](https://github.com/yeremyacuna/carpet-color/releases/download/v2.0.1/Carpet-Color-Windows-x64.exe) or the [ZIP distribution](https://github.com/yeremyacuna/carpet-color/releases/download/v2.0.1/Carpet-Color-v2.0.1-Windows-x64.zip).
2. Extract the ZIP if you chose the archive.
3. Run `Carpet-Color-Windows-x64.exe`.

The executable is unsigned; verify the downloaded file using [SHA256SUMS](https://github.com/yeremyacuna/carpet-color/releases/download/v2.0.1/SHA256SUMS).

The packaged executable includes Python and the required desktop dependencies.

### For Developers (Run from Source)

#### Prerequisites

- Windows 11.
- Python 3.13 x64 with Tcl/Tk. The pinned Pillow version supports Python 3.10 through 3.13.
- Git.

#### Clone and Install

Open PowerShell and run:

```powershell
# 1. Clone the repository
git clone https://github.com/yeremyacuna/carpet-color.git
cd carpet-color

# 2. Create a virtual environment
py -3.13 -m venv .venv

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

To run with the virtual environment’s interpreter directly, use the following command.

```powershell
.\.venv\Scripts\python.exe -m src.main
```

#### Install or extract a portable copy

The development build includes a bilingual Inno Setup wizard. Choose a per-user installation for a Start menu shortcut and an uninstaller, or extract the portable directory. Keep the executable and `_internal` together. The installer uses standard account permissions. The optional desktop shortcut is available during installation.

For a new profile, the first launch uses the installer language, the system theme and disabled folder history. Settings controls the Explorer menu, Windows startup and reduced motion. About lists permissions, credits, privacy details and the license. Uninstall removes shortcuts and owned integrations while retaining the local recovery records needed to restore customized folders.

Build the installer with Inno Setup 6.7.3 and the project environment.

```powershell
.\scripts\build-installer.ps1
```

Use `-Compiler` to supply a different ISCC.exe location. The result is `Carpet-Color-Setup-x64.exe` in a new directory under `dist`.

#### Build locally

```powershell
.\scripts\build-windows.ps1 -Python .\.venv\Scripts\python.exe
```

To regenerate the application ICO from the approved symbol, run `.\.venv\Scripts\python.exe scripts\build-app-icon.py`.

The script creates a new build directory under `dist\`. The executable is in that build directory’s `dist\` subdirectory. For the faster context-menu startup, build with `-PortableDirectory` and keep the entire output folder together.

Run the Windows tests with a fresh directory for disposable fixtures.

```powershell
$env:CARPET_COLOR_TEST_ROOT = Join-Path $env:TEMP ([guid]::NewGuid())
New-Item -ItemType Directory $env:CARPET_COLOR_TEST_ROOT
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

<a id="using-the-app"></a>
## 🖱️ Using the App

1. Select folders with **Browse** or drag them onto the dashboard. Browse adds one folder at a time. Review the list below the palette and remove any unwanted targets.
2. Pick a swatch, adjust hue, saturation and brightness, or enter HEX or RGB. **Save** adds a named favorite. An emoji is optional.
3. Select **Apply color**. The status reports completed file operations. The development build sends targeted updates to the open Explorer view. The portable directory is recommended for menu actions.
4. Use **Undo** for the last batch in this session or **Restore** for the original customization. A manual deletion of an app-created desktop.ini requires Restore to remove the remaining owned icon and read-only flag.
5. Use the folder options menu to copy a path or explicitly rename the folder. Renaming may break links and clears session undo.
6. In **Settings**, choose English or Spanish, theme, scale and motion preferences. Ctrl +, Ctrl − and Ctrl + mouse wheel change zoom. Ctrl 0 resets it. Alt 1–4 switches views.

In the portable EXE, enable **Explorer menu** to register a per-user cascade under **Show more options**. Disable it before moving the executable. Clear **Recents** to remove history and recent colors without changing folders or favorites.

<a id="project-structure"></a>
## 🗂️ Project Structure

```text
carpet-color/
├── .env.example
├── .gitignore
├── assets/
│   ├── banners/
│   │   ├── carpet-color-readme-banner.png
│   │   └── carpet-color-release-banner.png
│   ├── icons/
│   │   └── carpet-color.ico
│   ├── logos/
│   │   ├── carpet-color-symbol.png
│   │   ├── carpet-color-wordmark-dark.png
│   │   └── carpet-color-wordmark-light.png
│   └── previews/
│       ├── carpet-color-dark.png
│       └── carpet-color-light.png
├── scripts/
│   ├── build-app-icon.py
│   ├── build-installer.ps1
│   ├── build-windows.ps1
│   ├── CarpetColor.iss
│   ├── installer-art.py
│   └── verify-explorer.py
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── app_state.py
│   │   ├── folder_manager.py
│   │   ├── icon_generator.py
│   │   ├── integration.py
│   │   ├── menu.py
│   │   ├── palette.py
│   │   ├── shell.py
│   │   └── windows_files.py
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── controls.py
│   │   └── main_window.py
│   └── main.py
├── tests/
│   ├── test_candidate.py
│   └── test_windows_workflow.py
├── docs/
│   └── verification.md
├── LICENSE
├── README.md
└── requirements.txt
```


<a id="safety-and-current-limitations"></a>
## 🔒 Safety and Current Limitations

- Select a regular folder you can write to. Volume roots, Windows system locations, and paths that traverse links or reparse points are protected.
- New customizations keep one hidden ICO and desktop.ini in the target. Recovery records live under %LOCALAPPDATA%\Carpet Color\recovery, keyed by volume and folder identity. Existing v2 journals remain supported. Restore checks the identity of its files and preserves unrelated contents and attributes.
- If the app detects external changes or a collision with a reserved path, it preserves the current files and reports the conflict. Earlier development journals remain intact and require review before reuse.
- The target is Windows 11. Windows 10 compatibility remains unverified. On Windows 11 26H2 build 26300.10248 the latest live tests passed in four views. The native confirmation API has a MAX_PATH limit. See the verification report for timing and scope.


<a id="distribution"></a>
## 📦 Distribution

The [v2.0.1 release](https://github.com/yeremyacuna/carpet-color/releases/tag/v2.0.1) provides the standalone Windows 11 x64 EXE, a ZIP with the executable, license and quick-start instructions, and SHA-256 checksums. That release was verified on Windows 11 25H2 x64; Windows 10 is not yet verified.


<a id="license"></a>
## 📄 License

Carpet Color is distributed under the **GNU General Public License v3.0**. See the [LICENSE](https://github.com/yeremyacuna/carpet-color/blob/main/LICENSE) file for the complete license text.

---

<div align="center">

**Carpet Color** · A small utility for a more personal Windows desktop.

Made by [@yeremyacuna](https://github.com/yeremyacuna)

</div>
