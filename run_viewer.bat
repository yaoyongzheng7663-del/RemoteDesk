@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo  RemoteDesk 主控端 - 局域网直连
echo  会自动打开浏览器显示被控端画面
echo ============================================
echo.
set /p TARGET=请输入被控端 IP:端口 (例如 192.168.1.5:8000):
python -m remote_desk.viewer --target %TARGET%
pause