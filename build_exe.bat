@echo off
chcp 65001 >nul
echo ============================================
echo   桌面宠物 - 打包为独立 EXE
echo ============================================
echo.

:: 检查透明缓存
if not exist "pet_transparent.png" (
    echo [!] 未找到 pet_transparent.png，正在生成...
    python -c "import ssl; ssl._create_default_https_context = ssl._create_unverified_context; from rembg import remove; open('pet_transparent.png','wb').write(remove(open('e638c9435e47341009ec7bc3b540b63f.jpg','rb').read())); print('OK')"
    if %errorlevel% neq 0 (
        echo [!] rembg 失败，请手动准备透明 PNG 或检查网络
        pause
        exit /b 1
    )
)

echo [*] 清理旧构建...
rmdir /s /q build dist 2>nul
del /q *.spec 2>nul

echo [*] 开始 PyInstaller 打包...
pyinstaller --onefile --windowed ^
    --name="DesktopPet" ^
    --add-data="pet_transparent.png;." ^
    --hidden-import=PyQt5.QtCore ^
    --hidden-import=PyQt5.QtGui ^
    --hidden-import=PyQt5.QtWidgets ^
    --hidden-import=PIL.Image ^
    --hidden-import=multiprocessing ^
    --exclude-module=rembg ^
    --exclude-module=onnxruntime ^
    --exclude-module=numba ^
    --exclude-module=scipy ^
    --exclude-module=scikit-image ^
    --exclude-module=pymatting ^
    --exclude-module=pooch ^
    --exclude-module=tqdm ^
    --exclude-module=jsonschema ^
    --exclude-module=jsonschema_specifications ^
    --exclude-module=referencing ^
    --exclude-module=rpds ^
    --exclude-module=tifffile ^
    --exclude-module=imageio ^
    --exclude-module=networkx ^
    --exclude-module=lazy_loader ^
    desktop_pet.py

if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo   [✓] 打包成功！
    echo   EXE: dist\DesktopPet.exe
    echo.
    echo   将角色图片 .jpg 放在 EXE 同目录即可运行
    echo ============================================
) else (
    echo.
    echo [✗] 打包失败
)

pause
