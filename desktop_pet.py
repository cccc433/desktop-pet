#!/usr/bin/env python3
"""
桌面宠物 - Windows Desktop Pet
透明窗口、鼠标交互、动画、对话气泡。
"""

import sys
import os
import random
import json
import traceback
import multiprocessing
from datetime import datetime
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
    QFontMetrics, QPen, QBrush, QPainterPath,
)

# --- 错误日志 ---
def log_error(msg: str):
    try:
        log_path = Path(sys.executable).parent / "pet_error.log" if getattr(sys, 'frozen', False) else Path.cwd() / "pet_error.log"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now()}] {msg}\n")
    except Exception:
        pass

# ============================================================
# 对话气泡语料库
# ============================================================
DIALOGUES = [
    "别点我啦~", "嘻嘻，好痒！", "哎呀！", "今天天气真好~",
    "你干嘛呀？", "呜呜，好痛！", "哈哈哈！", "哼！不理你了",
    "快来陪我玩~", "咕噜咕噜...", "什么？！", "主人最好啦~",
    "哇塞！", "好困呀...", "吃饭了吗？", "不要再戳了！",
    "略略略~", "耶！✌️", "有被冒犯到！", "我跳！",
    "蹦跶蹦跶~", "啊咧？", "在呢在呢~", "摸鱼中...",
    "今天也要开心哦~", "呼噜呼噜~", "诶嘿~", "呜哇！",
    "别别别...", "我错了！", "嘿嘿嘿~", "你真好~",
    "晚安...Zzz", "早上好！", "下午茶时间~", "加油！",
    "你是最棒的！", "❤️",
]

# ============================================================
# 气泡控件
# ============================================================
class BubbleWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._text = ""
        self.bubble_color = QColor(255, 255, 255, 230)
        self.border_color = QColor(180, 180, 180)
        self.text_color = QColor(50, 50, 50)
        self.font = QFont("Microsoft YaHei", 11)
        self._opacity = 1.0
        self.setFixedHeight(48)
        self.hide()

    def setText(self, text: str):
        self._text = text
        fm = QFontMetrics(self.font)
        w = fm.horizontalAdvance(text) + 28
        self.setFixedWidth(max(w, 80))
        self.update()

    def paintEvent(self, event):
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._opacity)

        r = self.rect().adjusted(4, 4, -4, -4)
        path = QPainterPath()
        path.addRoundedRect(QRect(4, 4, r.width(), r.height()), 10, 10)
        p.setBrush(QBrush(self.bubble_color))
        p.setPen(QPen(self.border_color, 1.5))
        p.drawPath(path)

        # 尾巴
        cx = self.width() // 2
        by = r.bottom() + 1
        tp = QPainterPath()
        tp.moveTo(cx - 7, by)
        tp.lineTo(cx, by + 6)
        tp.lineTo(cx + 7, by)
        tp.closeSubpath()
        p.setPen(Qt.NoPen)
        p.drawPath(tp)

        p.setPen(self.text_color)
        p.setFont(self.font)
        p.drawText(self.rect().adjusted(8, 6, -8, -14), Qt.AlignCenter, self._text)

    def _get_opacity(self):
        return self._opacity
    def _set_opacity(self, v):
        self._opacity = v
        self.update()
    opacity = pyqtProperty(float, _get_opacity, _set_opacity)


