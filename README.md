# Forensara — Cyber Triage Desktop Prototype

A **native desktop UI prototype** for *Creating a Cyber Triage Tool to Streamline Digital Forensic Investigation*, built with PySide6 (Qt). It uses the Steel Teal & Coral glass theme by default (Graphite and Light are available in Settings). Every status has a shape and a word as well as a colour.

## What is included

- Sign-in with show/hide password, loading state, per-field validation, demo-account chooser and password recovery with an expiry countdown.
- Roles come from the signed-in account. Viewer sees the same screens with write controls disabled and explained.
- Cases with a validated create form, status changes, Admin reassignment and archiving, and a details panel (summary, evidence, findings, activity, notes).
- Tables with search, filters, sorting, column resizing, paging, row details and double-click/Enter to open.
- Evidence intake with staged states, file-type icons, per-file removal and duplicate warnings. Processing is **simulated**.
- Finding register, timeline and detail pages. Report preview and PDF/CSV/JSON export with open-file and open-folder actions.
- Global search, notifications, account page, settings (theme, density, date format, report defaults, motion).
- Shortcuts: `Ctrl+N` new case, `Ctrl+F` search (press again for global search), `Esc` close panel or dialog.

Demo records are shared by all accounts until the app closes, so you can assign a case as Admin and then sign in as the Investigator. To try pagination, sign in as Admin and use **Settings → Load larger sample dataset**.

## Important limitations

This is a UI prototype, **not a forensic tool**. All initial cases, findings, and rules are fictional. Demo account passwords are PBKDF2-hashed in a local SQLite file under the user profile. Password recovery uses a short-lived code displayed in the app; it does not send email or SMS. This is a local demonstration flow, not production authentication or a security boundary. Case and evidence demo changes still reset when the application closes; only account passwords and display preferences are saved.

Dissect parsing, YARA scanning, SHA-256 calculation, SQLite persistence for case/evidence records, verified chain of custody, and real severity scoring are not implemented. SQLite is used only for local demo-account credentials. The file picker does not read the selected file contents. It does inspect filename/extension/size metadata. Use only synthetic, non-sensitive files.

This is a native desktop window, not a website: it does not start a Streamlit server or open a browser. The project is delivered as Python source, not as a signed Windows installer or compiled `.exe`.

## Requirements

- Python 3.15.2 (latest stable release listed on python.org on December 8, 2026).
- PySide6 6.12.1 or later in the 6.x series. Qt's 6.12 release notes list initial Python 3.15 support; PyPI lists PySide6 as compatible with Python 3.15.
- ReportLab for the sample PDF export. CSV, JSON, and the rest of the app use the Python standard library.

## Run on Windows from VS Code

1. Install [Python 3.15.2 for Windows](https://www.python.org/downloads/release/python-3152/). Choose the installer that matches your computer, usually **Windows installer (64-bit)**, and enable **Add python.exe to PATH**.
2. Close and reopen VS Code. Download/extract this project ZIP, then open the `cyber-triage-desktop` folder in VS Code.
3. Choose **Terminal → New Terminal**. Confirm the terminal is in this folder by running `dir`; you should see `app.py` and `requirements.txt`.
4. Create the virtual environment:

   ```powershell
   py -3.15 -m venv .venv
   ```

5. Install the dependencies and launch the desktop window. These commands do not require PowerShell script activation:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe app.py
   ```

The app opens at the sign-in screen. First-run demo accounts are `admin` / `Admin@123`, `investigator` / `Investigate@123`, and `viewer` / `ViewOnly@123`. The recovery screen displays a demo reset code locally; no email is sent. `run_app.bat` remains available as a double-click launcher after dependencies are installed.

To create a Desktop icon, extract the ZIP and double-click `Install Desktop Icon.bat` inside the project folder. On its first run, it creates the Python environment and installs the app dependencies if needed, then adds **Forensara Cyber Triage** to your Desktop. Later, click that icon to open the app without using PowerShell. Keep the extracted project folder in the same location so the shortcut continues to work.

## macOS / Linux

```bash
python3.15 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

## Tests

The tests cover permissions, exports, local authentication and the interface itself (headless):

```bash
python -m pytest
```

## Project layout

```text
app.py             Entry point
login_ui.py        Sign-in, recovery and the top-level window
store.py           Session data, permissions and validation (no Qt)
reports.py         Report preview and PDF/CSV/JSON writers
prefs.py           Per-account display preferences
auth_store.py      Local SQLite accounts and password hashing
triage_data.py     Synthetic sample records
ui/                Theme, icons, shared widgets, dialogs, window shell
ui/pages/          One module per area of the app
tests/             Logic and interface tests
```

For where to change the theme, navigation, data and pages, read [EDITING_GUIDE.md](EDITING_GUIDE.md).

## Diagram mapping

The workflow/dataflow screens translate the original diagrams into case creation, evidence intake, integrity verification, Dissect, YARA, severity, storage, visualization, and report stages. Steps that need a real forensic backend are deliberately marked “not run” or “not connected”. Admin and Investigator/Viewer navigation follow the supplied role flowchart, with Viewer kept read-only in the UI.
## 📸 Application Preview

### Login Interface
![Forensara Login Interface](login-preview.png)

### Application Preview
![Forensara Desktop Application](preview.png)
