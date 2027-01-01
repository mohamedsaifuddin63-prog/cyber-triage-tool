# Editing guide

> This is a UI prototype with fictional data. It reads only file names, extensions and sizes. Do not label simulated steps as real analysis.

## Where to change things

| To change | Edit |
|---|---|
| Colours, fonts, spacing, density | `ui/theme.py` (`THEMES`, `DENSITIES`, `stylesheet()`) |
| Icons | `ui/icons.py` (`PATHS` holds SVG path data) |
| Status/severity badge colour and shape | `ui/components.py` (`BADGES`) |
| Table behaviour | `ui/components.py` (`DataTable`, `Column`) |
| Sidebar entries and page titles | `ui/window.py` (`ROUTES`, `MAIN_NAV`, `PERSONAL_NAV`, `ADMIN_NAV`) |
| Overview and cases | `ui/pages/cases.py` |
| Evidence intake | `ui/pages/evidence.py` |
| Findings and timeline | `ui/pages/findings.py` |
| Report screen / report files | `ui/pages/reports.py` / `reports.py` |
| Notifications, account, settings, Admin pages | `ui/pages/general.py` |
| Permissions, validation, data changes | `store.py` |
| Sample records | `triage_data.py` |
| Sign-in and recovery | `login_ui.py` |

## How a page works

Each route has a `build_*` function that receives the window and returns a widget. After data changes, call `window.reload()`, which rebuilds the current page. Anything that must survive a rebuild belongs in `window.view("name")` (filters, selection, page number), `window.drafts` (note drafts) or the store.

A page may set these attributes: `table` (target of `Ctrl+F`), `drawer` (closed by `Esc`), `dirty` (a function; when it returns True, leaving asks for confirmation).

## Adding a page

1. Write `build_example(window)` in a module under `ui/pages/`, using `page(title, subtitle)` from `ui/pages/common.py`.
2. Add `"example": ("Example", build_example, "example")` to `ROUTES`.
3. Add `("example", "file")` to one of the navigation lists. Entries in `ADMIN_NAV` are Admin only.

## Rules to keep

- Check permissions in `store.py`, not only by disabling a button.
- Create labels with `label()`, which shows user-entered text as plain text.
- Give icon-only buttons a name with `icon_button(icon, name)`.
- Never signal a state with colour alone.
- Keep the synthetic-data notice on every export.

## Test

```bash
python -m pytest
```
