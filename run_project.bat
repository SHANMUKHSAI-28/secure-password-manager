@echo off
echo ============================================================
echo   Secure Password Manager
echo ============================================================
echo.
echo NOTE: Make sure you have set your MONGODB_URL in the .env file!
echo.

REM Install dependencies if needed
py -m pip install -r requirements.txt

echo.
echo Starting the application...
echo Open http://127.0.0.1:5000 in your browser
echo.
py app.py

pause
