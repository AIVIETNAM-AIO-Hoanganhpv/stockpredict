@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Bao tin hieu ve Discord dung gia MT5 (chay boi Task Scheduler moi gio, hoac bam dup de chay tay).
rem Can: file discord_webhook.txt chua URL webhook; MT5 dang mo va dang nhap.
set PY=py
where py >nul 2>nul || set PY=python
%PY% bao_discord.py >> bao_cao\discord_may_nha.log 2>&1
