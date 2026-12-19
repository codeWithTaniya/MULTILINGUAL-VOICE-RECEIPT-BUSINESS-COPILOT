# Multilingual Voice Receipt Business Copilot

A multilingual AI assistant that helps small Indian shops record sales, manage customer credit (udhaar), track inventory, and process supplier receipts while validating financial changes before they are saved.

## Requirements

- Python 3.13.17 (verified in the review environment; Windows instructions below use PowerShell)
- Packages listed in `requirements.txt`

## Setup on Windows (PowerShell)

Open PowerShell in the repository root and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual environment activation, use the environment's Python directly, for example `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe ...` for later commands.

### Windows note: "DLL load failed" (Application Control policy)

Some Windows PCs block certain compiled packages. If you see this error, install an older prebuilt version. These versions worked on Python 3.14 (Windows):

```powershell
python -m pip install --force-reinstall --no-cache-dir xxhash==3.6.0
python -m pip install --force-reinstall --no-cache-dir --only-binary=:all: "ormsgpack<1.13"
```

These differ from the versions pinned in `requirements.txt`, so use them only if you are blocked.

## Initialize the local database

From the repository root, set `PYTHONPATH` so Python can import both the AI workflow and backend packages, then create the SQLite tables:

```powershell
$env:PYTHONPATH = ".;backend"
python -m app.database.init_db
```

By default, the database is a local SQLite file. You can override its location with `DATABASE_URL` in a `.env` file; `.env.example` shows the available settings.

## Run the API locally

In the same PowerShell session, start the development server:

```powershell
$env:PYTHONPATH = ".;backend"
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to explore the API. The root endpoint is `http://127.0.0.1:8000/`.

## Run the tests

Run each existing test file from the repository root in PowerShell:

```powershell
$env:PYTHONPATH = ".;backend"
python tests/test_business_graph.py
python tests/test_approval_pause.py
python tests/test_api_and_approval.py
```

Each command runs that file directly. The tests in `test_api_and_approval.py` use an isolated in-memory SQLite database, so they do not write business records to the normal local database. The files use Python assertions and `unittest`; `pytest` is not listed in `requirements.txt`.

## Testing documentation

All testing documents are in the `docs` folder:

- `docs/testing/test_cases.md`: 20 test cases with actual results
- `docs/testing/test_results.md`: summary of the test run
- `docs/testing/bug_reports.md`: bugs and observations
- `docs/sample_data/voice_commands.md`: 37 sample commands in English, Hindi and Hinglish

To repeat the manual API tests, start the server with `python -m uvicorn app.main:app`, open `http://127.0.0.1:8000/docs` and follow `docs/testing/test_cases.md`.
