# Carpet Color development candidate · Windows QA

## Scope and release decision

The local review build targets Windows 11 x64. The follow-up build passed the open-window timing checks on the test laptop. Hold publication pending an independent machine check and confirmation of the approved compact design. The previous public release remains v2.0.1.

The starting checkout was clean on main at `d5dc898667e36fffab9ae79e5a3050342b568cbc`, matching origin HEAD. The initial app already extracted native shell frames, handled Unicode paths and used identity-checked rollback. The dashboard had nine swatches, a HEX entry and per-folder JSON recovery. The project contained the approved symbol and desktop previews. The named mobile exploration reference was unavailable in the checkout, Documents and Downloads.

The test machine ran Windows 11 Pro 26H2 build 26300.10248 at 1920 × 1080. Git 2.53.0 and Python 3.14 were installed. The isolated .venv uses uv-managed CPython 3.13.12 x64 and the four pinned dependencies in requirements.txt. Testing used disposable folders and a redirected local profile. The registry unit test used a temporary key. A separate live test enabled the classic menu, captured the submenu and verified removal of the temporary registration.

## Requirements and evidence

Each row covers one numbered requirement from the December 27 review. VERIFIED requires a completed functional check of the stated behavior. IMPLEMENTED indicates outstanding checks. BLOCKED records an unmet acceptance condition. The evidence names refer to the local review bundle. The four-size captures are in evidence/multi3 and evidence/multi4. The earlier packaged UI captures retain the rc1 prefix.

