@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=python"
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Python не найден. Установите Python 3.12+ с python.org и запустите снова.
        pause
        exit /b 1
    )
    set "PY=py"
)

echo Устанавливаю зависимости...
%PY% -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo Не удалось установить зависимости. Проверьте интернет и Python.
    pause
    exit /b 1
)

echo Применяю миграции...
%PY% manage.py migrate --noinput

echo Запускаю сервер BoardSpace...
start "BoardSpace server" cmd /k "%PY% manage.py runserver"
timeout /t 3 >nul
start "" http://127.0.0.1:8000/

echo.
echo Сайт:   http://127.0.0.1:8000/
echo Панель: http://127.0.0.1:8000/panel/   (Admin1 / 12345678)
echo Закройте окно сервера, чтобы остановить сайт.
pause
