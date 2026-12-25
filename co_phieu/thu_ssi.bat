@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
if not exist ssi_key.txt (
    echo Chua co file ssi_key.txt.
    echo Tao file ssi_key.txt trong thu muc co_phieu: dong 1 = ConsumerID, dong 2 = ConsumerSecret ^(lay tren iBoard SSI^).
    pause
    exit /b 1
)
%PY% -c "import sys; sys.path.insert(0,'.'); from dudoan import ssi; print(ssi.thu())"
pause
