@echo off
title 📦 Установка зависимостей
echo ========================================
echo    Установка библиотек для бота
echo ========================================
echo.

echo 🔄 Обновляем pip...
python -m pip install --upgrade pip

echo.
echo 📦 Устанавливаем библиотеки...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ❌ Ошибка установки!
    echo Попробуйте запустить от имени администратора
    pause
    exit /b 1
)

echo.
echo ✅ Все библиотеки установлены!
echo.
pause