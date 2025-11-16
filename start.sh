#!/bin/bash

echo ""
echo "============================================================"
echo "   启动贪吃蛇战场服务器"
echo "============================================================"
echo ""
echo "本机访问: http://localhost:8000"
echo ""
echo "局域网访问提示:"
echo "1. 运行 ifconfig 或 ip addr 查看本机IP地址 (例如: 192.168.1.100)"
echo "2. 局域网其他设备访问: http://你的IP:8000"
echo "3. 如无法访问，请检查防火墙设置 (sudo ufw allow 8000/tcp)"
echo ""

python3 main.py

