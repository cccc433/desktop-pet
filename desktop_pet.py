#!/usr/bin/env python3
"""
桌面宠物 - Windows Desktop Pet
一个可爱的桌面宠物程序，支持透明窗口、鼠标交互、动画和对话气泡。
"""

import sys
import os
import random
import json
from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QMenu, QAction, QApplication, QInputDialog, QMessageBox,
)
from PyQt5.QtCore import (
    Qt, QPoint, QPropertyAnimation, QEasingCurve,
    QSequentialAnimationGroup, QParallelAnimationGroup,
    pyqtProperty, QTimer, QRect,
)
from PyQt5.QtGui import (
    QPainter, QPixmap, QTransform, QColor, QFont,
    QFontMetrics, QPen, QBrush, QPainterPath, QCursor,
)

from PIL import Image
from collections import deque

# ============================================================
# 对话气泡语料库
# ============================================================
DIALOGUES = [
    "别点我啦~",
    "嘻嘻，好痒！",
    "哎呀！",
    "今天天气真好~",
    "你干嘛呀？",
    "呜呜，好痛！",
    "哈哈哈！",
    "哼！不理你了",
    "快来陪我玩~",
    "咕噜咕噜...",
    "什么？！",
    "主人最好啦~",
    "哇塞！",
    "好困呀...",
    "吃饭了吗？",
    "不要再戳了！",
    "略略略~",
    "耶！✌️",
    "略~",
    "???",
    "有被冒犯到！",
    "我跳！",
    "蹦跶蹦跶~",
    "啊咧？",
    "在呢在呢~",
    "摸鱼中...",
    "今天也要开心哦~",
    "呼噜呼噜~",
    "诶嘿~",
    "呜哇！",
    "别别别...",
    "我错了！",
    "嘿嘿嘿~",
    "你真好~",
    "晚安...Zzz",
    "早上好！",
    "下午茶时间~",
    "加油！",
    "你是最棒的！",
    "❤️",
]


