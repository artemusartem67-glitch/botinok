@echo off
title 🤖 WordBan Bot
echo ========================================
echo    Запуск WordBan Bot
echo ========================================
echo.

REM Проверяем, установлен ли Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не найден!
    echo.
    echo 📥 Скачайте Python с сайта: https://python.org
    echo Не забудьте поставить галочку "Add Python to PATH"
    pause
    exit /b
)

REM Проверяем, установлены ли зависимости
echo 🔍 Проверка зависимостей...
pip show aiogram >nul 2>&1
if errorlevel 1 (
    echo.
    echo ⚠️ Библиотеки не найдены!
    echo 📦 Устанавливаю зависимости...
    echo.
    call install_deps.bat
    if errorlevel 1 (
        echo.
        echo ❌ Ошибка установки зависимостей!
        pause
        exit /b
    )
)

echo.
echo ✅ Все готово к запуску!
echo.

REM Запускаем бота
python main.py

REM Если бот упал, показываем ошибку
if errorlevel 1 (
    echo.
    echo ❌ Бот завершился с ошибкой!
    echo Нажмите любую клавишу для выхода...
    pause >nul
)