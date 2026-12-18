import json, os, traceback
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QStackedWidget, QListWidget, QListWidgetItem, QMessageBox, QTextEdit, QLineEdit,
    QComboBox, QFormLayout, QFileDialog, QCheckBox
)
import core

LIGHT = """
QWidget { background:#F3F6FB; color:#263449; font-family:'Segoe UI'; font-size:10pt; }
QFrame#card { background:#FFFFFF; border:1px solid #E1E8F2; border-radius:14px; }
QLabel#muted { color:#718198; } QPushButton { background:#E7F0FC; border:1px solid #D5E4F6; border-radius:9px; padding:9px 13px; }
QPushButton:hover { background:#D9E9FC; } QPushButton#primary { background:#397FC7; color:white; border:0; }
QListWidget { background:#EAF0F8; border:0; border-radius:12px; padding:6px; }
QListWidget::item { padding:12px; border-radius:8px; } QListWidget::item:selected { background:#D5E7FA; color:#174A7A; }
QLineEdit,QComboBox { background:white; border:1px solid #D8E1ED; border-radius:8px; padding:8px; }
QTextEdit { background:#FAFCFF; border:1px solid #E1E8F2; border-radius:10px; }
"""
DARK = """
QWidget { background:#111A28; color:#E6EEF9; font-family:'Segoe UI'; font-size:10pt; }
QFrame#card { background:#1A2738; border:1px solid #2B3B50; border-radius:14px; }
QLabel#muted { color:#9AABC1; } QPushButton { background:#263A52; border:1px solid #354C67; border-radius:9px; padding:9px 13px; color:#E6EEF9; }
QPushButton:hover { background:#314D6C; } QPushButton#primary { background:#397FC7; color:white; border:0; }
QListWidget { background:#172335; border:0; border-radius:12px; padding:6px; }
QListWidget::item { padding:12px; border-radius:8px; } QListWidget::item:selected { background:#294A6D; color:white; }
QLineEdit,QComboBox { background:#172335; border:1px solid #35465D; border-radius:8px; padding:8px; color:#E6EEF9; }
QTextEdit { background:#152235; border:1px solid #35465D; border-radius:10px; }
"""

