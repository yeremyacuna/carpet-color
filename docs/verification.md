# Carpet Color development candidate · Windows QA

## Scope and release decision

The local review build targets Windows 11 x64. Hold publication until the open-window Explorer refresh failure is resolved and the classic menu is verified on a live installation. The previous public release remains v2.0.1.

The starting checkout was clean on main at `d5dc898667e36fffab9ae79e5a3050342b568cbc`, matching origin HEAD. The initial app already extracted native shell frames, handled Unicode paths and used identity-checked rollback. The dashboard had nine swatches, a HEX entry and per-folder JSON recovery. The project contained the approved symbol and desktop previews. The named mobile exploration reference was unavailable in the checkout, Documents and Downloads.

The test machine ran Windows 11 Pro 26H2 build 26300.10248 at 1920 × 1080. Git 2.53.0 and Python 3.14 were installed. The isolated .venv uses uv-managed CPython 3.13.12 x64 and the four pinned dependencies in requirements.txt. Testing used disposable folders and a redirected local profile. The registry test used a unique temporary key outside the live Explorer menu.

## Requirements and evidence

Each row covers one numbered requirement from the December 27 review. VERIFIED requires a completed functional check of the stated behavior. IMPLEMENTED indicates outstanding checks. BLOCKED records an unmet acceptance condition. The evidence names refer to the local review bundle.

| ID | Requirement | Implementation | Testing | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| CC-01 | Native folder customization | desktop.ini and one hidden revisioned ICO, recovery under LocalAppData | PASS file layout and repeated application. FAIL live recolor | external_recovery_and_manual_cleanup, verified-96.png | IMPLEMENTED |
| CC-02 | Restore and clean up | Preserve original bytes, attributes, timestamps and NTFS streams. Restore cleans up after manual removal of a newly created INI | PASS repeated cycles and manual removal. NOT VERIFIED visual removal by hand | special_attributes_unicode_and_existing_customization, visible cleanup test | IMPLEMENTED |
| CC-03 | Explorer submenu | Opt-in per-user classic cascade, nine localized colors, shared CLI | PASS isolated registration, foreign entry refusal and EXE command. NOT VERIFIED live menu and Windows 10 | menu_registration_and_foreign_entry, smoke.txt | IMPLEMENTED |
| CC-04 | Native fidelity | Eight installed native frames, 15 output sizes, alpha-preserving tint | PASS exact alpha and four Explorer sizes. NOT VERIFIED high DPI and live menu parity | ico_exact_alpha_all_sizes_and_native_small_frames, verified-32/48/96/256.png | IMPLEMENTED |
| CC-05 | Settings and zoom | Four scales, Ctrl plus/minus, wheel and reset | PASS four scales, wheel and minus, persistence. NOT VERIFIED physical plus key and all DPI settings | multi_undo_cancel_and_zoom, settings-es.png | IMPLEMENTED |
| CC-06 | Localization | English and Spanish preferences, labels, messages and verbs | PASS mouse-driven switch and persistence. NOT VERIFIED every native dialog | rc1-spanish.png, rc1-dashboard.png | IMPLEMENTED |
| CC-07 | Themes | Light, Dark and System in Settings | PASS Light and Dark with preserved selection. NOT VERIFIED system theme change on the host | desktop-light.png, desktop-dark.png | IMPLEMENTED |
| CC-08 | Responsive layout | Two-column workspace, compact stack, bottom navigation and conditional scrollbar | PASS 430 × 720 and 1920 × 1080. NOT VERIFIED approved mobile reference and other physical DPI values | compact-es.png, full-hd.png | BLOCKED |
| CC-09 | Motion and drop | Hover, press, focus, drag feedback, preview movement and reduced motion | PASS valid, mixed and cancelled drop callbacks. NOT VERIFIED physical OLE drag and full motion suite | window_actions_and_batch, motion samples below | IMPLEMENTED |
| CC-10 | App symbol | Cropped approved mark, smaller padding and 15 ICO sizes | PASS app and packaged window. NOT VERIFIED taskbar, shortcut and desktop comparison | rc1-initial.png, desktop-dark.png | IMPLEMENTED |
| CC-11 | Color selection | 30 localized swatches, HSV, HEX and RGB, native preview | PASS all preset previews, RGB change and invalid HEX. NOT VERIFIED every HSV boundary and input path | palette_and_cache, window_actions_and_batch | IMPLEMENTED |
| CC-12 | Recents and cache | Deduplicated records, live style validation, bounded memory caches and clear history | PASS deduplication, reload, clear, cache bounds. NOT VERIFIED long-term storage growth | preferences_history_and_favorites, recents-es.png | IMPLEMENTED |
| CC-13 | Navigation | Collapsible rail, compact navigation and hover hints | PASS collapse, saved setting and resizing. NOT VERIFIED full keyboard accessibility | collapsed-es.png, compact-es.png | IMPLEMENTED |
| CC-14 | Emoji and rename | Optional glyph compositing, explicit rename with collision and reserved-name checks | PASS emoji, Unicode rename, collisions and restore. NOT VERIFIED every dialog cancellation | rename_validation_and_collision, emoji-es.png | IMPLEMENTED |
| CC-15 | Batch application | Identity-checked selection, per-folder results, safe cancellation between transactions | PASS multiple targets, duplicate selection, partial failure, cancellation, independent restore and share denial | multi_undo_cancel_and_zoom, window_actions_and_batch, actual_windows_share_denial_preserves_ini | VERIFIED |
| CC-16 | Undo | Session-only reverse batch, prior color and emoji, original configuration and conflict checks | PASS previous style, undo restore, stale transaction, external edits and batch undo | undo_color_emoji_and_restore, external_icon_edit_rejected, multi_undo_cancel_and_zoom | VERIFIED |
| CC-17 | Favorites | Named, normalized favorites with add, reuse, rename and removal | PASS persistence, deduplication, rename and removal. NOT VERIFIED full user interaction across all modes | preferences_history_and_favorites, favorites-es.png | IMPLEMENTED |
| CC-18 | Explorer refresh | Targeted notification of folder attributes, item and parent, plus invalidation of the previous owned ICO | FAIL turquoise and blue in a live view, including refresh. No global cache deletion or Explorer restart | explorer-results.txt, verified-14B8A6.png, verified-3B82F6.png | BLOCKED |

