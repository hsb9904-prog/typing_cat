from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QPixmap, QIcon
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QStyle
from pynput import keyboard, mouse
import sys
import time
import math
import os


def resource_path(filename):
    """Resolve assets both from source and from a PyInstaller one-file build."""
    bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(bundle_dir, filename)

class TypingCat(QWidget):
    key_pressed = Signal(str)
    mouse_moved = Signal(int, int)
    mouse_clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Typing Cat - Stage 1")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(390, 310)
        self.move(QApplication.primaryScreen().availableGeometry().width() - 410,
                  QApplication.primaryScreen().availableGeometry().height() - 340)
        self.actions = {"left": 0.0, "right": 0.0}
        self.action_until = {"left": 0.0, "right": 0.0}
        self.active_keys = set()
        self.head_image = QPixmap(resource_path("head.png"))
        self.eyes_image = QPixmap(resource_path("eyes.png"))
        self.keyboard_hand_image = QPixmap(resource_path("keyboard_hand.png"))
        self.mouse_hand_image = QPixmap(resource_path("mouse_hand.png"))
        self.table_image = QPixmap(resource_path("table.png"))
        self.keyboard_image = QPixmap(resource_path("keyboard.png"))
        self.mouse_image = QPixmap(resource_path("mouse.png"))
        self.target_gaze = QPointF(0, 0)
        self.gaze = QPointF(0, 0)
        self.mouse_moved.connect(self.update_gaze)
        self.mouse_clicked.connect(self.register_click)
        self.key_pressed.connect(self.register_key)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)
        self.keyboard_listener = keyboard.Listener(on_press=self.on_key)
        self.mouse_listener = mouse.Listener(on_move=self.on_move, on_click=self.on_click)
        self.keyboard_listener.start()
        self.mouse_listener.start()

        self.tray = QSystemTrayIcon(self)
        tray_icon = QIcon(resource_path("tray_icon.png"))
        if tray_icon.isNull():
            tray_icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray.setIcon(tray_icon)
        self.tray.setToolTip("Typing Cat")
        self.tray_menu = QMenu()
        self.quit_action = self.tray_menu.addAction("종료")
        self.quit_action.triggered.connect(self.shutdown)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()

    def on_key(self, key):
        label = key.char.upper() if isinstance(key, keyboard.KeyCode) and key.char else getattr(key, "name", "").upper()
        self.key_pressed.emit(label)

    def register_key(self, label):
        if label == "__QUIT__":
            self.shutdown()
            return
        self.active_keys.add(label)
        now = time.monotonic()
        if now >= self.action_until["right"]:
            self.actions["right"] = now
        self.action_until["right"] = max(self.action_until["right"], now + 0.10)
        QTimer.singleShot(180, lambda key=label: self.active_keys.discard(key))

    def on_click(self, x, y, button, pressed):
        if pressed:
            self.mouse_clicked.emit()

    def on_move(self, x, y):
        self.mouse_moved.emit(x, y)

    @Slot(int, int)
    def update_gaze(self, x, y):
        center = self.mapToGlobal(QPointF(self.width() / 2, 90).toPoint())
        dx = max(-1.0, min(1.0, (x - center.x()) / 500))
        dy = max(-1.0, min(1.0, (y - center.y()) / 500))
        self.target_gaze = QPointF(dx, dy)

    @Slot()
    def register_click(self):
        now = time.monotonic()
        self.actions["left"] = now
        self.action_until["left"] = now + 0.18

    def shutdown(self):
        self.timer.stop()
        self.keyboard_listener.stop()
        self.mouse_listener.stop()
        self.tray.hide()
        self.close()
        QApplication.instance().quit()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            # Widen the drawable area to the left while preserving every layer's
            # existing screen position.
            p.translate(120, 0)
            self.gaze = QPointF(self.gaze.x()*.72+self.target_gaze.x()*.28, self.gaze.y()*.72+self.target_gaze.y()*.28)
            outline = QPen(QColor("#3b2b24"), 3)
            # Both source PNGs share a 512x512 canvas; keeping the same target
            # rectangle preserves their alignment and transparent edges.
            image_rect = QRectF(20, 0, 230, 230)
            if not self.head_image.isNull():
                p.drawPixmap(image_rect, self.head_image, QRectF(self.head_image.rect()))
            if not self.eyes_image.isNull():
                eye_rect = QRectF(image_rect.x() + self.gaze.x() * 3,
                                  image_rect.y() + self.gaze.y() * 2,
                                  image_rect.width(), image_rect.height())
                p.drawPixmap(eye_rect, self.eyes_image, QRectF(self.eyes_image.rect()))
            # Layer order: head, eyes, table, mouse prop, then hands.
            table_rect = QRectF(-73, -65, 386, 386)
            if not self.table_image.isNull():
                p.drawPixmap(table_rect, self.table_image, QRectF(self.table_image.rect()))
            now = time.monotonic()
            click_elapsed = now - self.actions["left"]
            click_progress = max(0.0, min(1.0, click_elapsed / 0.18))
            click_press = math.sin(math.pi * click_progress) if now < self.action_until["left"] else 0.0
            device_rect = QRectF(20, 35, 235, 235)
            if not self.keyboard_image.isNull():
                keyboard_rect = QRectF(device_rect.x() + 18, device_rect.y(),
                                      device_rect.width(), device_rect.height())
                p.drawPixmap(keyboard_rect, self.keyboard_image, QRectF(self.keyboard_image.rect()))
            if not self.mouse_image.isNull():
                mouse_asset_rect = QRectF(device_rect.x() - 120 + self.gaze.x() * 5,
                                          device_rect.y() - 20 + self.gaze.y() * 4 + click_press * 1,
                                          device_rect.width(), device_rect.height())
                p.save()
                p.translate(183, 185)
                p.rotate(-1 * click_press)
                p.drawPixmap(QRectF(mouse_asset_rect.x() - 183,
                                    mouse_asset_rect.y() - 185,
                                    mouse_asset_rect.width(), mouse_asset_rect.height()),
                             self.mouse_image, QRectF(self.mouse_image.rect()))
                p.restore()
            arm_rect = QRectF(2, 0, 266, 230)
            key_elapsed = now - self.actions["right"]
            if not self.keyboard_hand_image.isNull():
                # Lower the resting keyboard paw and rotate around its wrist on key presses.
                remaining = self.action_until["right"] - now
                return_blend = max(0.0, min(1.0, remaining / 0.05))
                angle = 18 * math.sin(key_elapsed * 25) * return_blend if remaining > 0 else 0
                pivot_x, pivot_y = 211, 169
                p.save()
                p.translate(pivot_x, pivot_y)
                p.rotate(angle)
                key_rect = QRectF(arm_rect.x() + 7 - pivot_x,
                                  arm_rect.y() + 20 - pivot_y,
                                  arm_rect.width(), arm_rect.height())
                p.drawPixmap(key_rect, self.keyboard_hand_image, QRectF(self.keyboard_hand_image.rect()))
                p.restore()
            mouse_rect = QRectF(arm_rect.x() + self.gaze.x() * 10,
                                arm_rect.y() + self.gaze.y() * 8 + click_press * 1,
                                arm_rect.width(), arm_rect.height())
            if not self.mouse_hand_image.isNull():
                p.save()
                p.translate(181, 174)
                # The hand artwork sits left of this pivot, so a negative
                # rotation makes the hand dip down instead of lifting up.
                p.rotate(-1 * click_press)
                p.drawPixmap(QRectF(mouse_rect.x() - 181,
                                    mouse_rect.y() - 174,
                                    mouse_rect.width(), mouse_rect.height()),
                             self.mouse_hand_image, QRectF(self.mouse_hand_image.rect()))
                p.restore()
        finally:
            p.end()
    def draw_keyboard(self, p):
        p.save()
        p.translate(286, 422)
        p.rotate(180)
        rows = [
            [("ESC",1), ("1",1), ("2",1), ("3",1), ("4",1), ("5",1), ("6",1), ("7",1), ("8",1), ("9",1), ("0",1), ("-",1), ("=",1), ("BACK",1.7)],
            [("TAB",1.4), ("Q",1), ("W",1), ("E",1), ("R",1), ("T",1), ("Y",1), ("U",1), ("I",1), ("O",1), ("P",1), ("[",1), ("ENTER",1.7)],
            [("CAPS",1.7), ("A",1), ("S",1), ("D",1), ("F",1), ("G",1), ("H",1), ("J",1), ("K",1), ("L",1), (";",1), ("'",1)],
            [("SHIFT",2), ("Z",1), ("X",1), ("C",1), ("V",1), ("B",1), ("N",1), ("M",1), (",",1), (".",1), ("/",1), ("SHIFT",2)],
            [("CTRL",1.5), ("WIN",1.2), ("ALT",1.2), ("SPACE",6), ("ALT",1.2), ("CTRL",1.5)],
        ]
        key_w, key_h, gap, y = 11, 11, 2, 180
        for row in rows:
            x = 22
            for label, units in row:
                width = key_w * units + gap * (units - 1)
                pressed = label in self.active_keys
                p.setPen(QPen(QColor("#d5b59a"), 1))
                p.setBrush(QColor("#ffbd69") if pressed else QColor(48, 39, 36, 225))
                p.drawRoundedRect(int(x), y, int(width), key_h, 4, 4)
                p.setPen(QColor("#302622" if pressed else "#fff4e8"))
                p.drawText(int(x), y, int(width), key_h, Qt.AlignmentFlag.AlignCenter, label)
                x += width + gap
            y += key_h + gap
        p.restore()

    def closeEvent(self, event):
        self.timer.stop()
        self.keyboard_listener.stop()
        self.mouse_listener.stop()
        super().closeEvent(event)

app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(True)
cat = TypingCat()
cat.show()
try:
    # Periodically return control to Python so Ctrl+C is handled during Qt's event loop.
    interrupt_timer = QTimer()
    interrupt_timer.timeout.connect(lambda: None)
    interrupt_timer.start(100)
    sys.exit(app.exec())
except KeyboardInterrupt:
    cat.shutdown()









