@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo  RemoteDesk 被控端 - 局域网监听模式
echo  启动后把屏幕上显示的"本机 IP:端口"告诉主控端
echo ============================================
echo.
python -m remote_desk.host --port 8000
pause