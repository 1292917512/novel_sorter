#!/bin/bash

# Linux 版本的 PyInstaller 打包脚本
# 使用方法：chmod +x pack_linux.sh && ./pack_linux.sh

echo "开始打包 Linux 版本..."

# 执行 PyInstaller 打包命令，输出到 bulid/dist 目录
pyinstaller --onefile --windowed --clean --name AnelfTools -i ../resources/app.ico ../main.py --upx-dir=upx --distpath=../bulid/dist

# 检查打包是否成功
if [ $? -eq 0 ]; then
    echo "打包完成！可执行文件位于 ../bulid/dist/ 目录下"
else
    echo "打包失败，请检查错误信息"
    exit 1
fi
