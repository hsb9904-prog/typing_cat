from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QPixmap, QIcon, QActionGroup
from PySide6.QtWidgets import (QApplication, QWidget, QSystemTrayIcon, QMenu, QStyle,
                               QDialog, QHBoxLayout, QVBoxLayout, QFormLayout,
                               QComboBox, QDoubleSpinBox, QLabel, QSplitter,
                               QPushButton, QMessageBox)
from pynput import keyboard, mouse
import sys
import time
import math
import os
import json
import re


def settings_path():
    root=os.environ.get("APPDATA",os.path.expanduser("~"))
    folder=os.path.join(root,"TypingCat")
    os.makedirs(folder,exist_ok=True)
    return os.path.join(folder,"settings.json")

def read_settings():
    try:
        with open(settings_path(),encoding="utf-8") as f:return json.load(f)
    except (OSError,ValueError):return {}

def write_settings(settings):
    with open(settings_path(),"w",encoding="utf-8") as f:json.dump(settings,f,ensure_ascii=False,indent=2)


def assets_path(*parts):
    """Resolve editable assets beside the executable, then bundled/source assets."""
    if getattr(sys, "frozen", False):
        executable_assets = os.path.join(os.path.dirname(sys.executable), "assets")
        if os.path.isdir(executable_assets):
            return os.path.join(executable_assets, *parts)
    bundle_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(bundle_dir, "assets", *parts)

def writable_assets_path(*parts):
    if getattr(sys, "frozen", False):
        return os.path.join(os.path.dirname(sys.executable), "assets", *parts)
    root = os.path.dirname(os.path.abspath(__file__))
    if os.path.isdir(os.path.join(root, "assets")):
        return os.path.join(root, "assets", *parts)
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TypingCat", "assets", *parts)

