"""Página de AUTOMATIZACIONES - Fase 8.

Sistema visual de reglas: condiciones + acciones.
"""

import json

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QDialog, QFormLayout, QLineEdit, QComboBox, QCheckBox,
    QSpinBox, QMessageBox, QTextEdit, QGroupBox
)
from PySide6.QtCore import Qt


EVENT_TYPES = [
    ("comment", "Comentario"),
    ("follower", "Nuevo seguidor"),
    ("gift", "Regalo recibido"),
    ("like", "Like"),
    ("share", "Compartido"),
]

CONDITION_TYPES = [
    ("", "(Ninguna)"),
    ("username", "Usuario es"),
    ("message_contains", "Mensaje contiene"),
    ("gift_name", "Regalo es"),
]

ACTION_TYPES = [
    ("play_sound", "Reproducir sonido"),
    ("play_voice", "Reproducir voz"),
    ("trigger_alert", "Disparar alerta"),
    ("log_event", "Registrar evento (log)"),
]


class RuleDialog(QDialog):
    """Diálogo para crear/editar una regla."""

    def __init__(self, rule: dict = None, sound_manager=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar regla" if rule else "Nueva regla")
        self.resize(600, 500)
        self.sound_manager = sound_manager
        self._rule = rule or {}
        self._actions: list[dict] = []

        # Parsear acciones existentes
        actions_str = self._rule.get("actions", "") or ""
        if actions_str:
            try:
                parsed = json.loads(actions_str)
                if isinstance(parsed, list):
                    self._actions = parsed
            except Exception:
                pass

        self._build_ui()
        self._load_rule()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Nombre de la regla")
        form.addRow("Nombre:", self.name_input)

        self.event_combo = QComboBox()
        for val, label in EVENT_TYPES:
            self.event_combo.addItem(label, val)
        form.addRow("Evento:", self.event_combo)

        self.enabled_cb = QCheckBox("Activar regla")
        form.addRow("", self.enabled_cb)

        self.cond_type_combo = QComboBox()
        for val, label in CONDITION_TYPES:
            self.cond_type_combo.addItem(label, val)
        self.cond_type_combo.currentIndexChanged.connect(self._on_cond_type_changed)
        form.addRow("Condición:", self.cond_type_combo)

        self.cond_value_input = QLineEdit()
        self.cond_value_input.setPlaceholderText("Valor de la condición")
        form.addRow("Valor:", self.cond_value_input)

        self.priority_spin = QSpinBox()
        self.priority_spin.setRange(0, 100)
        form.addRow("Prioridad:", self.priority_spin)

        layout.addLayout(form)

        # Acciones
        actions_box = QGroupBox("Acciones")
        actions_layout = QVBoxLayout(actions_box)

        self.actions_list = QListWidget()
        self.actions_list.setMaximumHeight(120)
        actions_layout.addWidget(self.actions_list)

        btn_row = QHBoxLayout()
        self.add_action_btn = QPushButton("Añadir acción")
        self.add_action_btn.clicked.connect(self._on_add_action)
        btn_row.addWidget(self.add_action_btn)

        self.remove_action_btn = QPushButton("Quitar acción")
        self.remove_action_btn.clicked.connect(self._on_remove_action)
        btn_row.addWidget(self.remove_action_btn)
        btn_row.addStretch(1)
        actions_layout.addLayout(btn_row)

        layout.addWidget(actions_box)

        # Botones
        btn_row2 = QHBoxLayout()
        btn_row2.addStretch(1)
        self.ok_btn = QPushButton("Guardar")
        self.ok_btn.clicked.connect(self._on_ok)
        btn_row2.addWidget(self.ok_btn)
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row2.addWidget(self.cancel_btn)
        layout.addLayout(btn_row2)

    def _load_rule(self):
        if not self._rule:
            self.enabled_cb.setChecked(True)
            return
        self.name_input.setText(self._rule.get("name", ""))
        ev = self._rule.get("event_type", "comment")
        idx = self.event_combo.findData(ev)
        if idx >= 0:
            self.event_combo.setCurrentIndex(idx)
        self.enabled_cb.setChecked(bool(self._rule.get("enabled", 1)))
        ct = self._rule.get("condition_type", "") or ""
        idx = self.cond_type_combo.findData(ct)
        if idx >= 0:
            self.cond_type_combo.setCurrentIndex(idx)
        self.cond_value_input.setText(self._rule.get("condition_value", "") or "")
        self.priority_spin.setValue(self._rule.get("priority", 0) or 0)
        self._refresh_actions_list()

    def _on_cond_type_changed(self):
        ct = self.cond_type_combo.currentData()
        self.cond_value_input.setEnabled(bool(ct))

    def _refresh_actions_list(self):
        self.actions_list.clear()
        for action in self._actions:
            self.actions_list.addItem(self._format_action(action))

    def _format_action(self, action: dict) -> str:
        t = action.get("type", "?")
        p = action.get("params", {})
        if t == "play_sound":
            return f"Sonido: {p.get('sound_file', '?')}"
        elif t == "play_voice":
            return f"Voz: {p.get('text', '?')[:40]}"
        elif t == "trigger_alert":
            return f"Alerta: {p.get('event_type', '?')}"
        elif t == "log_event":
            return f"Log: {p.get('message', '?')[:40]}"
        return t

    def _on_add_action(self):
        # Diálogo simple para elegir tipo y parámetros
        from PySide6.QtWidgets import QInputDialog
        labels = [label for _, label in ACTION_TYPES]
        choice, ok = QInputDialog.getItem(self, "Tipo de acción", "Selecciona:", labels, 0, False)
        if not ok:
            return
        # Encontrar la acción
        action_type = None
        for val, label in ACTION_TYPES:
            if label == choice:
                action_type = val
                break
        if not action_type:
            return

        params = {}
        if action_type == "play_sound":
            if self.sound_manager:
                sounds = self.sound_manager.list_sounds()
                if not sounds:
                    QMessageBox.warning(self, "Sin sonidos", "No hay sonidos importados.")
                    return
                names = [s["name"] for s in sounds]
                s_choice, ok2 = QInputDialog.getItem(self, "Sonido", "Selecciona:", names, 0, False)
                if not ok2:
                    return
                for s in sounds:
                    if s["name"] == s_choice:
                        params["sound_file"] = s["file"]
                        break
        elif action_type == "play_voice":
            text, ok2 = QInputDialog.getText(self, "Texto", "Texto (usa {username}, {gift_name}):", text="Gracias {username}")
            if not ok2:
                return
            params["text"] = text
        elif action_type == "trigger_alert":
            evs = ["follower", "gift", "like", "share"]
            ev_choice, ok2 = QInputDialog.getItem(self, "Alerta", "Tipo de alerta:", evs, 0, False)
            if not ok2:
                return
            params["event_type"] = ev_choice
        elif action_type == "log_event":
            msg, ok2 = QInputDialog.getText(self, "Log", "Mensaje (usa {username}):", text="Evento de {username}")
            if not ok2:
                return
            params["message"] = msg

        self._actions.append({"type": action_type, "params": params})
        self._refresh_actions_list()

    def _on_remove_action(self):
        row = self.actions_list.currentRow()
        if row >= 0 and row < len(self._actions):
            del self._actions[row]
            self._refresh_actions_list()

    def _on_ok(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Falta nombre", "Introduce un nombre para la regla.")
            return
        self.accept()

    def get_rule_data(self) -> dict:
        """Devuelve los datos de la regla para guardar."""
        return {
            "id": self._rule.get("id"),
            "name": self.name_input.text().strip(),
            "enabled": 1 if self.enabled_cb.isChecked() else 0,
            "event_type": self.event_combo.currentData(),
            "condition_type": self.cond_type_combo.currentData() or "",
            "condition_value": self.cond_value_input.text().strip(),
            "actions": json.dumps(self._actions),
            "priority": self.priority_spin.value(),
        }


class AutomationPage(QWidget):
    """Página de automatizaciones."""

    def __init__(self, rule_engine=None, database=None, sound_manager=None, parent=None):
        super().__init__(parent)
        self.rule_engine = rule_engine
        self.database = database
        self.sound_manager = sound_manager
        self._build_ui()
        self._load_rules()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        title = QLabel("Automatizaciones")
        title.setStyleSheet("color: #e0e0e0; font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        desc = QLabel("Crea reglas visuales: cuando ocurre un evento, se ejecutan acciones.")
        desc.setStyleSheet("color: #bfbfbf; font-size: 13px;")
        layout.addWidget(desc)

        self.rules_list = QListWidget()
        self.rules_list.setStyleSheet(
            "background-color: #1e1e1e; color: #e0e0e0; "
            "border: 1px solid #3e3e42; border-radius: 4px; "
            "font-size: 13px; padding: 4px;"
        )
        self.rules_list.itemDoubleClicked.connect(self._on_edit)
        layout.addWidget(self.rules_list, 1)

        btn_row = QHBoxLayout()
        self.new_btn = QPushButton("Nueva regla")
        self.new_btn.setFixedHeight(34)
        self.new_btn.clicked.connect(self._on_new)
        btn_row.addWidget(self.new_btn)

        self.edit_btn = QPushButton("Editar")
        self.edit_btn.setFixedHeight(34)
        self.edit_btn.clicked.connect(self._on_edit)
        btn_row.addWidget(self.edit_btn)

        self.delete_btn = QPushButton("Eliminar")
        self.delete_btn.setFixedHeight(34)
        self.delete_btn.clicked.connect(self._on_delete)
        btn_row.addWidget(self.delete_btn)

        btn_row.addStretch(1)
        layout.addLayout(btn_row)

    def _load_rules(self):
        if not self.database:
            return
        self.rules_list.clear()
        rules = self.database.get_all_rules()
        for r in rules:
            label = f"[{r.get('event_type', '?')}] {r.get('name', '?')}"
            if not r.get("enabled", 1):
                label += "  (desactivada)"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, r)
            self.rules_list.addItem(item)

    def _on_new(self):
        dlg = RuleDialog(rule=None, sound_manager=self.sound_manager, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_rule_data()
            if self.database:
                self.database.save_rule(data["name"], **{k: v for k, v in data.items() if k not in ("name", "id")})
                self._load_rules()
                if self.rule_engine:
                    self.rule_engine.reload_rules()

    def _on_edit(self):
        selected = self.rules_list.currentItem()
        if not selected:
            return
        rule = selected.data(Qt.UserRole)
        dlg = RuleDialog(rule=rule, sound_manager=self.sound_manager, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_rule_data()
            if self.database:
                self.database.save_rule(data["name"], **data)
                self._load_rules()
                if self.rule_engine:
                    self.rule_engine.reload_rules()

    def _on_delete(self):
        selected = self.rules_list.currentItem()
        if not selected:
            return
        rule = selected.data(Qt.UserRole)
        reply = QMessageBox.question(
            self, "Eliminar regla",
            f"¿Eliminar '{rule.get('name', '?')}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.database:
                self.database.delete_rule(rule["id"])
                self._load_rules()
                if self.rule_engine:
                    self.rule_engine.reload_rules()