class Worker(QThread):
    done = Signal(object, object)
    def __init__(self, fn): super().__init__(); self.fn=fn
    def run(self):
        try: self.done.emit(self.fn(), None)
        except Exception as e: self.done.emit(None, str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FROST SPOOFER")
        self.setWindowIcon(QIcon(str(self.asset_path("assets/frost-spoofer.ico"))))
        self.resize(1120, 740)
        self.dark = False
        self.backup_path = None
        self.root = QWidget(); self.setCentralWidget(self.root)
        outer = QHBoxLayout(self.root); outer.setContentsMargins(18,18,18,18); outer.setSpacing(16)
        self.nav = QListWidget(); self.nav.setFixedWidth(220)
        for x in ["Обзор","Сеть","Пресеты","Восстановление","Журнал","Настройки"]: self.nav.addItem(QListWidgetItem(x))
        outer.addWidget(self.nav)
        right = QVBoxLayout(); outer.addLayout(right,1)
        head = QHBoxLayout()
        brand = QVBoxLayout()
        logo = QLabel()
        logo_renderer = QSvgRenderer(str(self.asset_path("assets/frost-spoofer-logo.svg")))
        logo_pixmap = QPixmap(500, 150)
        logo_pixmap.fill(Qt.transparent)
        painter = QPainter(logo_pixmap)
        if logo_renderer.isValid():
            logo_renderer.render(painter)
        painter.end()
        if not logo_pixmap.isNull():
            logo.setPixmap(logo_pixmap)
            brand.addWidget(logo)
        title = QLabel("FROST SPOOFER")
        title.setStyleSheet("font-size:20pt;font-weight:700;color:#75DFFF;")
        sub = QLabel("FROST EDITION  •  SYSTEM CONTROL CENTER")
        sub.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(sub)
        head.addLayout(brand)
        head.addStretch()
        self.theme_btn = QPushButton("☾  Тёмная тема"); self.theme_btn.clicked.connect(self.toggle_theme); head.addWidget(self.theme_btn)
        right.addLayout(head)
        self.stack = QStackedWidget(); right.addWidget(self.stack,1)
        self.pages = [self.overview_page(), self.network_page(), self.presets_page(), self.recovery_page(), self.logs_page(), self.settings_page()]
        for p in self.pages: self.stack.addWidget(p)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex); self.nav.setCurrentRow(0)
        self.status = QLabel("● Готово · изменения не выполняются"); self.status.setObjectName("muted"); right.addWidget(self.status)
        self.apply_theme(); self.refresh_inventory()

    @staticmethod
    def asset_path(relative):
        import sys
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        return base / relative

    def card(self, title, description=""):
        f=QFrame(); f.setObjectName("card"); l=QVBoxLayout(f); l.setContentsMargins(18,16,18,16)
        t=QLabel(title); t.setStyleSheet("font-size:14pt;font-weight:650;"); l.addWidget(t)
        if description:
            d=QLabel(description); d.setObjectName("muted"); d.setWordWrap(True); l.addWidget(d)
        return f,l

    def overview_page(self):
        w=QWidget(); l=QVBoxLayout(w); l.setSpacing(12)
        c,cl=self.card("Состояние компьютера","Инвентаризация только читает системные сведения и не меняет настройки.")
        self.info=QTextEdit(); self.info.setReadOnly(True); self.info.setMinimumHeight(300); cl.addWidget(self.info)
        row=QHBoxLayout(); b=QPushButton("Обновить диагностику"); b.clicked.connect(self.refresh_inventory); row.addWidget(b)
        ext=QPushButton("Проверить внешний IP"); ext.clicked.connect(self.check_external); row.addWidget(ext); cl.addLayout(row)
        l.addWidget(c); l.addStretch(); return w

    def network_page(self):
        w=QWidget(); l=QVBoxLayout(w); l.setSpacing(12)
        c,cl=self.card("Network Manager","Перед изменением DNS создаётся резервная копия параметров сетевых адаптеров.")
        self.adapter=QComboBox(); self.dns=QLineEdit(); self.dns.setPlaceholderText("Например: 1.1.1.1, 1.0.0.1")
        form=QFormLayout(); form.addRow("Сетевой адаптер",self.adapter); form.addRow("DNS-серверы",self.dns); cl.addLayout(form)
        r=QHBoxLayout()
        b=QPushButton("Применить DNS"); b.setObjectName("primary"); b.clicked.connect(self.apply_dns); r.addWidget(b)
        b=QPushButton("Очистить DNS-кэш"); b.clicked.connect(lambda:self.run_task(core.flush_dns,"Очистка DNS-кэша")); r.addWidget(b)
        b=QPushButton("Обновить DHCP"); b.clicked.connect(self.renew); r.addWidget(b); cl.addLayout(r)
        l.addWidget(c)
        c2,cl2=self.card("Сброс сетевого стека","Сброс Winsock может временно повлиять на подключение. После операции потребуется перезагрузка.")
        b=QPushButton("Сбросить Winsock"); b.clicked.connect(self.winsock); cl2.addWidget(b); l.addWidget(c2); l.addStretch(); return w

    def presets_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        c,cl=self.card("Готовые профили","Пресеты не применяются скрытно: сначала показывается состав операции.")
        for title,desc,fn in [
            ("SAFE DEFAULT","Только диагностика и очистка DNS-кэша.",core.flush_dns),
            ("PRIVACY CHECK","Проверка сетевых и системных сведений без изменения идентификаторов.",core.inventory),
            ("NETWORK RECOVERY","Создать резервную копию и обновить DHCP. Возможен кратковременный разрыв сети.",None)
        ]:
            row=QHBoxLayout(); lab=QLabel(f"<b>{title}</b><br><span style='color:#8192A8'>{desc}</span>"); lab.setTextFormat(Qt.RichText); row.addWidget(lab,1)
            btn=QPushButton("Запустить"); btn.clicked.connect(lambda checked=False,t=title,f=fn:self.run_preset(t,f)); row.addWidget(btn); cl.addLayout(row)
        l.addWidget(c); l.addStretch(); return w

    def recovery_page(self):
        w=QWidget(); l=QVBoxLayout(w)
        c,cl=self.card("Recovery Center","Создавайте резервные копии до изменений. Храните их в безопасном месте.")
        b=QPushButton("Создать резервную копию сети"); b.setObjectName("primary"); b.clicked.connect(self.make_backup); cl.addWidget(b)
        row=QHBoxLayout(); self.backup_label=QLabel("Файл восстановления не выбран"); self.backup_label.setObjectName("muted"); row.addWidget(self.backup_label,1)
        b=QPushButton("Выбрать файл…"); b.clicked.connect(self.choose_backup); row.addWidget(b); cl.addLayout(row)
        b=QPushButton("Восстановить выбранную копию"); b.clicked.connect(self.restore); cl.addWidget(b)
        reboot_btn=QPushButton("Перезагрузить Windows")
        reboot_btn.clicked.connect(self.request_reboot)
        cl.addWidget(reboot_btn)
        l.addWidget(c); l.addStretch(); return w

    def logs_page(self):
        w=QWidget(); l=QVBoxLayout(w); c,cl=self.card("Журнал операций","Локальный журнал хранится в профиле пользователя Windows.")
        self.logview=QTextEdit(); self.logview.setReadOnly(True); cl.addWidget(self.logview)
        b=QPushButton("Обновить журнал"); b.clicked.connect(self.refresh_logs); cl.addWidget(b); l.addWidget(c); return w

    def settings_page(self):
        w=QWidget(); l=QVBoxLayout(w); c,cl=self.card("Настройки оформления и безопасности")
        self.auto_backup=QCheckBox("Создавать резервную копию перед изменениями (обязательно для изменяющих операций)")
        self.auto_backup.setChecked(True); self.auto_backup.setEnabled(False); cl.addWidget(self.auto_backup)
        cl.addWidget(QLabel("Тема интерфейса переключается кнопкой в верхней панели."))
        cl.addWidget(QLabel("Приложение не изменяет BIOS, прошивки, серийные номера и защищённые HWID."))
        l.addWidget(c); l.addStretch(); return w

    def apply_theme(self): self.setStyleSheet(DARK if self.dark else LIGHT)
    def toggle_theme(self):
        self.dark=not self.dark; self.theme_btn.setText("☀  Светлая тема" if self.dark else "☾  Тёмная тема"); self.apply_theme()
    def ask_admin(self):
        if not core.is_admin():
            QMessageBox.warning(self,"Нужны права администратора","Для этой операции запустите FROST SPOOFER от имени администратора.")
            return False
        return True
    def run_task(self, fn, title):
        self.status.setText(f"◌ Выполняется: {title}")
        self.worker=Worker(fn); self.worker.done.connect(lambda result,error:self.task_done(title,result,error)); self.worker.start()
    def task_done(self,title,result,error):
        if error: QMessageBox.critical(self,title,error); self.status.setText("● Операция завершилась ошибкой"); core.log(f"Ошибка {title}: {error}")
        else: QMessageBox.information(self,title,str(result)); self.status.setText("● Операция завершена"); self.refresh_inventory()
        self.refresh_logs()
    def refresh_inventory(self):
        self.run_task(self._inventory_text,"Диагностика")
    def _inventory_text(self):
        data=core.inventory()
        return data
    def check_external(self):
        self.run_task(core.external_ip,"Внешний IP")
    def _show_inventory(self,data):
        self.info.setPlainText(json.dumps(data,ensure_ascii=False,indent=2))
        self.adapter.clear()
        adapters=data.get("Adapters",[])
        if isinstance(adapters,dict): adapters=[adapters]
        for a in adapters:
            if a.get("Name"): self.adapter.addItem(a["Name"])
    def apply_dns(self):
        if not self.ask_admin(): return
        if not self.adapter.currentText(): QMessageBox.warning(self,"DNS","Сначала обновите список адаптеров."); return
        if QMessageBox.question(self,"Подтверждение","Будет сохранена резервная копия, затем изменится DNS выбранного адаптера. Продолжить?")!=QMessageBox.Yes:return
        self.run_task(lambda:core.set_dns(self.adapter.currentText(),self.dns.text()),"Изменение DNS")
    def renew(self):
        if not self.ask_admin(): return
        if QMessageBox.question(self,"Подтверждение","DHCP release/renew может временно отключить интернет. Продолжить?")!=QMessageBox.Yes:return
        self.run_task(lambda:(core.snapshot(),core.renew_dhcp())[1],"Обновление DHCP")
    def winsock(self):
        if not self.ask_admin(): return
        if QMessageBox.question(self,"Сброс Winsock","Сетевые приложения могут временно потерять подключение. Потребуется перезагрузка. Продолжить?")!=QMessageBox.Yes:return
        self.run_task(core.reset_winsock,"Сброс Winsock")
    def make_backup(self):
        if not self.ask_admin(): return
        self.run_task(core.snapshot,"Создание резервной копии")
    def choose_backup(self):
        p,_=QFileDialog.getOpenFileName(self,"Выбрать резервную копию",str(core.BACKUP_DIR),"JSON (*.json)")
        if p: self.backup_path=p; self.backup_label.setText(p)
    def restore(self):
        if not self.ask_admin(): return
        if not self.backup_path: QMessageBox.warning(self,"Восстановление","Выберите файл резервной копии."); return
        if QMessageBox.warning(self,"Восстановление","Сетевые настройки будут заменены значениями из резервной копии. Интернет может прерваться.",QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        self.run_task(lambda:core.restore_snapshot(self.backup_path),"Восстановление сети")
    def request_reboot(self):
        if not self.ask_admin(): return
        answer = QMessageBox.warning(
            self, "Перезагрузка Windows",
            "Компьютер будет перезагружен через 15 секунд. Сохраните открытые документы. Продолжить?",
            QMessageBox.Yes | QMessageBox.No
        )
        if answer == QMessageBox.Yes:
            self.run_task(core.reboot, "Планирование перезагрузки")

    def run_preset(self,title,fn):
        if title=="NETWORK RECOVERY":
            if not self.ask_admin(): return
            if QMessageBox.question(self,title,"Создать резервную копию и выполнить DHCP release/renew?")!=QMessageBox.Yes:return
            self.run_task(lambda:(core.snapshot(),core.renew_dhcp())[1],title)
        elif fn: self.run_task(fn,title)
    def refresh_logs(self):
        paths=sorted(core.LOG_DIR.glob("*.log"))
        self.logview.setPlainText("\n".join(p.read_text(encoding="utf-8",errors="replace") for p in paths[-7:])[-20000:])
    def task_done(self,title,result,error):
        if error:
            QMessageBox.critical(self,title,error); self.status.setText("● Операция завершилась ошибкой"); core.log(f"Ошибка {title}: {error}")
        else:
            if isinstance(result,dict): self._show_inventory(result); shown="Диагностика обновлена."
            else: shown=str(result)
            QMessageBox.information(self,title,shown); self.status.setText("● Операция завершена")
        self.refresh_logs()