class LayoutCanvas(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor=editor
        self.setMinimumSize(600,420)
        self.setMouseTracking(True)
    def paintEvent(self,event): self.editor.paint_canvas(event)
    def mousePressEvent(self,event): self.editor.mouse_press(event)
    def mouseMoveEvent(self,event): self.editor.mouse_move(event)
    def mouseReleaseEvent(self,event): self.editor.drag=False

class LayoutEditor(QDialog):
    LAYERS = ["head", "eyes", "table", "keyboard", "mouse", "keyboard_hand", "mouse_hand"]
    VIEWPORT = "화면 크기"
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.data = {}
        self.loaded_model = None
        self.pivot_drag = False
        self.setWindowTitle("Typing Cat - 레이아웃 편집기")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.resize(1050, 760)
        root = QVBoxLayout(self)
        top = QHBoxLayout(); top.addWidget(QLabel("모델")); self.models = QComboBox(); self.models.addItems(app.models); top.addWidget(self.models)
        top.addWidget(QLabel("레이어")); self.layers = QComboBox(); self.layers.addItems(self.LAYERS); top.addWidget(self.layers)
        self.front_button=QPushButton("맨 앞으로"); self.back_button=QPushButton("맨 뒤로")
        self.front_button.clicked.connect(lambda: self.move_layer(True)); self.back_button.clicked.connect(lambda: self.move_layer(False))
        top.addWidget(self.back_button); top.addWidget(self.front_button); root.addLayout(top)
        self.canvas = LayoutCanvas(self); root.addWidget(self.canvas)
        self.drag = False; self.resize_drag = False
        viewport_form=QFormLayout(); self.viewport_fields=[]
        for label,lo,hi in (("촬영 기준 X",-4000,4000),("촬영 기준 Y",-4000,4000),("출력 위치 X",-4000,4000),("출력 위치 Y",-4000,4000),("화면 너비",100,1600),("화면 높이",100,1600)):
            s=QDoubleSpinBox(); s.setRange(lo,hi); s.setDecimals(0); s.setSingleStep(10); s.valueChanged.connect(self.viewport_changed); self.viewport_fields.append(s); viewport_form.addRow(label,s)
        root.addLayout(viewport_form)
        form = QFormLayout(); self.fields=[]
        for label in ("X", "Y", "너비", "높이"):
            s=QDoubleSpinBox(); s.setRange(-2000,2000); s.setDecimals(1); s.setSingleStep(.5); s.valueChanged.connect(self.fields_changed); self.fields.append(s); form.addRow(label,s)
        root.addLayout(form)
        self.pivot_box=QWidget()
        pivot_layout=QVBoxLayout(self.pivot_box); pivot_layout.setContentsMargins(0,0,0,0)
        pivot_layout.addWidget(QLabel("회전축 (Pivot)"))
        pivot_form=QFormLayout(); self.pivot_fields=[]
        for label in ("Pivot X", "Pivot Y"):
            s=QDoubleSpinBox(); s.setRange(-2000,2000); s.setDecimals(1); s.setSingleStep(.5); s.valueChanged.connect(self.pivot_changed); self.pivot_fields.append(s); pivot_form.addRow(label,s)
        pivot_layout.addLayout(pivot_form)
        root.addWidget(self.pivot_box)
        save=QPushButton("저장"); save.clicked.connect(self.save); root.addWidget(save)
        self.models.currentTextChanged.connect(self.model_changed)
        self.layers.currentTextChanged.connect(self.layer_changed)
        initial_model = app.current_model if app.current_model in app.models else app.models[0]
        self.models.setCurrentText(initial_model)
        self.model_changed(initial_model)
    def model_changed(self, name):
        name = str(name)
        if not name:
            return
        if self.models.currentText() != name:
            self.models.blockSignals(True)
            self.models.setCurrentText(name)
            self.models.blockSignals(False)
        try:
            with open(assets_path(name,"layout.json"),encoding="utf-8-sig") as f: data=json.load(f)
            if not isinstance(data,dict): raise ValueError("layout.json 최상위 값이 객체가 아닙니다.")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self,"모델 레이아웃을 열 수 없음",f"{name}의 layout.json을 읽지 못했습니다.\n{exc}")
            if self.loaded_model and self.loaded_model!=name:
                self.models.blockSignals(True); self.models.setCurrentText(self.loaded_model); self.models.blockSignals(False)
            return
        self.data=data; self.loaded_model=name
        self.data.setdefault("canvas_size", [self.app.width(), self.app.height()])
        self.data.setdefault("canvas_position", [0,0])
        self.data.setdefault("output_position", [0,0])
        for s,v in zip(self.viewport_fields,[*self.data["canvas_position"],*self.data["output_position"],*self.data["canvas_size"]]):s.blockSignals(True);s.setValue(v);s.blockSignals(False)
        for accessory in self.app.find_accessories(name):
            self.data.setdefault(accessory, [0, 0, 230, 230])
        self.refresh_layers()
        self.layer_changed(self.layers.currentText())
    def refresh_layers(self):
        previous=self.layers.currentText()
        keys=[self.VIEWPORT]+self.LAYERS+[k for k in self.data if k.startswith("accessory_")]
        self.layers.blockSignals(True); self.layers.clear(); self.layers.addItems(keys)
        if previous in keys:self.layers.setCurrentText(previous)
        self.layers.blockSignals(False)
    def move_layer(self, front):
        key=self.layers.currentText()
        if key not in self.data:return
        order=self.data.setdefault("layer_order", self.LAYERS+[k for k in self.data if k.startswith("accessory_")])
        order=[k for k in order if k in self.data and k!="layer_order"]
        for k in self.data:
            if (k in self.LAYERS or k.startswith("accessory_")) and k not in order:order.append(k)
        if key in order:order.remove(key)
        order.append(key) if front else order.insert(0,key)
        self.data["layer_order"]=order
        self.canvas.update()
    def viewport_changed(self, _):
        self.data["canvas_position"]=[int(s.value()) for s in self.viewport_fields[:2]]
        self.data["output_position"]=[int(s.value()) for s in self.viewport_fields[2:4]]
        self.data["canvas_size"]=[int(s.value()) for s in self.viewport_fields[4:6]]
        self.canvas.update()
    def rect(self):
        v=self.data.get(self.layers.currentText())
        if v is None: return [0,0,0,0]
        return v["rect"] if isinstance(v,dict) else v
    def layer_changed(self, key):
        key = str(key)
        if key == self.VIEWPORT:
            self.pivot_box.setVisible(False)
            x,y=self.data.get("canvas_position",[0,0]);ox,oy=self.data.get("output_position",[0,0]);w,h=self.data.get("canvas_size",[390,310])
            for s,v in zip(self.fields,[x,y,w,h]):s.blockSignals(True);s.setValue(v);s.blockSignals(False)
            self.canvas.update();return
        if key not in self.data:
            self.pivot_box.setVisible(False); self.canvas.update(); return
        for s,v in zip(self.fields,self.rect()): s.blockSignals(True); s.setValue(v); s.blockSignals(False)
        config=self.data[key]; has_pivot=isinstance(config,dict) and "pivot" in config
        self.pivot_box.setVisible(has_pivot)
        if has_pivot:
            for s,v in zip(self.pivot_fields,config["pivot"]):s.blockSignals(True);s.setValue(v);s.blockSignals(False)
        self.canvas.update()
    def fields_changed(self, _):
        key=self.layers.currentText()
        if key==self.VIEWPORT:
            self.data["canvas_position"]=[int(self.fields[0].value()),int(self.fields[1].value())]
            self.data["canvas_size"]=[int(self.fields[2].value()),int(self.fields[3].value())]
            for s,v in zip(self.viewport_fields,[*self.data["canvas_position"],*self.data.get("output_position",[0,0]),*self.data["canvas_size"]]):s.blockSignals(True);s.setValue(v);s.blockSignals(False)
            self.canvas.update();return
        if key not in self.data:return
        values=[round(s.value()*2)/2 for s in self.fields]; v=self.data[key]
        if isinstance(v,dict):v["rect"]=values
        else:self.data[key]=values
        self.canvas.update()
    def pivot_changed(self, _):
        key=self.layers.currentText(); config=self.data.get(key,{})
        if isinstance(config,dict) and "pivot" in config:
            config["pivot"]=[round(s.value()*2)/2 for s in self.pivot_fields]
            self.canvas.update()
    def paint_canvas(self,event):
        p=QPainter(self.canvas)
        try: self._paint_canvas(p)
        finally: p.end()
    def _paint_canvas(self,p):
        p.fillRect(self.canvas.rect(),QColor("#f5eee7")); p.translate(self.canvas.width()/2-120,35)
        order=self.data.get("layer_order", self.LAYERS+[k for k in self.data if k.startswith("accessory_")])
        for key in order:
            pix=QPixmap(assets_path(self.models.currentText(),key+".png")); v=self.data.get(key)
            if not pix.isNull() and v:
                r=v["rect"] if isinstance(v,dict) else v; p.drawPixmap(QRectF(*r),pix,QRectF(pix.rect()))
        key=self.layers.currentText(); config=self.data.get(key,{})
        if isinstance(config,dict) and "pivot" in config:
            x,y=config["pivot"]; p.setPen(QPen(QColor("#1677d2"),2)); p.drawLine(int(x-9),int(y),int(x+9),int(y)); p.drawLine(int(x),int(y-9),int(x),int(y+9)); p.drawEllipse(QPointF(x,y),4,4)
        r=QRectF(*self.rect()); p.setPen(QPen(QColor("#e24f36"),2)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(r); p.fillRect(QRectF(r.right()-7,r.bottom()-7,14,14),QColor("#e24f36"))
        cw,ch=self.data.get("canvas_size",[390,310]); vx,vy=self.data.get("canvas_position",[0,0])
        viewport=QRectF(-120+vx,vy,cw,ch)
        p.setPen(QPen(QColor("#1677d2"),2,Qt.PenStyle.DashLine)); p.drawRect(viewport)
        p.fillRect(QRectF(viewport.right()-7,viewport.bottom()-7,14,14),QColor("#1677d2"))
    def mouse_press(self,e):
        key=self.layers.currentText()
        origin=QPointF(self.canvas.width()/2-120,35)
        cw,ch=self.data.get("canvas_size",[390,310]); vx,vy=self.data.get("canvas_position",[0,0]); viewport=QRectF(origin.x()-120+vx,origin.y()+vy,cw,ch)
        if QRectF(viewport.right()-12,viewport.bottom()-12,24,24).contains(e.position()):
            if key != self.VIEWPORT:return
            ox,oy=self.data.get("output_position",[0,0])
            self.viewport_drag=True; self.viewport_resize=True; self.drag=True; self.start=e.position(); self.start_values=[vx,vy,ox,oy,cw,ch]; return
        if key==self.VIEWPORT and viewport.contains(e.position()):
            ox,oy=self.data.get("output_position",[0,0])
            self.viewport_drag=True; self.viewport_resize=False; self.drag=True; self.start=e.position(); self.start_values=[vx,vy,ox,oy,cw,ch]; return
        self.viewport_drag=False
        if key not in self.data:return
        selected=self.data[key]; selected_rect=selected.get("rect") if isinstance(selected,dict) else selected
        if not QRectF(origin.x()+selected_rect[0],origin.y()+selected_rect[1],selected_rect[2],selected_rect[3]).contains(e.position()):return
        config=self.data.get(key,{})
        self.pivot_drag=isinstance(config,dict) and "pivot" in config and (e.position()-origin-QPointF(*config["pivot"])).manhattanLength()<12
        self.drag=True
        self.resize_drag=not self.pivot_drag and QRectF(self.rect()[0]+origin.x()+self.rect()[2]-14,self.rect()[1]+origin.y()+self.rect()[3]-14,28,28).contains(e.position())
        self.start=e.position(); self.start_values=list(config["pivot"] if self.pivot_drag else self.rect())
    def mouse_move(self,e):
        if not self.drag:return
        d=e.position()-self.start; vals=self.start_values[:]
        if getattr(self,"viewport_drag",False):
            if self.viewport_resize:
                vals=[self.start_values[0],self.start_values[1],self.start_values[2],self.start_values[3],max(100,round(self.start_values[4]+d.x())),max(100,round(self.start_values[5]+d.y()))]
                self.data["canvas_size"]=vals[4:]
            else:
                vals=[round(self.start_values[0]+d.x()),round(self.start_values[1]+d.y()),*self.start_values[2:]]
            self.data["canvas_position"]=vals[:2]
            self.data["output_position"]=vals[2:4]
            for s,v in zip(self.viewport_fields,vals):s.blockSignals(True);s.setValue(v);s.blockSignals(False)
            self.canvas.update(); return
        if self.layers.currentText() not in self.data:return
        if self.pivot_drag:
            vals[0]+=d.x(); vals[1]+=d.y()
            for s,v in zip(self.pivot_fields,vals):s.blockSignals(True);s.setValue(round(v*2)/2);s.blockSignals(False)
            self.pivot_changed(0); self.start=e.position(); self.start_values=list(self.data[self.layers.currentText()]["pivot"]); return
        if self.resize_drag: vals[2]=max(1,vals[2]+d.x()); vals[3]=max(1,vals[3]+d.y())
        else: vals[0]+=d.x(); vals[1]+=d.y()
        for s,v in zip(self.fields,vals):s.blockSignals(True);s.setValue(round(v*2)/2);s.blockSignals(False)
        self.fields_changed(0)
    def save(self):
        name=self.models.currentText(); path=writable_assets_path(name,"layout.json"); os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path,"w",encoding="utf-8") as f:json.dump(self.data,f,ensure_ascii=False,indent=2);f.write("\n")
        if name==self.app.current_model:self.app.reload_model()

    def closeEvent(self, event):
        # Closing the editor should hide it; the tray menu can reopen the same window.
        event.ignore()
        self.hide()

