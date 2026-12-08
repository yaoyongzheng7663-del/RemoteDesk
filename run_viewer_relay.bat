@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo  RemoteDesk 主控端 - 公网中继模式
echo  会自动打开浏览器显示被控端画面
echo ============================================
echo.
set /p RELAY=请输入中继服务器 IP:端口 (例如 1.2.3.4:9000):
set /p ROOM=请输入房间号 (与被控端一致):
python -m remote_desk.viewer --target %RELAY% --room %ROOM%
pause