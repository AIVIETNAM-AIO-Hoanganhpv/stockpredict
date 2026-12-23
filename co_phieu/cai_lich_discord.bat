@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist discord_webhook.txt (
    echo Chua co file discord_webhook.txt.
    echo Tao file nay trong thu muc co_phieu, dan URL webhook Discord vao ^(1 dong^), luu lai roi chay lai.
    pause
    exit /b 1
)
echo Tao lich chay bao Discord moi gio (phut 12) tren may nay...
schtasks /Create /SC HOURLY /MO 1 /ST 00:12 /TN "StockPredict Discord MT5" /TR "\"%~dp0bao_discord_mt5.bat\"" /F
echo.
echo Gui 1 tin thu...
set PY=py
where py >nul 2>nul || set PY=python
%PY% bao_discord.py --thu
echo.
echo Xong. Xoa lich: schtasks /Delete /TN "StockPredict Discord MT5" /F
echo Luu y: may phai bat va MT5 phai mo thi moi lay duoc gia MT5 (khong co MT5 se dung Yahoo).
pause