class TypingCat(QWidget):
    LAYERS_FOR_RENDER = ["head", "eyes", "table", "keyboard", "mouse", "keyboard_hand", "mouse_hand"]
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
        self.settings=read_settings()
        self.eye_tracking_enabled=bool(self.settings.get("eye_tracking",True))
        saved_model=self.settings.get("last_model")
        self.current_model=saved_model if saved_model in self.models else ("model_01" if "model_01" in self.models else self.models[0])
        self.load_model(self.current_model)
        self.last_key_input = time.monotonic()
        self.blink_epoch = self.last_key_input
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
        self.autostart_action=self.tray_menu.addAction("Windows 시작 시 자동 실행")
        self.autostart_action.setCheckable(True)
        self.autostart_action.setChecked(bool(self.settings.get("autostart",self.autostart_enabled())))
        self.autostart_action.toggled.connect(self.set_autostart)
        self.set_autostart(self.autostart_action.isChecked())
        self.eye_tracking_action = self.tray_menu.addAction("아이트래킹 켜짐")
        self.eye_tracking_action.setCheckable(True)
        self.eye_tracking_action.setChecked(self.eye_tracking_enabled)
        self.eye_tracking_action.toggled.connect(self.set_eye_tracking)
        self.reload_action = self.tray_menu.addAction("새로고침")
        self.reload_action.triggered.connect(self.reload_model)
        self.editor_action = self.tray_menu.addAction("편집기 열기")
        self.editor_action.triggered.connect(self.open_editor)
        self.editor = None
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
        canvas_size = self.layout.get("canvas_size", [390, 310])
        if len(canvas_size) == 2:
            self.resize(max(100, int(canvas_size[0])), max(100, int(canvas_size[1])))
        canvas_position = self.layout.get("output_position", [0, 0])
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.width()-self.width()-20+int(canvas_position[0]),screen.height()-self.height()-30+int(canvas_position[1]))
        self.head_image = image("head.png")
        self.eyes_image = image("eyes.png")
        self.keyboard_hand_image = image("keyboard_hand.png")
        self.mouse_hand_image = image("mouse_hand.png")
        self.table_image = image("table.png")
        self.keyboard_image = image("keyboard.png")
        self.mouse_image = image("mouse.png")
        self.head_idle_image = image("head_idle.png")
        self.eyes_idle_image = image("eyes_idle.png")
        self.blink_image = image("blink.png")

    def set_model(self, model_name):
        if model_name not in self.models or model_name == self.current_model:
            return
        self.current_model = model_name
        self.settings["last_model"]=model_name
        write_settings(self.settings)
        self.load_model(model_name)
        self.update()

    def autostart_enabled(self):
        if os.name!="nt":return False
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
                winreg.QueryValueEx(key,"TypingCat")
                return True
        except (OSError,ImportError):return False

    def set_autostart(self, enabled):
        self.settings["autostart"]=bool(enabled)
        write_settings(self.settings)
        if os.name!="nt":return
        try:
            import winreg
            key_path=r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key_path,0,winreg.KEY_SET_VALUE) as key:
                if enabled:
                    if getattr(sys,"frozen",False):
                        command='"'+sys.executable+'"'
                    else:
                        command='"'+sys.executable+'" "'+os.path.abspath(sys.argv[0])+'"'
                    winreg.SetValueEx(key,"TypingCat",0,winreg.REG_SZ,command)
                else:
                    try:winreg.DeleteValue(key,"TypingCat")
                    except FileNotFoundError:pass
        except OSError as exc:
            self.autostart_action.blockSignals(True);self.autostart_action.setChecked(not enabled);self.autostart_action.blockSignals(False)
            QMessageBox.warning(self,"자동 실행 설정 실패",str(exc))

    def reload_model(self):
        self.load_model(self.current_model)
        self.update()

    def find_accessories(self, model_name):
        folder=assets_path(model_name)
        if not os.path.isdir(folder):
            folder=os.path.dirname(writable_assets_path(model_name,"layout.json"))
        if not os.path.isdir(folder):return []
        names=[os.path.splitext(n)[0] for n in os.listdir(folder)
               if re.fullmatch(r"accessory_\d+\.png",n,re.IGNORECASE)]
        return sorted(names,key=lambda n:int(n.split("_")[1]))

    def set_eye_tracking(self, enabled):
        self.eye_tracking_enabled = enabled
        self.settings["eye_tracking"]=bool(enabled)
        write_settings(self.settings)
        self.eye_tracking_action.setText("아이트래킹 켜짐" if enabled else "아이트래킹 꺼짐")
        self.update()

    def open_editor(self):
        if self.editor is not None and not self.editor.isVisible():
            self.editor.deleteLater()
            self.editor = None
        if self.editor is None:
            self.editor = LayoutEditor(self)
        self.editor.show()
        self.editor.raise_()
        self.editor.activateWindow()

    def on_key(self, key):
        label = key.char.upper() if isinstance(key, keyboard.KeyCode) and key.char else getattr(key, "name", "").upper()
        self.key_pressed.emit(label)

    def register_key(self, label):
        if label == "__QUIT__":
            self.shutdown()
            return
        self.active_keys.add(label)
        self.last_key_input = time.monotonic()
        now = time.monotonic()
        if now >= self.action_until["right"]:
            self.actions["right"] = now
        self.action_until["right"] = max(self.action_until["right"], now + 0.10)
        QTimer.singleShot(180, lambda key=label: self.active_keys.discard(key))

    def on_click(self, x, y, button, pressed):
        if pressed:
            self.mouse_clicked_activity()
            self.mouse_clicked.emit()

    def on_move(self, x, y):
        self.mouse_moved_activity()
        self.mouse_moved.emit(x, y)

    def mouse_clicked_activity(self):
        self.last_key_input = time.monotonic()

    def mouse_moved_activity(self):
        self.last_key_input = time.monotonic()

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
            capture_x,capture_y=self.layout.get("canvas_position",[0,0])
            p.translate(120-capture_x, -capture_y)
            self.gaze = QPointF(self.gaze.x()*.72+self.target_gaze.x()*.28, self.gaze.y()*.72+self.target_gaze.y()*.28)
            eye_gaze = self.gaze if self.eye_tracking_enabled else QPointF(0, 0)
            idle = time.monotonic() - self.last_key_input >= 60
            head_image = self.head_idle_image if idle and not self.head_idle_image.isNull() else self.head_image
            eyes_image = self.eyes_idle_image if idle and not self.eyes_idle_image.isNull() else self.eyes_image
            blink_phase = (time.monotonic() - self.blink_epoch) % 8.0
            if not idle and blink_phase < 0.16 and not self.blink_image.isNull():
                eyes_image = self.blink_image
            accessory_names=self.find_accessories(self.current_model)
            saved_order=self.layout.get("layer_order",self.LAYERS_FOR_RENDER + accessory_names)
            core_order=self.LAYERS_FOR_RENDER
            accessory_names.sort(key=lambda name:saved_order.index(name) if name in saved_order else len(saved_order))
            back_accessories=[a for a in accessory_names if a in saved_order and saved_order.index(a)<min((saved_order.index(k) for k in core_order if k in saved_order),default=len(saved_order))]
            front_accessories=[a for a in accessory_names if a not in back_accessories]
            def draw_accessories(names):
                for accessory in names:
                    config=self.layout.get(accessory,[0,0,230,230])
                    rect=config.get("rect") if isinstance(config,dict) else config
                    image=QPixmap(assets_path(self.current_model,accessory+".png"))
                    if image.isNull():image=QPixmap(writable_assets_path(self.current_model,accessory+".png"))
                    if not image.isNull() and rect: p.drawPixmap(QRectF(*rect),image,QRectF(image.rect()))
            draw_accessories(back_accessories)
            outline = QPen(QColor("#3b2b24"), 3)
            # Both source PNGs share a 512x512 canvas; keeping the same target
            # rectangle preserves their alignment and transparent edges.
            image_rect = QRectF(*self.layout["head"])
            if not head_image.isNull():
                p.drawPixmap(image_rect, head_image, QRectF(head_image.rect()))
            if not eyes_image.isNull():
                eye_base = self.layout["eyes"]
                eye_track = self.layout["eyes_tracking"]
                eye_rect = QRectF(eye_base[0] + eye_gaze.x() * eye_track[0],
                                  eye_base[1] + eye_gaze.y() * eye_track[1],
                                  eye_base[2], eye_base[3])
                p.drawPixmap(eye_rect, eyes_image, QRectF(eyes_image.rect()))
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
            draw_accessories(front_accessories)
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
app.setQuitOnLastWindowClosed(False)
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









