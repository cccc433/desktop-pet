# 🐱 桌面宠物 (Desktop Pet)

一个可爱的 Windows 桌面宠物程序，支持透明窗口、鼠标交互、动画和对话气泡。

## ✨ 功能

- 🖼️ **透明窗口** — 自动去除图片背景，角色悬浮在桌面上
- 🖱️ **鼠标拖拽** — 左键按住拖动，把宠物放到任何位置
- 🎯 **点击互动** — 点击宠物触发随机动画（跳跃、压扁回弹、左右抖动、双连跳）
- 💬 **对话气泡** — 互动时随机显示有趣的中文对话，气泡不遮挡角色
- 📏 **滚轮缩放** — 鼠标滚轮调整大小（30% ~ 250%）
- 📋 **右键菜单** — 调整大小、置顶开关、退出程序
- 💾 **记忆位置** — 自动保存位置、大小和置顶设置

## 📦 直接使用（推荐）

1. 从 [Releases](../../releases) 页面下载最新的 `DesktopPet.exe`
2. 将 **一张角色图片**（`.jpg` 或 `.png`）放在 EXE 同目录下
3. 双击 `DesktopPet.exe` 即可运行
4. 首次运行会自动去除图片背景（需要联网下载模型，约 168MB）
5. 后续启动直接使用缓存的透明图片，无需联网

## 🔧 从源码运行

```bash
# 1. 克隆仓库
git clone https://github.com/YOUR_USERNAME/desktop-pet.git
cd desktop-pet

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python desktop_pet.py
```

## 🏗️ 自行打包

```bash
# 安装依赖
pip install -r requirements.txt

# 运行打包脚本
build_exe.bat

# 或手动打包
pyinstaller --onefile --windowed \
    --name="DesktopPet" \
    --add-data="pet_transparent.png;." \
    --hidden-import=PyQt5.QtCore \
    --hidden-import=PyQt5.QtGui \
    --hidden-import=PyQt5.QtWidgets \
    --hidden-import=PIL.Image \
    --exclude-module=rembg \
    --exclude-module=onnxruntime \
    desktop_pet.py
```

## 🎮 操作说明

| 操作 | 效果 |
|------|------|
| 左键拖拽 | 移动宠物位置 |
| 左键点击 | 触发随机互动 + 对话气泡 |
| 鼠标滚轮 | 缩放宠物大小 |
| 右键菜单 | 调整大小 / 置顶开关 / 退出 |

## 📁 文件说明

```
desktop-pet/
├── desktop_pet.py          # 主程序
├── build_exe.bat            # Windows 打包脚本
├── requirements.txt         # Python 依赖
├── README.md               # 说明文档
├── .gitignore              # Git 忽略规则
└── *.jpg / *.png           # 角色图片及透明缓存
```

## 🛠️ 技术栈

- Python 3
- PyQt5 — GUI 框架
- Pillow (PIL) — 图像处理
- rembg — AI 背景去除
- PyInstaller — 打包 EXE

## 📜 License

MIT
