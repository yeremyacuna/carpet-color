<div align="center">

<img src="assets/branding/banners/github-readme-banner.png" width="100%" alt="Carpet Color — Make every folder yours." />

# Carpet Color

**Customize Windows 11 folder icons with colors that fit your workflow.**

Recolor the Windows folder icon and manage the result from one desktop window.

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

## Overview

Carpet Color lets you identify folders in Windows Explorer by color. It reads the standard folder artwork from the installed Windows shell, keeps its geometry and transparency, and writes an ICO with 15 sizes from 16 to 256 pixels. The Color Fold artwork appears on the app and its executable.

## Features

- Choose a target with the Windows folder picker or drag in a directory.
- Pick one of nine Color Fold presets or enter a six-digit HEX color. The preview uses the same rendering as the generated icon.
- Reapply a color or restore the folder's prior icon configuration.
- Choose Light, Dark, or System and scale the controls from 90% to 125%. Narrow windows stack the cards and keep the controls accessible by scrolling.
- Reuse recent colors and folders through local history. Folder history and drag and drop can be disabled in settings.

## Preview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/previews/carpet-color-dark.png">
  <img src="assets/previews/carpet-color-light.png" width="100%" alt="Carpet Color running on Windows 11 with a blue folder preview and Color applied status">
</picture>

The original desktop and mobile explorations are archived under [design concepts](assets/previews/). The app runs on Windows desktop.

## How it works

The app preserves the existing `desktop.ini` settings and replaces the shell icon keys for as long as a Carpet Color customization is active. Restoration reinstates the previous `desktop.ini` bytes, attributes and original folder read-only state. A per-folder journal holds the recovery data and is cleaned up after a successful restore. The app asks Explorer to refresh the target and parent folder after each change.

If Windows refuses a change, Carpet Color rolls back using the journal. If another program edits an active folder's `desktop.ini`, the app preserves that edit and reports that it could not safely proceed.

## Tech stack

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

## Getting started

### Run a local review build

Open `Carpet Color.exe` on Windows 11. The executable bundles Python and the desktop dependencies. Keep it anywhere you can run Windows applications. This is a local review build awaiting release approval.

### Run from source

The review build was made with 64-bit Python 3.14.3 on Windows 11. From the project root, create a virtual environment and install the pinned dependencies.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.main
```

### Build the executable

```powershell
.\scripts\build-windows.ps1 -Python .\.venv\Scripts\python.exe
```

The script creates a new directory under `dist`. The executable is in its `dist` subdirectory. Pass `-OutputRoot` to choose a new output directory and `-SourceDateEpoch` to set the build timestamp explicitly. With a Git checkout the default timestamp comes from its current commit.

## Using the app

1. Browse to a directory or drag one folder into the target area.
2. Pick a palette swatch or type a value such as `#3B82F6`. Review the preview.
3. Select **Apply Color**. If Explorer is already open and still shows a cached icon, press **F5** in that Explorer window.
4. Select **Restore Folder** to return to the icon configuration that preceded Carpet Color's changes.

## Project structure

```text
assets/
  branding/            Color Fold app icon, wordmarks, banners, palette and typography
  icons/               Legacy folder references kept for comparison
  previews/            Design concepts and verified Windows application captures
scripts/
  build-windows.ps1    PyInstaller recipe for the standalone EXE
src/
  main.py              Desktop entry point
  core/                Native folder icon rendering, transactions and preferences
  ui/                  Color Fold desktop interface
tests/
  test_windows_workflow.py
requirements.txt
```

## Safety and current limitations

- The app requires write access to the selected directory. It preserves unrelated files and does not change Windows policies.
- A customization from an older version without a recovery journal is treated as pre-existing. Applying and then restoring returns to that customization.
- The review build was verified on Windows 11 build 26200 x64. Windows 10 compatibility remains unverified.
- Review builds are unsigned. The project release status is tracked on GitHub.

### Run the Windows tests

Set `CARPET_COLOR_TEST_ROOT` to a new directory for disposable fixtures. The tests create unique children and preserve the QA directory for inspection.

```powershell
$qa = Join-Path $env:USERPROFILE ("Downloads\Carpet Color QA " + [guid]::NewGuid())
New-Item -ItemType Directory -Path $qa
$env:CARPET_COLOR_TEST_ROOT = $qa
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## License

Carpet Color is distributed under the [GNU General Public License v3.0](LICENSE).
