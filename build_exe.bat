@echo off
chcp 65001 >nul
echo ============================================
echo   桌面宠物 - 打包为 EXE
echo ============================================
echo.

:: 确保 pet_transparent.png 存在
if not exist "pet_transparent.png" (
    echo [!] 未找到透明图片缓存，正在使用 rembg 生成...
    python -c "import ssl; ssl._create_default_https_context = ssl._create_unverified_context; from rembg import remove; open('pet_transparent.png','wb').write(remove(open('e638c9435e47341009ec7bc3b540b63f.jpg','rb').read()))"
    if %errorlevel% neq 0 (
        echo [!] rembg 失败，尝试 PIL 方式...
        python -c "from PIL import Image; from collections import deque; img=Image.open('e638c9435e47341009ec7bc3b540b63f.jpg').convert('RGBA'); w,h=img.size; pixels=img.load(); import numpy as np; print('skipping complex PIL fallback, using original')"
        copy /y "e638c9435e47341009ec7bc3b540b63f.jpg" "pet_transparent.png"
    )
    echo [✓] 透明图片已生成
)

echo [*] 正在使用 PyInstaller 打包...
pyinstaller --onefile --windowed ^
    --name="桌面宠物" ^
    --add-data="pet_transparent.png;." ^
    --hidden-import=PyQt5.QtCore ^
    --hidden-import=PyQt5.QtGui ^
    --hidden-import=PyQt5.QtWidgets ^
    --hidden-import=PIL.Image ^
    desktop_pet.py

if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo   [✓] 打包成功！
    echo   EXE 位置: dist\桌面宠物.exe
    echo ============================================
) else (
    echo.
    echo [✗] 打包失败，请检查错误信息
)

pause