# ============================================================
# 气泡控件
# ============================================================
class BubbleWidget(QWidget):
    """对话气泡控件，绘制圆角矩形背景 + 文字"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = ""
        self.bubble_color = QColor(255, 255, 255, 230)
        self.border_color = QColor(200, 200, 200)
        self.text_color = QColor(60, 60, 60)
        self.font = QFont("Microsoft YaHei", 11)
        self._opacity = 1.0
        self.hide()
        self.setFixedHeight(48)

    def setText(self, text: str):
        self.text = text
        fm = QFontMetrics(self.font)
        text_width = fm.horizontalAdvance(text) + 24
        self.setFixedWidth(max(text_width, 80))
        self.update()

    def paintEvent(self, event):
        if not self.text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(self._opacity)

        # 圆角矩形背景
        rect = self.rect().adjusted(4, 4, -4, -4)
        path = QPainterPath()
        path.addRoundedRect(QRect(4, 4, rect.width(), rect.height()), 10, 10)
        painter.setBrush(QBrush(self.bubble_color))
        painter.setPen(QPen(self.border_color, 1.5))
        painter.drawPath(path)

        # 小尾巴（三角形）
        tail_w = 8
        tail_h = 6
        cx = self.width() // 2
        bottom = rect.bottom() + 1
        tail_path = QPainterPath()
        tail_path.moveTo(cx - tail_w, bottom)
        tail_path.lineTo(cx, bottom + tail_h)
        tail_path.lineTo(cx + tail_w, bottom)
        tail_path.closeSubpath()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(self.bubble_color))
        painter.drawPath(tail_path)

        # 文字
        painter.setPen(self.text_color)
        painter.setFont(self.font)
        painter.drawText(self.rect().adjusted(8, 6, -8, -12), Qt.AlignCenter, self.text)

    def get_opacity(self):
        return self._opacity

    def set_opacity(self, value):
        self._opacity = value
        self.update()

    opacity = pyqtProperty(float, get_opacity, set_opacity)


# ============================================================
# 宠物渲染控件
# ============================================================
class PetWidget(QWidget):
    """绘制宠物图像，支持变形（压扁、位移、抖动）"""

    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self._pixmap = pixmap
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._offset_x = 0.0
        self._offset_y = 0.0
        self.resize(pixmap.size())

    def setPixmap(self, pixmap: QPixmap):
        self._pixmap = pixmap
        self.resize(pixmap.size())
        self.update()

    def paintEvent(self, event):
        if self._pixmap.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        # 构建变换：以底部中心为原点
        transform = QTransform()
        transform.translate(w / 2, h)
        transform.scale(self._scale_x, self._scale_y)
        transform.translate(-w / 2, -h)

        painter.setTransform(transform)
        painter.drawPixmap(
            int(self._offset_x), int(self._offset_y),
            self._pixmap
        )

    # ---- 可动画属性 ----
    def get_scale_x(self):
        return self._scale_x

    def set_scale_x(self, value):
        self._scale_x = value
        self.update()

    def get_scale_y(self):
        return self._scale_y

    def set_scale_y(self, value):
        self._scale_y = value
        self.update()

    def get_offset_x(self):
        return self._offset_x

    def set_offset_x(self, value):
        self._offset_x = value
        self.update()

    def get_offset_y(self):
        return self._offset_y

    def set_offset_y(self, value):
        self._offset_y = value
        self.update()

    scale_x = pyqtProperty(float, get_scale_x, set_scale_x)
    scale_y = pyqtProperty(float, get_scale_y, set_scale_y)
    offset_x = pyqtProperty(float, get_offset_x, set_offset_x)
    offset_y = pyqtProperty(float, get_offset_y, set_offset_y)


# ============================================================
# 主窗口
# ============================================================
class DesktopPet(QWidget):
    """桌面宠物主窗口"""

    SETTINGS_FILE = "pet_settings.json"
    CACHE_IMG = "pet_transparent.png"
    SCALE_MIN = 0.3
    SCALE_MAX = 2.5
    BUBBLE_HEIGHT = 54

    def __init__(self, image_path: str):
        super().__init__()
        self.image_path = image_path
        self.scale_factor = 1.0
        self.dragging = False
        self.drag_start = QPoint()
        self.window_drag_start = QPoint()
        self.is_animating = False
        self.always_on_top = True
        self.base_pixmap: QPixmap | None = None
        self.anim_group: QSequentialAnimationGroup | None = None
        self.bubble_timer: QTimer | None = None

        # 加载并处理图片
        self.load_image()

        # 设置窗口
        self.init_window()

        # 加载设置
        self.load_settings()

        # 显示
        self.show()

    # ========================================================
    # 图片加载 & 背景去除
    # ========================================================
    def load_image(self):
        """加载图片，若需要则去除背景"""
        # 优先查找透明缓存（支持 PyInstaller _MEIPASS 和同目录）
        cache_path = self._find_cache()
        if cache_path and cache_path.exists():
            pix = QPixmap(str(cache_path))
            if not pix.isNull():
                self.base_pixmap = pix
                return

        # 从原图生成透明背景
        cache_path = self._get_writable_cache_path()
        if not cache_path:
            return

        # 尝试用 rembg 去除背景
        success = self._remove_bg_rembg(cache_path)
        if not success:
            # 回退：PIL 泛洪填充去背景
            success = self._remove_bg_pil(cache_path)
        if not success:
            # 最终回退：直接用原图
            print("使用原图（未去背景）")
            self.base_pixmap = QPixmap(self.image_path)

    def _find_cache(self) -> Path | None:
        """在各种可能的位置查找透明图片缓存"""
        # 1) 同目录
        p = self._settings_dir() / self.CACHE_IMG
        if p.exists():
            return p
        # 2) PyInstaller _MEIPASS (bundled)
        try:
            meipass = Path(sys._MEIPASS)
            p = meipass / self.CACHE_IMG
            if p.exists():
                return p
        except Exception:
            pass
        # 3) 原图所在目录
        p = Path(self.image_path).parent / self.CACHE_IMG
        if p.exists():
            return p
        return None

    def _get_writable_cache_path(self) -> Path | None:
        """获取可写入的缓存路径"""
        p = self._settings_dir() / self.CACHE_IMG
        try:
            p.touch()
            return p
        except Exception:
            import tempfile
            return Path(tempfile.gettempdir()) / self.CACHE_IMG

    def _remove_bg_rembg(self, cache_path: Path) -> bool:
        try:
            import ssl
            ssl._create_default_https_context = ssl._create_unverified_context
            from rembg import remove
            with open(self.image_path, "rb") as f:
                input_data = f.read()
            output_data = remove(input_data)
            with open(cache_path, "wb") as f:
                f.write(output_data)
            self.base_pixmap = QPixmap(str(cache_path))
            print("rembg 背景去除成功")
            return True
        except Exception as e:
            print(f"rembg 失败: {e}")
            return False

    def _remove_bg_pil(self, cache_path: Path) -> bool:
        """使用 PIL 泛洪填充 + 边缘扩展去背景"""
        try:
            from PIL import Image

            img = Image.open(self.image_path).convert("RGBA")
            w, h = img.size
            pixels = img.load()

            # 采样四角 + 四边中点获取背景色区域
            sample_points = [
                (0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
                (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2),
            ]
            bg_colors = []
            for px, py in sample_points:
                r, g, b, a = pixels[px, py]
                bg_colors.append((r, g, b))

            # 平均背景色
            avg_r = sum(c[0] for c in bg_colors) // len(bg_colors)
            avg_g = sum(c[1] for c in bg_colors) // len(bg_colors)
            avg_b = sum(c[2] for c in bg_colors) // len(bg_colors)

            # 颜色距离阈值
            threshold = 60

            # BFS 泛洪填充从所有边缘像素
            visited = set()
            q = deque()

            # 初始化：所有边缘像素
            for x in range(w):
                q.append((x, 0))
                q.append((x, h - 1))
            for y in range(1, h - 1):
                q.append((0, y))
                q.append((w - 1, y))

            while q:
                x, y = q.popleft()
                if (x, y) in visited:
                    continue
                if not (0 <= x < w and 0 <= y < h):
                    continue

                r, g, b, a = pixels[x, y]
                dist = ((r - avg_r) ** 2 + (g - avg_g) ** 2 + (b - avg_b) ** 2) ** 0.5

                if dist < threshold:
                    visited.add((x, y))
                    # 设为透明
                    pixels[x, y] = (r, g, b, 0)
                    # 扩展到四邻域
                    for nx, ny in [(x+1, y), (x-1, y), (x, y+1), (x, y-1)]:
                        if (nx, ny) not in visited:
                            q.append((nx, ny))

            img.save(cache_path)
            self.base_pixmap = QPixmap(str(cache_path))
            print("PIL 泛洪填充背景去除成功")
            return True
        except Exception as e:
            print(f"PIL 去背景失败: {e}")
            return False

    # ========================================================
    # 窗口初始化
    # ========================================================
    def init_window(self):
        """设置透明无边框置顶窗口"""
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        # 先创建气泡（需要占位计算窗口宽度）
        self.bubble = BubbleWidget(self)
        self.bubble.setText(" ")  # 占位，获得初始宽度

        # 创建宠物控件
        self.pet = PetWidget(self.base_pixmap, self)

        # 计算初始大小
        self.apply_scale()

        # 居中并确保在屏幕内
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            (screen.width() - self.width()) // 2,
            (screen.height() - self.height()) // 2,
        )

        self.layout_children()
        self.bubble.hide()  # 初始隐藏气泡

        # 气泡定时器
        self.bubble_timer = QTimer(self)
        self.bubble_timer.setSingleShot(True)
        self.bubble_timer.timeout.connect(self.hide_bubble)

        # 保存淡入淡出动画引用防止被 GC
        self._fade_anim = None

    def layout_children(self):
        """布局气泡（上）和宠物（下）"""
        pw = self.pet.width()
        # 宠物：底部居中
        pet_x = (self.width() - pw) // 2
        pet_y = self.BUBBLE_HEIGHT
        self.pet.move(pet_x, pet_y)

        # 气泡：宠物上方居中（初始隐藏）
        bx = (self.width() - self.bubble.width()) // 2
        self.bubble.move(bx, 0)

    def apply_scale(self):
        """根据 scale_factor 缩放宠物图片并调整窗口大小"""
        if self.base_pixmap is None:
            return
        base_w = self.base_pixmap.width()
        base_h = self.base_pixmap.height()

        # 限制初始大小在合理范围
        if self.scale_factor == 1.0:
            target_h = min(base_h, 300)
            self.scale_factor = target_h / base_h

        new_w = int(base_w * self.scale_factor)
        new_h = int(base_h * self.scale_factor)

        scaled = self.base_pixmap.scaled(
            new_w, new_h,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.scaled_pixmap = scaled
        self.setFixedSize(
            max(new_w, self.bubble.width()),
            new_h + self.BUBBLE_HEIGHT,
        )
        if hasattr(self, 'pet'):
            self.pet.setPixmap(scaled)
            self.layout_children()

    # ========================================================
    # 鼠标事件
    # ========================================================
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 检查是否点击在宠物区域
            if self.is_on_pet(event.pos()):
                self.dragging = True
                self.drag_start = event.globalPos()
                self.window_drag_start = self.pos()
                self.setCursor(Qt.ClosedHandCursor)
            else:
                # 点击空白区域也可以拖动
                self.dragging = True
                self.drag_start = event.globalPos()
                self.window_drag_start = self.pos()

    def mouseMoveEvent(self, event):
        if self.dragging:
            delta = event.globalPos() - self.drag_start
            self.move(self.window_drag_start + delta)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            click_pos = self.mapToGlobal(event.pos())
            drag_pos = self.drag_start
            dist = (click_pos - drag_pos).manhattanLength()

            if self.dragging and dist < 5:
                # 这是点击，不是拖拽
                self.on_click()
            self.dragging = False
            self.setCursor(Qt.ArrowCursor)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_click()

    def wheelEvent(self, event):
        """滚轮调整大小"""
        delta = event.angleDelta().y()
        step = 0.05
        new_scale = self.scale_factor + (step if delta > 0 else -step)
        new_scale = max(self.SCALE_MIN, min(self.SCALE_MAX, new_scale))
        if abs(new_scale - self.scale_factor) > 0.001:
            self.scale_factor = new_scale
            self.apply_scale()
            self.save_settings()

    def contextMenuEvent(self, event):
        """右键菜单"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background: #ffffff;
                border: 1px solid #d0d0d0;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 24px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background: #e8f0fe;
            }
        """)

        # 调整大小
        size_menu = QMenu("调整大小", menu)
        for pct, label in [(0.5, "50%"), (0.75, "75%"), (1.0, "100%"),
                           (1.5, "150%"), (2.0, "200%")]:
            act = QAction(label, size_menu)
            act.triggered.connect(lambda checked, s=pct: self.set_scale(s))
            size_menu.addAction(act)

        custom_act = QAction("自定义...", size_menu)
        custom_act.triggered.connect(self.custom_scale)
        size_menu.addAction(custom_act)
        menu.addMenu(size_menu)

        # 置顶开关
        top_text = "✓ 取消置顶" if self.always_on_top else "  置顶"
        top_act = QAction(top_text, menu)
        top_act.triggered.connect(self.toggle_always_on_top)
        menu.addAction(top_act)

        menu.addSeparator()

        # 退出
        exit_act = QAction("退出程序", menu)
        exit_act.triggered.connect(self.quit_app)
        menu.addAction(exit_act)

        menu.exec_(event.globalPos())

    def is_on_pet(self, pos: QPoint) -> bool:
        """判断坐标是否在宠物图像上（而非透明区域）"""
        local = self.pet.mapFromParent(pos)
        return self.pet.rect().contains(local)

    # ========================================================
    # 行为
    # ========================================================
    def on_click(self):
        """点击宠物：随机触发互动 + 对话气泡"""
        if self.is_animating:
            return
        # 随机选择动画
        anim_type = random.choice(["jump", "squash", "shake", "double_jump"])
        self.play_animation(anim_type)
        self.show_bubble(random.choice(DIALOGUES))

    def play_animation(self, anim_type: str):
        """播放指定类型的动画"""
        if self.is_animating:
            return
        self.is_animating = True

        if anim_type == "jump":
            self._anim_jump()
        elif anim_type == "double_jump":
            self._anim_double_jump()
        elif anim_type == "squash":
            self._anim_squash()
        elif anim_type == "shake":
            self._anim_shake()

        # 动画结束回调
        if self.anim_group:
            self.anim_group.finished.connect(self._on_anim_finished)
            self.anim_group.finished.connect(
                lambda: setattr(self, 'is_animating', False)
            )

    def _anim_jump(self):
        """跳跃动画"""
        group = QSequentialAnimationGroup()
        # 上升
        up = QPropertyAnimation(self.pet, b"offset_y")
        up.setDuration(180)
        up.setStartValue(0.0)
        up.setEndValue(-40.0)
        up.setEasingCurve(QEasingCurve.OutQuad)
        group.addAnimation(up)
        # 下落
        down = QPropertyAnimation(self.pet, b"offset_y")
        down.setDuration(220)
        down.setStartValue(-40.0)
        down.setEndValue(0.0)
        down.setEasingCurve(QEasingCurve.OutBounce)
        group.addAnimation(down)

        self.anim_group = group
        group.start()

    def _anim_double_jump(self):
        """双连跳"""
        group = QSequentialAnimationGroup()
        for i in range(2):
            h = 30 if i == 0 else 20
            up = QPropertyAnimation(self.pet, b"offset_y")
            up.setDuration(140)
            up.setStartValue(0.0)
            up.setEndValue(-h)
            up.setEasingCurve(QEasingCurve.OutQuad)
            group.addAnimation(up)
            down = QPropertyAnimation(self.pet, b"offset_y")
            down.setDuration(160)
            down.setStartValue(-h)
            down.setEndValue(0.0)
            down.setEasingCurve(QEasingCurve.OutBounce)
            group.addAnimation(down)

        self.anim_group = group
        group.start()

    def _anim_squash(self):
        """压扁回弹动画"""
        group = QSequentialAnimationGroup()

        # 压扁
        sx_down = QPropertyAnimation(self.pet, b"scale_x")
        sx_down.setDuration(100)
        sx_down.setStartValue(1.0)
        sx_down.setEndValue(1.25)
        sx_down.setEasingCurve(QEasingCurve.OutQuad)

        sy_down = QPropertyAnimation(self.pet, b"scale_y")
        sy_down.setDuration(100)
        sy_down.setStartValue(1.0)
        sy_down.setEndValue(0.7)
        sy_down.setEasingCurve(QEasingCurve.OutQuad)

        down = QParallelAnimationGroup()
        down.addAnimation(sx_down)
        down.addAnimation(sy_down)
        group.addAnimation(down)

        # 回弹
        sx_up = QPropertyAnimation(self.pet, b"scale_x")
        sx_up.setDuration(250)
        sx_up.setStartValue(1.25)
        sx_up.setEndValue(1.0)
        sx_up.setEasingCurve(QEasingCurve.OutElastic)

        sy_up = QPropertyAnimation(self.pet, b"scale_y")
        sy_up.setDuration(250)
        sy_up.setStartValue(0.7)
        sy_up.setEndValue(1.0)
        sy_up.setEasingCurve(QEasingCurve.OutElastic)

        up = QParallelAnimationGroup()
        up.addAnimation(sx_up)
        up.addAnimation(sy_up)
        group.addAnimation(up)

        self.anim_group = group
        group.start()

    def _anim_shake(self):
        """左右抖动"""
        group = QSequentialAnimationGroup()
        amplitude = 12
        durations = [70, 70, 70, 70, 90, 110]
        offsets = [-amplitude, amplitude, -amplitude, amplitude, -amplitude//2, 0]

        for dur, off in zip(durations, offsets):
            anim = QPropertyAnimation(self.pet, b"offset_x")
            anim.setDuration(dur)
            anim.setEndValue(off)
            anim.setEasingCurve(QEasingCurve.OutQuad)
            group.addAnimation(anim)

        self.anim_group = group
        group.start()

    def _on_anim_finished(self):
        self.anim_group = None

    # ========================================================
    # 对话气泡
    # ========================================================
    def show_bubble(self, text: str):
        """显示对话气泡并自动隐藏"""
        # 停止之前的淡出动画和定时器
        self.bubble_timer.stop()
        self.bubble.setText(text)
        # 重新布局
        self.setFixedWidth(max(self.pet.width(), self.bubble.width()))
        self.layout_children()
        # 淡入
        self.bubble.show()
        self.bubble.set_opacity(0.0)
        fade_in = QPropertyAnimation(self.bubble, b"opacity")
        fade_in.setDuration(150)
        fade_in.setStartValue(0.0)
        fade_in.setEndValue(1.0)
        fade_in.setEasingCurve(QEasingCurve.OutQuad)
        fade_in.start()
        self._fade_anim = fade_in
        # 2~3 秒后自动隐藏
        delay = random.randint(2000, 3500)
        self.bubble_timer.start(delay)

    def hide_bubble(self):
        """淡出隐藏气泡"""
        fade_out = QPropertyAnimation(self.bubble, b"opacity")
        fade_out.setDuration(200)
        fade_out.setStartValue(self.bubble._opacity)
        fade_out.setEndValue(0.0)

        def on_finished():
            self.bubble.hide()
            # 恢复窗口宽度为宠物宽度
            self.setFixedWidth(self.pet.width())
            self.layout_children()

        fade_out.finished.connect(on_finished)
        fade_out.start()
        self._fade_anim = fade_out

    # ========================================================
    # 设置
    # ========================================================
    def set_scale(self, factor: float):
        self.scale_factor = factor
        self.apply_scale()
        self.save_settings()

    def custom_scale(self):
        val, ok = QInputDialog.getDouble(
            self, "自定义大小",
            f"请输入比例 ({self.SCALE_MIN:.0%} ~ {self.SCALE_MAX:.0%}):",
            self.scale_factor, self.SCALE_MIN, self.SCALE_MAX, 2,
        )
        if ok:
            self.set_scale(val)

    def toggle_always_on_top(self):
        self.always_on_top = not self.always_on_top
        flags = self.windowFlags()
        if self.always_on_top:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        # 重新显示以应用标志变更
        self.hide()
        self.show()
        self.apply_scale()
        self.save_settings()

    def quit_app(self):
        self.save_settings()
        QApplication.quit()

    def _settings_dir(self) -> Path:
        """获取可写目录（保存设置）：EXE 所在目录或脚本目录"""
        if getattr(sys, 'frozen', False):
            return Path(sys.executable).parent
        return Path(__file__).resolve().parent

    def load_settings(self):
        path = self._settings_dir() / self.SETTINGS_FILE
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    s = json.load(f)
                self.scale_factor = s.get("scale", self.scale_factor)
                x, y = s.get("pos", (None, None))
                if x is not None and y is not None:
                    self.move(x, y)
                self.always_on_top = s.get("ontop", True)
                if not self.always_on_top:
                    flags = self.windowFlags()
                    flags &= ~Qt.WindowStaysOnTopHint
                    self.setWindowFlags(flags)
                self.apply_scale()
            except Exception:
                pass

    def save_settings(self):
        try:
            path = self._settings_dir() / self.SETTINGS_FILE
            with open(path, "w", encoding="utf-8") as f:
                json.dump({
                    "scale": self.scale_factor,
                    "pos": (self.x(), self.y()),
                    "ontop": self.always_on_top,
                }, f, ensure_ascii=False)
        except Exception:
            pass

    # ========================================================
    # 析构
    # ========================================================
    def closeEvent(self, event):
        self.save_settings()
        super().closeEvent(event)


# ============================================================
# 入口
# ============================================================
def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    # 确定搜索目录（EXE 目录 或 脚本目录）
    if getattr(sys, 'frozen', False):
        search_dir = Path(sys.executable).parent
    else:
        search_dir = Path(__file__).resolve().parent

    # 查找图片（排除透明缓存）
    candidates = list(search_dir.glob("*.jpg"))
    for p in search_dir.glob("*.png"):
        if p.name != "pet_transparent.png":
            candidates.append(p)

    # 也检查 _MEIPASS 中是否有绑定的图片
    try:
        meipass = Path(sys._MEIPASS)
        candidates += list(meipass.glob("*.jpg"))
        for p in meipass.glob("*.png"):
            if p.name != "pet_transparent.png":
                candidates.append(p)
    except Exception:
        pass

    if not candidates:
        QMessageBox.critical(None, "错误",
            "未找到图片文件！\n\n"
            "请将角色图片（.jpg 或 .png）\n"
            "放在与本程序相同的目录中。")
        return 1

    # 优先使用第一个找到的图片
    image_path = str(candidates[0])
    print(f"使用图片: {image_path}")

    pet = DesktopPet(image_path)
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
