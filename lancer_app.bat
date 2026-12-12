@echo off
echo.
echo  ========================================
echo   AgriPredict eFarms - M2 UNA 2025-2026
echo  ========================================
echo.
cd /d "%~dp0"

if exist "C:\Python313\python.exe" (
    "C:\Python313\python.exe" -m streamlit run streamlit_app/app.py --server.port 8501
) else (
    python -m streamlit run streamlit_app/app.py --server.port 8501
)
pause