| ID | Requirement | Implementation | Testing | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| CC-01 | Native folder customization | desktop.ini and one hidden revisioned ICO, recovery under LocalAppData | PASS file layout and repeated application. PASS live recolor and persistence in a fresh Explorer view | external_recovery_and_manual_cleanup, 96-red.png, 96-blue.png | VERIFIED |
| CC-02 | Restore and clean up | Preserve original bytes, attributes, timestamps and NTFS streams. Restore cleans up after manual removal of a newly created INI | PASS repeated cycles and manual removal. PASS Restore after manual deletion. Deletion alone left red visible | special_attributes_unicode_and_existing_customization, manual-refresh.png, 256-manual-cleanup.png | VERIFIED |
| CC-03 | Explorer submenu | Opt-in per-user classic cascade, nine localized colors, shared CLI | PASS isolated registration, foreign entry refusal and EXE command. PASS live classic submenu and cleanup. PASS live click in Spanish. NOT VERIFIED modern integration and Windows 10 | menu_registration_and_foreign_entry, submenu.png, cli10.log, menu.log | IMPLEMENTED |
| CC-04 | Native fidelity | Eight installed native frames, 15 output sizes, alpha-preserving tint | PASS exact alpha and four Explorer sizes. NOT VERIFIED high DPI and live menu parity | ico_exact_alpha_all_sizes_and_native_small_frames, verified-32/48/96/256.png | IMPLEMENTED |
| CC-05 | Settings and zoom | Four scales, Ctrl plus/minus, wheel and reset | PASS four scales, wheel and minus, persistence. PASS physical Ctrl plus, minus and reset. NOT VERIFIED all DPI settings | multi_undo_cancel_and_zoom, keyboard.log, key-plus.png | IMPLEMENTED |
| CC-06 | Localization | English and Spanish preferences, labels, messages and verbs | PASS mouse-driven switch and persistence. NOT VERIFIED every native dialog | rc1-spanish.png, rc1-dashboard.png | IMPLEMENTED |
| CC-07 | Themes | Light, Dark and System in Settings | PASS Light and Dark with preserved selection. NOT VERIFIED system theme change on the host | desktop-light.png, desktop-dark.png | IMPLEMENTED |
| CC-08 | Responsive layout | Two-column workspace, compact stack, bottom navigation and conditional scrollbar | PASS 430 × 720 and 1920 × 1080. NOT VERIFIED approved mobile reference and other physical DPI values | compact-es.png, full-hd.png | BLOCKED |
| CC-09 | Motion and drop | Hover, press, focus, drag feedback, preview movement and reduced motion | PASS valid, mixed and cancelled drop callbacks. PASS physical OLE drag and reduced motion. NOT VERIFIED every transition | drag-hover.png, drag-drop.png, window_actions_and_batch | IMPLEMENTED |
| CC-10 | App symbol | Cropped approved mark, smaller padding and 15 ICO sizes | PASS app and packaged window. NOT VERIFIED taskbar, shortcut and desktop comparison | rc1-initial.png, desktop-dark.png | IMPLEMENTED |
| CC-11 | Color selection | 30 localized swatches, HSV, HEX and RGB, native preview | PASS all preset previews, RGB change and invalid HEX. PASS HSV endpoints, RGB sync, invalid HEX, both languages and all themes | picker_bounds_favorite_navigation_and_rename_cancel, window_actions_and_batch | VERIFIED |
| CC-12 | Recents and cache | Deduplicated records, live style validation, bounded memory caches and clear history | PASS deduplication, reload, clear, cache bounds. NOT VERIFIED long-term storage growth | preferences_history_and_favorites, recents-es.png | IMPLEMENTED |
| CC-13 | Navigation | Collapsible rail, compact navigation and hover hints | PASS collapse, saved setting and resizing. PASS Alt navigation and keyboard collapse. NOT VERIFIED full keyboard accessibility | collapsed-es.png, compact-es.png, keyboard.log | IMPLEMENTED |
| CC-14 | Emoji and rename | Optional glyph compositing, explicit rename with collision and reserved-name checks | PASS emoji, Unicode rename, collisions and restore. PASS rename cancellation, color-only and optional emoji | rename_validation_and_collision, picker_bounds_favorite_navigation_and_rename_cancel, emoji-es.png | VERIFIED |
| CC-15 | Batch application | Identity-checked selection, per-folder results, safe cancellation between transactions | PASS multiple targets, duplicate selection, partial failure, cancellation, independent restore and share denial | multi_undo_cancel_and_zoom, window_actions_and_batch, actual_windows_share_denial_preserves_ini | VERIFIED |
| CC-16 | Undo | Session-only reverse batch, prior color and emoji, original configuration and conflict checks | PASS previous style, undo restore, stale transaction, external edits and batch undo | undo_color_emoji_and_restore, external_icon_edit_rejected, multi_undo_cancel_and_zoom | VERIFIED |
| CC-17 | Favorites | Named, normalized favorites with add, reuse, rename and removal | PASS persistence, deduplication, rename and removal. PASS use and removal in both languages and all themes | preferences_history_and_favorites, picker_bounds_favorite_navigation_and_rename_cancel | VERIFIED |
| CC-18 | Explorer refresh | Native confirmation between two targeted notifications, previous managed ICO invalidation | PASS two rounds of 20 live operations, two-folder batch and three portable command runs. PASS installed menu click to visible pixels on Windows 11 | multi3.log, multi4.log, batch2.log, cli9.log, cli10.log, ziptest.log, menu.log | VERIFIED |

**Acceptance coverage** 8 of 18 requirements fully verified (44.4%). Nine have implementation with checks outstanding and one is blocked. This denominator counts whole requirements, independent of the automated test pass rate.

## CC-18 follow-up · open Explorer window

The transaction now stages the relative IconResource, sends item notifications, then uses SHGetSetFolderCustomSettings with FCS_FORCEWRITE to confirm that same icon. It checks file identity, contents and attributes before committing. It preserves SYSTEM on the folder and ARCHIVE on the INI if Windows clears them. The final notification waits for the item event. Attribute and parent notifications are queued. This avoids a global cache flush and keeps the work outside the Tk event loop.

The first implementation exposed a folder attribute regression and a failed rollback on a renamed INI. Both were fixed and retested. The earlier attempts also showed sporadic slowdowns. One 32 px change took 2.782 s, one two-folder batch took 3.316 s for the second folder and the single-file EXE exceeded the target. The final implementation uses a synchronous item event and the portable directory build for menu commands.

