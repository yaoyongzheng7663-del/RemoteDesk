@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo  RemoteDesk 被控端 - 公网中继模式
echo  需要先在一台有公网IP的机器上跑 run_relay.bat
echo ============================================
echo.
set /p RELAY=请输入中继服务器 IP:端口 (例如 1.2.3.4:9000):
set /p ROOM=请输入房间号 (两端要一致):
python -m remote_desk.host --relay %RELAY% --room %ROOM%
pause