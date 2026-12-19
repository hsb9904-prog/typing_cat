from PySide6.QtCore import Qt, QTimer, QPointF, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QBrush
from PySide6.QtWidgets import QApplication, QWidget
from pynput import keyboard, mouse
import sys
import time

class TypingCat(QWidget):
    key_pressed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Typing Cat - Stage 1")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(240, 285)
        self.move(QApplication.primaryScreen().availableGeometry().width() - 260,
                  QApplication.primaryScreen().availableGeometry().height() - 260)
        self.actions = {"left": 0.0, "right": 0.0}
        self.active_keys = set()
        self.key_pressed.connect(self.register_key)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(16)
        self.keyboard_listener = keyboard.Listener(on_press=self.on_key)
        self.mouse_listener = mouse.Listener(on_click=self.on_click)
        self.keyboard_listener.start()
        self.mouse_listener.start()

    def on_key(self, key):
        if key == keyboard.Key.esc:
            self.key_pressed.emit("__QUIT__")
            return
        label = key.char.upper() if isinstance(key, keyboard.KeyCode) and key.char else getattr(key, "name", "").upper()
        self.key_pressed.emit(label)

    def register_key(self, label):
        if label == "__QUIT__":
            self.shutdown()
            return
        self.active_keys.add(label)
        self.actions["right"] = time.monotonic()
        QTimer.singleShot(180, lambda key=label: self.active_keys.discard(key))

    def on_click(self, x, y, button, pressed):
        if pressed:
            self.actions["left"] = time.monotonic()

    def shutdown(self):
        self.timer.stop()
        self.keyboard_listener.stop()
        self.mouse_listener.stop()
        self.close()
        QApplication.instance().quit()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            outline = QPen(QColor("#3b2b24"), 3)
            p.setPen(outline)
            p.setBrush(QColor("#f2a65a"))
            p.drawEllipse(54, 35, 132, 125)
            p.drawPolygon([QPointF(62, 58), QPointF(58, 12), QPointF(96, 39)])
            p.drawPolygon([QPointF(142, 39), QPointF(180, 12), QPointF(176, 58)])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#222222"))
            p.drawEllipse(84, 83, 11, 13)
            p.drawEllipse(145, 83, 11, 13)
            p.setBrush(QColor("#e98283"))
            p.drawEllipse(112, 103, 14, 9)
            self.draw_keyboard(p)
            now = time.monotonic()
            for side, x in (("left", 56), ("right", 146)):
                elapsed = now - self.actions[side]
                lift = 32 * abs(__import__("math").sin(elapsed * 18)) if elapsed < 0.55 else 0
                y = 143 - lift
                p.setPen(outline)
                p.setBrush(QColor("#f7c58c"))
                p.drawEllipse(int(x), int(y), 38, 29)
            p.setPen(QPen(QColor("white")))
            p.drawText(94, 179, "Typing Cat")
        finally:
            p.end()
    def draw_keyboard(self, p):
        rows = [
            [("ESC",1), ("1",1), ("2",1), ("3",1), ("4",1), ("5",1), ("6",1), ("7",1), ("8",1), ("9",1), ("0",1), ("-",1), ("=",1), ("BACK",1.7)],
            [("TAB",1.4), ("Q",1), ("W",1), ("E",1), ("R",1), ("T",1), ("Y",1), ("U",1), ("I",1), ("O",1), ("P",1), ("[",1), ("ENTER",1.7)],
            [("CAPS",1.7), ("A",1), ("S",1), ("D",1), ("F",1), ("G",1), ("H",1), ("J",1), ("K",1), ("L",1), (";",1), ("'",1)],
            [("SHIFT",2), ("Z",1), ("X",1), ("C",1), ("V",1), ("B",1), ("N",1), ("M",1), (",",1), (".",1), ("/",1), ("SHIFT",2)],
            [("CTRL",1.5), ("WIN",1.2), ("ALT",1.2), ("SPACE",6), ("ALT",1.2), ("CTRL",1.5)],
        ]
        key_w, key_h, gap, y = 12, 12, 2, 184
        for row in rows:
            x = 9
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