**Acceptance coverage** 2 of 18 requirements fully verified (11.1%). Fourteen have implementation with checks outstanding and two are blocked. This denominator counts whole requirements, independent of the automated test pass rate.

## Performance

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

## Explorer investigation

The red test folder was customized before the Explorer window opened. The capture showed red next to a standard yellow reference at 32, 48, 96 and 256 px. The same folder was then changed to teal and blue in the open window. Both operations succeeded on disk. At 2.11 and 2.13 seconds the center pixels still matched the yellow reference. Refresh and F5 in separate runs did not recover the expected color. A direct SHGetFileInfoW query returned the generic icon location even when the screenshot showed red, so the pixel evidence takes precedence.

A local test file had no Zone.Identifier stream. The June 2026 Windows trust changes are a possible environmental factor, with no confirmed causal link. No policy, security setting or global icon cache was modified.

Reproduce by creating two empty disposable folders, applying red to one before opening their parent in Explorer, selecting large icons, then applying teal and blue with the parent still open. Compare the two icons at two seconds and after F5. Undo and restore on the test folder and check the remaining files. The next release gate is successful completion in an already open view on this build and on a separate stable Windows 11 installation.

References for [desktop.ini](https://learn.microsoft.com/en-us/windows/win32/shell/how-to-customize-folders-with-desktop-ini), [targeted icon notification](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shupdateimagew) and [Windows trust handling](https://support.microsoft.com/en-us/servicing/os/windows/docs/2026/06/custom-folder-icons-or-localized-folder-names-might-not-appear-after-installing-the-june-2026-window).

## Test and packaging record

The baseline ran 22 tests with 21 passes and one skip. The candidate ran 31 with 30 passes, zero failures and one skip. The account lacked file symlink creation privileges. Junctions, hardlinks, reparse tags, actual file sharing restrictions, recovery and concurrent application passed. During development, missing temporary profile directories caused fixture failures. Creating the directories before testing fixed those failures. Two standalone interaction attempts stopped when the window failed the foreground check. A subsequent run verified the target before clicking and passed.

The portable build used the repository PowerShell script and PyInstaller 6.22.1. The EXE was copied to a temporary directory and started with a System32-only PATH. The single-folder CLI applied red to a Unicode path, the window opened, mouse clicks switched to Spanish and returned to the dashboard, and the application exited with code zero. The machine has Python installed, so a separate clean machine remains untested.

## Proposed changelog

- Move recovery data outside new target folders and preserve legacy journals.
- Add batch actions, bounded caches, session undo and guarded folder rename.
- Add localized settings, 30 swatches, HSV and RGB controls, favorites and optional emoji.
- Add the opt-in classic Explorer cascade and refresh the Color Fold application icon.
- Redesign the dashboard, sidebar, compact navigation and recent folders. Add motion preferences and keyboard zoom.
- Expand Windows integration testing and update the real application previews.
