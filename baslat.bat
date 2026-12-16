@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set ANONYMIZED_TELEMETRY=False
if not exist .env copy .env.example .env >nul
if defined MIA_API_KEY goto run
findstr /R "^MIA_API_KEY=..*" .env >nul 2>&1
if not errorlevel 1 goto run
echo OpenRouter anahtari henuz kayitli degil. Yapistirip Enter'a bas, sadece bu bilgisayardaki .env dosyasina yazilir.
powershell -NoProfile -Command "$k=(Read-Host 'Anahtar').Trim(); if($k -notmatch '^sk-or-[A-Za-z0-9-]+$'){exit 1}; $t=(Get-Content .env) -replace '^MIA_API_KEY=.*',('MIA_API_KEY='+$k); Set-Content .env $t -Encoding ascii"
if errorlevel 1 (
  echo Bu bir OpenRouter anahtarina benzemiyor, sk-or- ile baslamali. Tekrar dene.
  pause
  exit /b 1
)
echo Kaydedildi.
:run
rem Ornek sirket sayfasi: http://127.0.0.1:8600/
start "Ornek sirket sayfasi" /min .venv\Scripts\python.exe -m http.server 8600 --bind 127.0.0.1 --directory ornek-veri\web
.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
