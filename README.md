# KHIDMAT LOOP
Rescue Food. Restore Hope. Needs Python 3.10+ and, for styling and charts, internet access (Bootstrap and Chart.js come from a CDN).

## Run on Windows (Visual Studio 2026)
1. Extract `KHIDMAT_LOOP_COMPLETE.zip`.
2. In Visual Studio: File > Open > Folder, and choose `KHIDMAT_LOOP_COMPLETE`.
3. View > Terminal.
4. `python -m venv .venv`
5. PowerShell: `.venv\Scripts\Activate.ps1` (Command Prompt: `.venv\Scripts\activate.bat`)
6. `python -m pip install -r requirements.txt`
7. `flask --app app init-db`
8. `python -m database.seed`
9. `flask --app app run --debug`
10. Open http://127.0.0.1:5000

Stop with Ctrl+C. Restart by repeating steps 5 and 9. Test with `python -m unittest discover -s tests -v`.

## Demo logins (password `Demo@12345`)
admin@example.com, donor@example.com, donor2@example.com, recipient@example.com, recipient2@example.com, volunteer@example.com, volunteer2@example.com

To use another admin password, set `$env:ADMIN_PASSWORD="..."` before the first seed.

## Settings and data
Copy `.env.example` to `.env` and set `SECRET_KEY`; without it, restarting logs everyone out.
The database is `instance/khidmat.db`. Delete it and repeat steps 7 and 8 to reset (also do this if demo deadlines have passed).
No Gemini key is used: AI assistance is not included in this version.

## Troubleshooting
- Script activation blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`, then activate again.
- `flask` or module not found: activate `.venv` and repeat step 6.
- `python` not found: try `py -m venv .venv`.
- Port in use: add `--port 5001`.

## Vercel (temporary demo only)
Set `SECRET_KEY` and `ADMIN_PASSWORD` under Project Settings > Environment Variables, then redeploy. The database is in `/tmp`, so accounts and records can disappear or differ between requests.