# ============================================================
# 宠物控件
# ============================================================
class PetWidget(QWidget):
    def __init__(self, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self._pm = pixmap
        self._sx = 1.0
        self._sy = 1.0
        self._ox = 0.0
        self._oy = 0.0
        self.resize(pixmap.size())

    def setPixmap(self, pm: QPixmap):
        self._pm = pm
        self.resize(pm.size())
        self.update()

    def paintEvent(self, event):
        if self._pm.isNull():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        t = QTransform()
        t.translate(w / 2, h)
        t.scale(self._sx, self._sy)
        t.translate(-w / 2, -h)
        p.setTransform(t)
        p.drawPixmap(int(self._ox), int(self._oy), self._pm)

    # 可动画属性
    def _gsx(self): return self._sx
    def _ssx(self, v): self._sx = v; self.update()
    def _gsy(self): return self._sy
    def _ssy(self, v): self._sy = v; self.update()
    def _gox(self): return self._ox
    def _sox(self, v): self._ox = v; self.update()
    def _goy(self): return self._oy
    def _soy(self, v): self._oy = v; self.update()

    scale_x = pyqtProperty(float, _gsx, _ssx)
    scale_y = pyqtProperty(float, _gsy, _ssy)
    offset_x = pyqtProperty(float, _gox, _sox)
    offset_y = pyqtProperty(float, _goy, _soy)


# ============================================================
# 主窗口
# ============================================================
class DesktopPet(QWidget):
    SETTINGS_FILE = "pet_settings.json"
    CACHE_IMG = "pet_transparent.png"
    SCALE_MIN = 0.3
    SCALE_MAX = 2.5
    BUBBLE_H = 54

    def __init__(self, image_path: str):
        super().__init__()
        self.image_path = image_path
        self.scale_factor = 1.0
        self.dragging = False
        self.drag_start = QPoint()
        self.win_start = QPoint()
        self.is_animating = False
        self.always_on_top = True
        self.base_pixmap = None
        self.anim_group = None
        self.bubble_timer = None
        self._fade_anim = None

        self.load_image()
        if self.base_pixmap is None or self.base_pixmap.isNull():
            raise RuntimeError("无法加载图片")

        self.init_window()
        self.load_settings()
        self.show()

    # ---- 图片加载 ----
    def load_image(self):
        cache = self._find_cache()
        if cache and cache.exists():
            pm = QPixmap(str(cache))
            if not pm.isNull():
                self.base_pixmap = pm
                log_error(f"从缓存加载: {cache}")
                return

        # 尝试 rembg
        cache = self._writable_cache_path()
        if cache:
            if not self._try_rembg(cache):
                if not self._try_pil_floodfill(cache):
                    pm = QPixmap(self.image_path)
                    if not pm.isNull():
                        self.base_pixmap = pm
                        log_error("使用原图")
        if self.base_pixmap is None:
            pm = QPixmap(self.image_path)
            if not pm.isNull():
                self.base_pixmap = pm
                log_error("回退使用原图")

    def _app_dir(self):
        if getattr(sys, 'frozen', False):
            return Path(sys.executable).parent
        return Path(__file__).resolve().parent

    def _find_cache(self):
        # 1) EXE/脚本同目录
        p = self._app_dir() / self.CACHE_IMG
        if p.exists():
            return p
        # 2) PyInstaller _MEIPASS
        try:
            p = Path(sys._MEIPASS) / self.CACHE_IMG
            if p.exists():
                return p
        except Exception:
            pass
        # 3) 图片同目录
        p = Path(self.image_path).parent / self.CACHE_IMG
        if p.exists():
            return p
        return None

    def _writable_cache_path(self):
        p = self._app_dir() / self.CACHE_IMG
        try:
            p.touch()
            return p
        except Exception:
            import tempfile
            return Path(tempfile.gettempdir()) / self.CACHE_IMG

    def _try_rembg(self, cache):
        try:
            import ssl
            ssl._create_default_https_context = ssl._create_unverified_context
            from rembg import remove
            with open(self.image_path, "rb") as f:
                data = f.read()
            out = remove(data)
            with open(cache, "wb") as f:
                f.write(out)
            self.base_pixmap = QPixmap(str(cache))
            log_error("rembg 成功")
            return True
        except Exception as e:
            log_error(f"rembg 失败: {e}")
            return False

    def _try_pil_floodfill(self, cache):
        try:
            from PIL import Image
            from collections import deque

            img = Image.open(self.image_path).convert("RGBA")
            w, h = img.size
            px = img.load()

            # 采样边缘背景色
            pts = [(0,0),(w-1,0),(0,h-1),(w-1,h-1),
                   (w//2,0),(w//2,h-1),(0,h//2),(w-1,h//2)]
            samples = [px[x,y][:3] for x,y in pts]
            avg = tuple(sum(c[i] for c in samples)//len(samples) for i in range(3))

            visited = set()
            q = deque()
            for x in range(w):
                q.append((x, 0)); q.append((x, h-1))
            for y in range(1, h-1):
                q.append((0, y)); q.append((w-1, y))

            th = 50
            while q:
                x, y = q.popleft()
                if (x,y) in visited or not (0<=x<w and 0<=y<h):
                    continue
                r,g,b,a = px[x,y]
                d = ((r-avg[0])**2+(g-avg[1])**2+(b-avg[2])**2)**0.5
                if d < th:
                    visited.add((x,y))
                    px[x,y] = (r,g,b,0)
                    for nx,ny in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
                        if (nx,ny) not in visited:
                            q.append((nx,ny))

            img.save(cache)
            self.base_pixmap = QPixmap(str(cache))
            log_error("PIL 泛洪成功")
            return True
        except Exception as e:
            log_error(f"PIL 泛洪失败: {e}")
            return False

    # ---- 窗口初始化 ----
    def init_window(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        # 创建子控件
        self.bubble = BubbleWidget(self)
        self.bubble.setText(" ")  # 占位
        self.pet = PetWidget(self.base_pixmap, self)
        self.apply_scale()
        # 居中
        screen = QApplication.primaryScreen().availableGeometry()
        self.move((screen.width()-self.width())//2, (screen.height()-self.height())//2)
        self.layout_children()
        self.bubble.hide()
        # 定时器
        self.bubble_timer = QTimer(self)
        self.bubble_timer.setSingleShot(True)
        self.bubble_timer.timeout.connect(self.hide_bubble)

    def layout_children(self):
        pw = self.pet.width()
        self.pet.move((self.width()-pw)//2, self.BUBBLE_H)
        self.bubble.move((self.width()-self.bubble.width())//2, 0)

    def apply_scale(self):
        if self.base_pixmap is None:
            return
        bw, bh = self.base_pixmap.width(), self.base_pixmap.height()
        if self.scale_factor == 1.0:
            target_h = min(bh, 320)
            self.scale_factor = target_h / bh
        nw = int(bw * self.scale_factor)
        nh = int(bh * self.scale_factor)
        scaled = self.base_pixmap.scaled(nw, nh, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.scaled_pixmap = scaled
        bwid = self.bubble.width() if hasattr(self, 'bubble') else 80
        self.setFixedSize(max(nw, bwid), nh + self.BUBBLE_H)
        if hasattr(self, 'pet'):
            self.pet.setPixmap(scaled)
            self.layout_children()

    # ---- 鼠标事件 ----
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_start = event.globalPos()
            self.win_start = self.pos()

    def mouseMoveEvent(self, event):
        if self.dragging:
            delta = event.globalPos() - self.drag_start
            self.move(self.win_start + delta)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            dist = (event.globalPos() - self.drag_start).manhattanLength()
            if dist < 5:
                self.on_click()
            self.dragging = False

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_click()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        step = 0.05
        ns = self.scale_factor + (step if delta > 0 else -step)
        ns = max(self.SCALE_MIN, min(self.SCALE_MAX, ns))
        if abs(ns - self.scale_factor) > 0.001:
            self.scale_factor = ns
            self.apply_scale()
            self.save_settings()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu{background:#fff;border:1px solid #d0d0d0;border-radius:6px;padding:4px}
            QMenu::item{padding:6px 24px;border-radius:4px}
            QMenu::item:selected{background:#e8f0fe}
        """)
        sm = QMenu("调整大小", menu)
        for s, label in [(0.5,"50%"),(0.75,"75%"),(1.0,"100%"),(1.5,"150%"),(2.0,"200%")]:
            a = QAction(label, sm)
            a.triggered.connect(lambda checked, v=s: self.set_scale(v))
            sm.addAction(a)
        ca = QAction("自定义...", sm)
        ca.triggered.connect(self.custom_scale)
        sm.addAction(ca)
        menu.addMenu(sm)

        tt = "✓ 取消置顶" if self.always_on_top else "  置顶"
        ta = QAction(tt, menu)
        ta.triggered.connect(self.toggle_on_top)
        menu.addAction(ta)

        menu.addSeparator()
        ea = QAction("退出程序", menu)
        ea.triggered.connect(self.quit_app)
        menu.addAction(ea)

        menu.exec_(event.globalPos())

    # ---- 动画 ----
    def on_click(self):
        if self.is_animating:
            return
        t = random.choice(["jump", "squash", "shake", "double_jump"])
        self._play_anim(t)
        self.show_bubble(random.choice(DIALOGUES))

    def _play_anim(self, t):
        if self.is_animating:
            return
        self.is_animating = True
        if t == "jump":
            self._anim_jump()
        elif t == "double_jump":
            self._anim_double_jump()
        elif t == "squash":
            self._anim_squash()
        elif t == "shake":
            self._anim_shake()
        if self.anim_group:
            self.anim_group.finished.connect(self._finish_anim)

    def _finish_anim(self):
        self.is_animating = False
        self.anim_group = None

    def _anim_jump(self):
        g = QSequentialAnimationGroup()
        u = QPropertyAnimation(self.pet, b"offset_y")
        u.setDuration(180); u.setStartValue(0); u.setEndValue(-40)
        u.setEasingCurve(QEasingCurve.OutQuad)
        g.addAnimation(u)
        d = QPropertyAnimation(self.pet, b"offset_y")
        d.setDuration(220); d.setStartValue(-40); d.setEndValue(0)
        d.setEasingCurve(QEasingCurve.OutBounce)
        g.addAnimation(d)
        self.anim_group = g
        g.start()

    def _anim_double_jump(self):
        g = QSequentialAnimationGroup()
        for i, h in enumerate([30, 20]):
            u = QPropertyAnimation(self.pet, b"offset_y")
            u.setDuration(140); u.setStartValue(0); u.setEndValue(-h)
            u.setEasingCurve(QEasingCurve.OutQuad)
            g.addAnimation(u)
            d = QPropertyAnimation(self.pet, b"offset_y")
            d.setDuration(160); d.setStartValue(-h); d.setEndValue(0)
            d.setEasingCurve(QEasingCurve.OutBounce)
            g.addAnimation(d)
        self.anim_group = g
        g.start()

    def _anim_squash(self):
        g = QSequentialAnimationGroup()
        sx = QPropertyAnimation(self.pet, b"scale_x")
        sx.setDuration(100); sx.setStartValue(1.0); sx.setEndValue(1.25)
        sx.setEasingCurve(QEasingCurve.OutQuad)
        sy = QPropertyAnimation(self.pet, b"scale_y")
        sy.setDuration(100); sy.setStartValue(1.0); sy.setEndValue(0.7)
        sy.setEasingCurve(QEasingCurve.OutQuad)
        d = QParallelAnimationGroup(); d.addAnimation(sx); d.addAnimation(sy)
        g.addAnimation(d)
        sx2 = QPropertyAnimation(self.pet, b"scale_x")
        sx2.setDuration(250); sx2.setStartValue(1.25); sx2.setEndValue(1.0)
        sx2.setEasingCurve(QEasingCurve.OutElastic)
        sy2 = QPropertyAnimation(self.pet, b"scale_y")
        sy2.setDuration(250); sy2.setStartValue(0.7); sy2.setEndValue(1.0)
        sy2.setEasingCurve(QEasingCurve.OutElastic)
        u = QParallelAnimationGroup(); u.addAnimation(sx2); u.addAnimation(sy2)
        g.addAnimation(u)
        self.anim_group = g
        g.start()

    def _anim_shake(self):
        g = QSequentialAnimationGroup()
        vals = [-12, 12, -12, 12, -6, 0]
        durs = [70, 70, 70, 70, 90, 110]
        for dur, off in zip(durs, vals):
            a = QPropertyAnimation(self.pet, b"offset_x")
            a.setDuration(dur); a.setEndValue(off)
            a.setEasingCurve(QEasingCurve.OutQuad)
            g.addAnimation(a)
        self.anim_group = g
        g.start()

    # ---- 气泡 ----
    def show_bubble(self, text):
        self.bubble_timer.stop()
        self.bubble.setText(text)
        self.setFixedWidth(max(self.pet.width(), self.bubble.width()))
        self.layout_children()
        self.bubble.show()
        self.bubble.setProperty("opacity", 0.0)
        fi = QPropertyAnimation(self.bubble, b"opacity")
        fi.setDuration(150); fi.setStartValue(0.0); fi.setEndValue(1.0)
        fi.setEasingCurve(QEasingCurve.OutQuad)
        fi.start()
        self._fade_anim = fi
        self.bubble_timer.start(random.randint(2000, 3500))

    def hide_bubble(self):
        fo = QPropertyAnimation(self.bubble, b"opacity")
        fo.setDuration(200)
        fo.setStartValue(self.bubble._opacity)
        fo.setEndValue(0.0)
        def done():
            self.bubble.hide()
            self.setFixedWidth(self.pet.width())
            self.layout_children()
        fo.finished.connect(done)
        fo.start()
        self._fade_anim = fo

    # ---- 设置 ----
    def set_scale(self, v):
        self.scale_factor = v
        self.apply_scale()
        self.save_settings()

    def custom_scale(self):
        v, ok = QInputDialog.getDouble(
            self, "自定义大小",
            f"比例 ({self.SCALE_MIN:.0%}~{self.SCALE_MAX:.0%}):",
            self.scale_factor, self.SCALE_MIN, self.SCALE_MAX, 2)
        if ok:
            self.set_scale(v)

    def toggle_on_top(self):
        self.always_on_top = not self.always_on_top
        flags = self.windowFlags()
        if self.always_on_top:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.hide(); self.show()
        self.apply_scale()
        self.save_settings()

    def quit_app(self):
        self.save_settings()
        QApplication.quit()

    def load_settings(self):
        p = self._app_dir() / self.SETTINGS_FILE
        if p.exists():
            try:
                s = json.loads(p.read_text("utf-8"))
                self.scale_factor = s.get("scale", self.scale_factor)
                x, y = s.get("pos", (None, None))
                if x is not None and y is not None:
                    self.move(x, y)
                if not s.get("ontop", True):
                    self.always_on_top = False
                    flags = self.windowFlags() & ~Qt.WindowStaysOnTopHint
                    self.setWindowFlags(flags)
                self.apply_scale()
            except Exception:
                pass

    def save_settings(self):
        try:
            p = self._app_dir() / self.SETTINGS_FILE
            p.write_text(json.dumps({
                "scale": self.scale_factor,
                "pos": (self.x(), self.y()),
                "ontop": self.always_on_top,
            }, ensure_ascii=False), "utf-8")
        except Exception:
            pass

    def closeEvent(self, event):
        self.save_settings()
        super().closeEvent(event)


# ============================================================
# 入口
# ============================================================
def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    # 查找图片
    if getattr(sys, 'frozen', False):
        search_dir = Path(sys.executable).parent
    else:
        search_dir = Path(__file__).resolve().parent

    candidates = []
    for p in search_dir.glob("*.jpg"):
        candidates.append(p)
    for p in search_dir.glob("*.png"):
        if p.name != "pet_transparent.png":
            candidates.append(p)

    # 也搜 _MEIPASS
    try:
        mp = Path(sys._MEIPASS)
        for p in mp.glob("*.jpg"):
            candidates.append(p)
        for p in mp.glob("*.png"):
            if p.name != "pet_transparent.png":
                candidates.append(p)
    except Exception:
        pass

    if not candidates:
        QMessageBox.critical(None, "错误",
            "未找到图片文件！\n请将角色图片（.jpg/.png）放在程序同目录。")
        return 1

    image_path = str(candidates[0])
    log_error(f"使用图片: {image_path}")

    try:
        pet = DesktopPet(image_path)
        return app.exec_()
    except Exception as e:
        log_error(traceback.format_exc())
        QMessageBox.critical(None, "错误", f"程序启动失败:\n{e}")
        return 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
