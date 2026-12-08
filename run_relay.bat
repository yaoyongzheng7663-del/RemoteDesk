@echo off
chcp 65001 >nul
cd /d %~dp0
echo ============================================
echo  RemoteDesk 公网中继服务器
echo  需部署在有公网IP的机器上，并放行端口（默认9000）
echo ============================================
echo.
python -m remote_desk.relay --port 9000
pause