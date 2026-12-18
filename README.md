# Certificate Generator

A local-only web app that generates pixel-perfect PDF certificates for
training courses. It runs entirely on your own machine — there is no cloud deployment,
no external hosting, and (aside from optional auto-translation) no dependency on the
internet.

You fill in a simple Ukrainian-labeled web form (recipient names, course title, location,
month/year), and the app renders one PDF certificate per recipient by writing your
text onto the original vector certificate design (`design_assets/certificate_template.pdf`)
at the exact positions (left edges and baselines) and fonts measured from the original
certificate PDF (`design_assets/layout_spec.json`). The output is fully vector — sharp at
any zoom or print size, with selectable text. Long names/titles are automatically wrapped
(titles preferably on at most 2 lines, like the original) and, if still too large, the font
size is shrunk until everything fits neatly inside its box. Auto-translated English course
titles are written in sentence case ("Effective sales in the showroom").

## Windows: ready-to-run app (recommended for end users)

No Python, no scripts, no internet needed to start it.

1. Download `CertificateGenerator-windows.zip` from the
   [latest release](https://github.com/Yurnerroo/certificate_generator/releases/latest).
2. Unzip it anywhere (not run from inside the zip).
3. Double-click `CertificateGenerator\CertificateGenerator.exe`. The form opens
   in the browser; close the console window to quit.

The first time, Windows SmartScreen may say "Windows protected your PC",
because the app isn't code-signed: click **More info → Run anyway**. The zip
includes a `README.txt` with these instructions in Ukrainian for end users.
The last-used output folder is saved in `config.json` next to the `.exe`.

### Building and releasing the .exe

The [`Build Windows app`](.github/workflows/build-windows.yml) GitHub Actions
workflow builds the app with PyInstaller (`scripts/build_exe.py`), starts it
and generates a test certificate to make sure it works, then zips it:

- On every PR and push to `main`, the app is available under the workflow
  run's **Artifacts** (a single zip containing the `CertificateGenerator` folder).
- To publish a release, push a version tag; the zip is attached to it:

  ```
  git tag v1.0.0
  git push origin v1.0.0
  ```

To build locally on Windows instead:
`pip install -r requirements.txt -r requirements-build.txt`, then
`python scripts/build_exe.py` → `dist\CertificateGenerator\`.

## Running from source

The launcher scripts below are for developers, macOS/Linux, or if you
prefer not to use the `.exe`.

## Requirements

- **Nothing to install beforehand** — not even Python. Works on Windows, macOS and Linux.
- Internet access the first time you run it (to download Python and the
  dependencies), and for the optional auto-translation of course
  title/location into English. Everything else, including transliteration
  of names, works fully offline.

On the first run, the launcher downloads [uv](https://github.com/astral-sh/uv)
(a small, self-contained Python manager) into a local `.uv/` folder, and uv
downloads a private copy of Python 3.12 and the dependencies. No admin rights
or installer are needed, nothing is added to your system PATH, and any Python
already on your computer is left alone. Later runs reuse everything and start
in seconds. To remove it all, just delete the project folder.

## Quick start

**Windows** — double-click `run.bat`, or from a terminal in the project folder:

```
run.bat
```

**macOS / Linux** — from a terminal in the project folder:

```
./run.sh
```

(If you get "Permission denied", run `chmod +x run.sh` once, or use `bash run.sh`.)

Either script will:

1. Download uv and Python into `.uv/` (first run only).
2. Create a local virtual environment (`.venv/`) if one doesn't already exist.
3. Install dependencies from `requirements.txt`.
4. Start the app with `uvicorn` on `http://127.0.0.1:8000` and open it in your
   default browser.

To stop the server, close the terminal window or press `Ctrl+C`.

### Windows: `run.bat` does nothing / console flashes and closes instantly?

Some antivirus/endpoint-security products block `.bat` script execution
outright (with no visible error). If that happens, run the PowerShell script
directly (`run.bat` only calls it anyway):

```
Right-click run.ps1 → "Run with PowerShell"
```

or from an already-open PowerShell window:

```
powershell -ExecutionPolicy Bypass -File run.ps1
```

### Manual setup (alternative, if you already have Python 3.9+)

```
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000` in your browser.

## Using the form

The form has 7 arguments. Everything else on the certificate (logo, "СЕРТИФІКАТ /
CERTIFICATE" heading, QR code, trainer name/signature, decorative shapes) is fixed and
baked into the template image — it is not editable from the UI.

| # | Field (Ukrainian label) | Description |
|---|--------------------------|-------------|
| 1 | **Імена отримувачів** | One row per recipient: a Ukrainian name field and, right next to it, an optional English name field. Click **"+ Додати отримувача"** to add another row. The number of rows (with a non-empty Ukrainian name) determines how many PDF certificates are generated. |
| 2 | **Імена отримувачів (англ.)** | The English field next to each recipient's Ukrainian name. Optional per recipient — leave it blank and it's automatically transliterated to Latin script using the official Ukrainian national transliteration table (Resolution of the Cabinet of Ministers of Ukraine No. 55, 2010 — the same rules used for passports). Some recipients can have a custom English spelling while others are auto-transliterated, in the same request. |
| 3 | **Назва тренінгу** | Text input, the course/training title in Ukrainian. |
| 4 | **Назва тренінгу (англ.)** | Optional text input. If left blank, it's auto-translated from Ukrainian using a free translation service. If translation fails (e.g. no internet), the field is left blank and a warning is shown — you can fill it in manually and regenerate. |
| 5 | **Локація** | Text input, location in Ukrainian (e.g. `м. Івано-Франківськ, Україна`). |
| 6 | **Локація (англ.)** | Optional text input, same auto-translate-with-fallback behavior as field 4. |
| 7 | **Дата (Місяць, Рік)** | A month dropdown (Ukrainian month names) and a year selector. Together they produce both the Ukrainian date string (e.g. `Липень, 2026`) and the English date string (e.g. `July, 2026`) automatically. |

**City autocomplete (Локація):** start typing a city (e.g. `рів`) and pick it from the list
— both fields are filled in the certificate format: `м. Рівне, Україна` / `Rivne city, Ukraine`.
The list has all 461 cities of Ukraine from the official KATOTTG codifier
(`app/static/ua_cities.json`, built by `scripts/build_city_list.py`; English names use the
official transliteration). If the place isn't in the list, just type it as before — it is kept
as typed and the English field is auto-translated.

### Output folder

Use the **"Огляд..."** (Browse) button to open a native OS folder-picker dialog, or type/paste
a path directly into the text field. The last folder you used is remembered between runs
(stored locally in a gitignored `config.json`). The folder is created automatically if it
doesn't exist. After generation, a success summary lists the generated files and lets you
open the output folder directly (Windows only).

Generated filenames are sanitized and numbered, e.g. `01_Ivan_Petrenko.pdf`,
`02_Koval_Mariia.pdf`.

## Error handling

The app validates input and reports problems in Ukrainian directly in the UI, including:

- An empty list of recipient names (all rows blank).
- Translation/transliteration failures (translation falls back to a blank field with a
  warning; transliteration is fully offline and does not fail on network issues).
- An invalid or unwritable output folder.

## Project structure

```
app/
  main.py                     FastAPI app: routes, request validation, orchestration
  config.py                   Persists the last-used output folder to config.json
  paths.py                    Resource/data folder locations (source vs. packaged .exe)
  services/
    transliteration.py        UA -> Latin transliteration (Resolution No. 55/2010)
    translation.py            UA -> EN auto-translation with graceful fallback
    dates.py                  Ukrainian month names and UA/EN date formatting
    certificate.py            Core rendering engine: layout, wrap+shrink autofit, PDF export
  templates/index.html        Single-page form UI
  static/style.css, app.js    Styling and frontend behavior
design_assets/                 Certificate template, logo, layout spec, fonts, reference PDF
tests/                          Integration test suite (see "Running tests" below)
requirements.txt
requirements-dev.txt             Extra dependencies needed only to run the test suite
run.sh / run.ps1 / run.bat      Launcher scripts (run.bat just calls run.ps1)
launcher.py                     Entry point of the packaged .exe
scripts/build_exe.py            PyInstaller build of the .exe
requirements-build.txt          Extra dependency needed only to build the .exe
packaging/README.txt            Ukrainian end-user instructions shipped in the zip
.github/workflows/              CI: builds, smoke-tests and releases the Windows .exe
```

## Running tests

An integration test suite covers the API, the rendering engine, and the previously
reported layout bugs (long names/titles, every month's date string, the location/signature
overlap, and the exact background color match), so regressions are caught automatically.

```
# run ./run.sh (or run.bat) once first, so .uv/ and .venv/ exist, then:

# macOS / Linux
UV_PYTHON_INSTALL_DIR=.uv/python .uv/bin/uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/python -m pytest --html=tests/report.html --self-contained-html

# Windows (PowerShell)
$env:UV_PYTHON_INSTALL_DIR = ".uv\python"
.uv\bin\uv.exe pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest --html=tests/report.html --self-contained-html
```

This generates real PDF certificates for every test case under `tests/output/` (so you can
open and visually inspect any of them) plus a human-readable `tests/report.html` summary.
Both are gitignored — they're regenerated on every run and are not meant to be committed.

## Design assets

`design_assets/` contains the vector certificate background `certificate_template.pdf`
(the original design with only the sample text of the 4 dynamic boxes removed; rebuild it
with `python scripts/make_vector_template.py`), the older raster `certificate_template.png`
(used only by the dev comparison scripts), the standalone logo, the exact box layout/fonts/colors extracted from
the original certificate PDF, and metric-compatible open-source fonts (Arimo, OFL
licensed) used as substitutes for Arial/Arial-Bold. These are treated as fixed design
inputs and are not modified by the app at runtime.
