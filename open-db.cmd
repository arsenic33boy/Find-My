@echo off
setlocal
set "viewer=%ProgramFiles%\DB Browser for SQLite\DB Browser for SQLite.exe"
set "dbfile=%~dp0backend\instance\find_my.db"
if not exist "%viewer%" (
    echo DB Browser for SQLite was not found in Program Files.
    exit /b 1
)
if not exist "%dbfile%" (
    echo Default database not found. Check DATABASE_URL or run init-db.
    exit /b 1
)
start "" "%viewer%" --read-only "%dbfile%"
