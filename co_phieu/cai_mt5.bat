@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
echo Dang cai thu vien MetaTrader5 (de lay gia tu MT5)...
%PY% -m pip install -q MetaTrader5 || (
    echo.
    echo Cai MetaTrader5 that bai. Thu vien nay chi co cho Windows va mot so ban Python
    echo ^(thuong la 3.8 - 3.13^). Neu dang dung Python moi hon, cai them Python 3.12 tu python.org.
    pause
    exit /b 1
)
echo.
echo Kiem tra ket noi MT5 (hay MO MT5 va DANG NHAP tai khoan truoc)...
%PY% -c "import sys; sys.path.insert(0,'.'); from dudoan import mt5; ok=mt5.co_mt5(); print('Ket noi MT5:', 'OK' if ok else mt5.ly_do()); [print(' ', m, '->', mt5.ten_ma(m)) for m in ('EURUSD','XAUUSD','BTCUSD')] if ok else None"
echo.
echo Neu ten ma sai, ghi tay vao file mt5_ma.json, vi du: {"XAUUSD": "GOLD.i"}
pause