| Explorer size | Red | Teal | Blue | Undo | Restore |
| --- | ---: | ---: | ---: | ---: | ---: |
| 32 px | 495 ms | 322 ms | 539 ms | 120 ms | 126 ms |
| 48 px | 179 ms | 179 ms | 211 ms | 180 ms | 123 ms |
| 96 px | 150 ms | 180 ms | 231 ms | 269 ms | 95 ms |
| 256 px | 217 ms | 188 ms | 183 ms | 184 ms | 95 ms |

PASS 40/40 changes across two runs from operation start to the first matching screenshot. The table shows the first run. The second run peaked at 531 ms. The same parent window remained open. The elapsed times include sampling overhead. A two-target dashboard batch reached both folders in 916 ms for teal, 484 ms for blue, 325 ms for undo and 280 ms for restore. Two fresh portable command runs took 1.103/0.668/0.587 s and 0.998/0.613/0.470 s for red, teal and blue respectively. After extracting the ZIP to a fresh directory, the three commands took 1.744, 0.704 and 0.641 s. The test invoked the registered command format in a disposable profile. The menu itself was inspected separately to avoid writing test paths to the user's history.

Manual deletion of the generated INI left red visible even after a refresh. Restore removed the remaining owned icon and read-only flag and returned yellow in 154 ms. An existing user INI is preserved. Native confirmation is skipped for paths beyond the API's MAX_PATH limit. The Windows 10, high DPI and independent Windows 11 cases were outside this machine's test coverage.

To repeat the visual measurement at the tested 100% scale with PowerShell 7, run `.\.venv\Scripts\python.exe -m scripts.verify-explorer dist\explorer-check` with a new output path. The script uses a disposable profile, a yellow reference and a separate test folder. It captures only the test region and reports an error if the reference sample does not match the expected layout.

## Performance of the earlier review build

Source launch was timed from the first import until the first Tk update. The working set is process memory at that point. The operations were measured in order with rose, teal and rose again. Values below are milliseconds unless otherwise noted. A repeated color can use the bounded memory cache. Timing is sensitive to machine load.

| Metric | Baseline | Candidate |
| --- | ---: | ---: |
| First Tk update | 1,692 | 1,990 |
| Working set at first update | 62.9 MiB | 62.3 MiB |
| Working set at end | 66.8 MiB | 63.5 MiB |
| Preview, median | 73.86 | 162.94 |
| ICO, median | 146.53 | 148.00 |
| Apply, median | 369.67 | 144.17 |
| Restore, median | 52.75 | 138.39 |
| Apply CPU time, median | 187.50 | 46.88 |
| Repeated preview | 73.86 | 0.07 |
| Repeated ICO | 142.89 | 0.74 |

Apply improved by 61%. Startup, uncached preview and median restoration regressed in this run. The first candidate launch overlapped packaging. A separate run measured 1,457 ms startup and 70.29 ms median restore. These measurements do not establish a stable startup improvement. Time to first accepted input, sustained CPU utilization and physical display FPS remain unverified. A 160 ms easing callback produced ten samples at 0, 17, 33, 50, 66, 87, 104, 125, 146 and 167 ms. That is a callback schedule, not a rendering benchmark.

## Earlier Explorer investigation

The red test folder was customized before the Explorer window opened. The capture showed red next to a standard yellow reference at 32, 48, 96 and 256 px. The same folder was then changed to teal and blue in the open window. Both operations succeeded on disk. At 2.11 and 2.13 seconds the center pixels still matched the yellow reference. Refresh and F5 in separate runs did not recover the expected color. A direct SHGetFileInfoW query returned the generic icon location even when the screenshot showed red, so the pixel evidence takes precedence.

A local test file had no Zone.Identifier stream. The June 2026 Windows trust changes are a possible environmental factor, with no confirmed causal link. No policy, security setting or global icon cache was modified.

Reproduce by creating two empty disposable folders, applying red to one before opening their parent in Explorer, selecting large icons, then applying teal and blue with the parent still open. Compare the two icons at two seconds and after F5. Undo and restore on the test folder and check the remaining files. The follow-up above records the open-window checks on this build. Independent verification on a separate stable Windows 11 installation remains a release gate.

