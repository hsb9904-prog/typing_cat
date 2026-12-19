from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QPixmap, QIcon, QActionGroup
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QStyle
from pynput import keyboard, mouse
import sys
import time
import math
import os
import json


def assets_path(*parts):
    """Resolve assets both from source and from a PyInstaller one-file build."""
    bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(bundle_dir, "assets", *parts)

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
        self.models = self.find_models()
        self.current_model = "model_01" if "model_01" in self.models else self.models[0]
        self.load_model(self.current_model)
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
        tray_icon_path = assets_path("icons", "model_01_tray.png")
        tray_icon = QIcon(tray_icon_path)
        if tray_icon.isNull():
            tray_icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.tray.setIcon(tray_icon)
        self.tray.setToolTip("Typing Cat")
        self.tray_menu = QMenu()
        self.model_menu = self.tray_menu.addMenu("모델 선택")
        self.model_group = QActionGroup(self)
        self.model_group.setExclusive(True)
        for model_name in self.models:
            action = self.model_menu.addAction(model_name.replace("model_", "모델 "))
            action.setCheckable(True)
            action.setChecked(model_name == self.current_model)
            self.model_group.addAction(action)
            action.triggered.connect(lambda checked=False, name=model_name: self.set_model(name))
        self.tray_menu.addSeparator()
        self.reload_action = self.tray_menu.addAction("새로고침")
        self.reload_action.triggered.connect(self.reload_model)
        self.quit_action = self.tray_menu.addAction("종료")
        self.quit_action.triggered.connect(self.shutdown)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()

    def find_models(self):
        models_dir = assets_path()
        if not os.path.isdir(models_dir):
            return ["model_01"]
        return sorted(
            name for name in os.listdir(models_dir)
            if name.startswith("model_")
            and os.path.isdir(os.path.join(models_dir, name))
            and os.path.isfile(os.path.join(models_dir, name, "head.png"))
        ) or ["model_01"]

    def load_model(self, model_name):
        def image(name):
            return QPixmap(assets_path(model_name, name))
        layout_path = assets_path(model_name, "layout.json")
        with open(layout_path, "r", encoding="utf-8-sig") as layout_file:
            self.layout = json.load(layout_file)
        self.head_image = image("head.png")
        self.eyes_image = image("eyes.png")
        self.keyboard_hand_image = image("keyboard_hand.png")
        self.mouse_hand_image = image("mouse_hand.png")
        self.table_image = image("table.png")
        self.keyboard_image = image("keyboard.png")
        self.mouse_image = image("mouse.png")

    def set_model(self, model_name):
        if model_name not in self.models or model_name == self.current_model:
            return
        self.current_model = model_name
        self.load_model(model_name)
        self.update()

    def reload_model(self):
        self.load_model(self.current_model)
        self.update()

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
            image_rect = QRectF(*self.layout["head"])
            if not self.head_image.isNull():
                p.drawPixmap(image_rect, self.head_image, QRectF(self.head_image.rect()))
            if not self.eyes_image.isNull():
                eye_base = self.layout["eyes"]
                eye_track = self.layout["eyes_tracking"]
                eye_rect = QRectF(eye_base[0] + self.gaze.x() * eye_track[0],
                                  eye_base[1] + self.gaze.y() * eye_track[1],
                                  eye_base[2], eye_base[3])
                p.drawPixmap(eye_rect, self.eyes_image, QRectF(self.eyes_image.rect()))
            # Layer order: head, eyes, table, mouse prop, then hands.
            table_rect = QRectF(*self.layout["table"])
            if not self.table_image.isNull():
                p.drawPixmap(table_rect, self.table_image, QRectF(self.table_image.rect()))
            now = time.monotonic()
            click_elapsed = now - self.actions["left"]
            click_progress = max(0.0, min(1.0, click_elapsed / 0.18))
            click_press = math.sin(math.pi * click_progress) if now < self.action_until["left"] else 0.0
            device_rect = QRectF(*self.layout["keyboard"])
            if not self.keyboard_image.isNull():
                keyboard_rect = QRectF(device_rect.x(), device_rect.y(), device_rect.width(), device_rect.height())
                p.drawPixmap(keyboard_rect, self.keyboard_image, QRectF(self.keyboard_image.rect()))
            if not self.mouse_image.isNull():
                mouse_config = self.layout["mouse"]
                mouse_base = mouse_config["rect"]
                mouse_tracking = mouse_config["tracking"]
                mouse_asset_rect = QRectF(mouse_base[0] + self.gaze.x() * mouse_tracking[0],
                                          mouse_base[1] + self.gaze.y() * mouse_tracking[1] + click_press * mouse_config["click_y"],
                                          mouse_base[2], mouse_base[3])
                p.save()
                mouse_pivot = mouse_config["pivot"]
                p.translate(mouse_pivot[0], mouse_pivot[1])
                p.rotate(mouse_config["click_angle"] * click_press)
                p.drawPixmap(QRectF(mouse_asset_rect.x() - mouse_pivot[0],
                                    mouse_asset_rect.y() - mouse_pivot[1],
                                    mouse_asset_rect.width(), mouse_asset_rect.height()),
                             self.mouse_image, QRectF(self.mouse_image.rect()))
                p.restore()
            key_elapsed = now - self.actions["right"]
            if not self.keyboard_hand_image.isNull():
                # Lower the resting keyboard paw and rotate around its wrist on key presses.
                remaining = self.action_until["right"] - now
                keyboard_hand_config = self.layout["keyboard_hand"]
                return_blend = max(0.0, min(1.0, remaining / keyboard_hand_config["return_seconds"]))
                angle = keyboard_hand_config["angle"] * math.sin(key_elapsed * keyboard_hand_config["speed"]) * return_blend if remaining > 0 else 0
                hand_base = keyboard_hand_config["rect"]
                key_rect = QRectF(*hand_base)
                pivot_x, pivot_y = keyboard_hand_config["pivot"]
                p.save()
                p.translate(pivot_x, pivot_y)
                p.rotate(angle)
                p.drawPixmap(QRectF(key_rect.x() - pivot_x, key_rect.y() - pivot_y,
                                    key_rect.width(), key_rect.height()),
                             self.keyboard_hand_image, QRectF(self.keyboard_hand_image.rect()))
                p.restore()
            if not self.mouse_hand_image.isNull():
                hand_config = self.layout["mouse_hand"]
                hand_base = hand_config["rect"]
                hand_track = hand_config["tracking"]
                mouse_rect = QRectF(hand_base[0] + self.gaze.x() * hand_track[0],
                                    hand_base[1] + self.gaze.y() * hand_track[1] + click_press * hand_config["click_y"],
                                    hand_base[2], hand_base[3])
                p.save()
                hand_pivot = hand_config["pivot"]
                p.translate(hand_pivot[0], hand_pivot[1])
                p.rotate(hand_config["click_angle"] * click_press)
                p.drawPixmap(QRectF(mouse_rect.x() - hand_pivot[0],
                                    mouse_rect.y() - hand_pivot[1],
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









