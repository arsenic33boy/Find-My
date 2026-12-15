# Find My

A university lost and found app with a Persian interface, built with Flask, SQLite and JavaScript. Students report lost or found items, search active listings and contact reporters by university email. Staff can mark items as returned or hide inappropriate listings.

**[Download the English guide (Word)](docs/Find-My-Guide-EN.docx)** for account setup, testing, SQLite inspection and troubleshooting.

## Quick start on Windows

Install Python 3.10 or later. Run these commands in PowerShell from the project root for a local demo.

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
.\.venv\Scripts\python.exe -m flask --app run seed-demo
cd ..
.\start.cmd
```

Open [Find My](http://127.0.0.1:5057/). Save the passwords printed when `seed-demo` creates `student@demo.test` and `admin@demo.test`. For later runs, use `.\start.cmd`.

## Tests

Run all Python tests or just the five workflow scenarios. Both use isolated databases.

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -q
.\backend\.venv\Scripts\python.exe -m pytest -m workflow -v
```

## Project references

[Requirements](docs/SRS.md) · [Architecture](docs/design/architecture.md) · [API](backend/API.md) · [Data model](docs/data-model.md) · [SQLite queries](docs/browse.sql)

## Contributors

[isetareh](https://github.com/isetareh), [yasinNik](https://github.com/yasinNik), [Alihn2005](https://github.com/Alihn2005), [Benyamin-mirzajavadi](https://github.com/Benyamin-mirzajavadi) and [RealMorteza](https://github.com/RealMorteza)