References for [desktop.ini](https://learn.microsoft.com/en-us/windows/win32/shell/how-to-customize-folders-with-desktop-ini), [targeted icon notification](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shupdateimagew) and [Windows trust handling](https://support.microsoft.com/en-us/servicing/os/windows/docs/2026/06/custom-folder-icons-or-localized-folder-names-might-not-appear-after-installing-the-june-2026-window).

## Test and packaging record

The baseline ran 22 tests with 21 passes and one skip. The first candidate ran 31 with 30 passes and one skip. The follow-up ran 34 with 33 passes, zero failures and one skip. The account lacked file symlink creation privileges. Junctions, hardlinks, reparse tags, actual file sharing restrictions, recovery and concurrent application passed. During development, missing temporary profile directories caused fixture failures. Creating the directories before testing fixed those failures. Two standalone interaction attempts stopped when the window failed the foreground check. A subsequent run verified the target before clicking and passed.

The portable build used the repository PowerShell script and PyInstaller 6.22.1. The EXE was copied to a temporary directory and started with a System32-only PATH. The single-folder CLI applied red to a Unicode path, the window opened, mouse clicks switched to Spanish and returned to the dashboard, and the application exited with code zero. The machine has Python installed, so a separate clean machine remains untested.

The portable directory build uses the same PyInstaller script with the -PortableDirectory switch. It avoids the single-file extraction cost at menu launch. The command and the classic menu were exercised separately. The ZIP passed CRC and SHA-256 checks and was tested after extraction. The live temporary per-user registration was removed and its absence checked.

## Installer and installed application · 2.1.0

Inno Setup 6.7.3 packaged the x64 directory build into a single setup executable. The Spanish wizard displayed the Color Fold artwork and the two installation modes. A test extraction launched the portable copy without an uninstaller. A separate temporary installation launched, uninstalled and removed its registration and shortcut. The final installation succeeded under the current user's LocalAppData with Start and desktop shortcuts. The installed executable matched the packaged binary by SHA-256.

The desktop shortcut opened the Spanish dashboard. The Settings and About screens displayed the version, publisher, permissions, privacy information and credits. The first profile used the system theme and disabled folder history. Windows startup and the Explorer menu were off. The startup ownership test used a temporary registry key. Actual login startup remains unverified.

The updated suite ran 36 tests with 35 passes and one skip for restricted symlink creation. It covered reduced motion, About navigation, startup entry ownership and existing folder safety tests. The new effects include heading transitions, picker feedback, drag acceptance and rejection, batch progress and status movement.

With the installed executable and a redirected test profile, the open Explorer window displayed red in 1.021 s, teal in 0.530 s and blue in 0.594 s. Restore succeeded. The subsequent live click test is reported below. The installer evidence is under dist/installer4.

## Installed context menu · December 31, 2026

The installed 2.1.0 executable passed the live test on Windows 11 26H2 build 26300.10248, at 100% display scale. The Spanish cascade under Show more options displayed all nine colors. The same Explorer window stayed open in the 96 px view. Timing started immediately before the mouse click on the verified submenu item and ended at the first matching screenshot. The selected folder was compared with an untouched reference and its stored style was checked. No F5 was used.

| Color | Click to visible | Result |
| --- | ---: | --- |
| Red | 1,396 ms | PASS |
| Teal | 843 ms | PASS |
| Blue | 832 ms | PASS |

The first two attempts stopped before color selection because the classic menu was unavailable. Using Windows UI Automation to locate Show more options allowed the third attempt to complete. Restore succeeded and the test records were removed from the initially empty history. The per-user menu remains enabled. Evidence is in dist/v2/menu and dist/v2/menu.log. The timing result covers this computer and build. Windows 10 and other hardware remain untested.

## Proposed changelog

- Confirm the new resource with the Windows Shell and refresh open Explorer views.
- Move recovery data outside new target folders and preserve legacy journals.
- Add batch actions, bounded caches, session undo and guarded folder rename.
- Add localized settings, 30 swatches, HSV and RGB controls, favorites and optional emoji.
- Add the opt-in classic Explorer cascade and refresh the Color Fold application icon.
- Redesign the dashboard, sidebar, compact navigation and recent folders. Add motion preferences and keyboard zoom.
- Expand Windows integration testing and update the real application previews.
