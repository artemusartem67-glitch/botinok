@echo off
echo Остановка бота...
taskkill /f /im python.exe /fi "WINDOWTITLE eq WordBan Bot"
echo Бот остановлен!
pause