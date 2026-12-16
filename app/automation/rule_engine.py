"""Motor de reglas de automatización.

Evalúa condiciones y ejecuta acciones cuando un evento coincide.
"""

from PySide6.QtCore import QObject, Signal

from app.automation.action_manager import ActionManager


class RuleEngine(QObject):
    """Motor de reglas de automatización."""

    rule_triggered = Signal(dict)  # regla que se ejecutó

    def __init__(self, database=None, action_manager=None, parent=None):
        super().__init__(parent)
        self.database = database
        self.action_manager = action_manager
        self._rules: list[dict] = []
        self._load_rules()

    def _load_rules(self):
        if self.database is None:
            return
        try:
            self._rules = self.database.get_all_rules()
        except Exception as e:
            print(f"[RuleEngine] error cargando reglas: {e}")

    def reload_rules(self):
        """Recarga las reglas desde SQLite."""
        self._load_rules()

    def on_event(self, event: dict):
        """Evalúa todas las reglas activas contra el evento."""
        for rule in self._rules:
            if not rule.get("enabled", 1):
                continue
            if self._matches(rule, event):
                self._execute_rule(rule, event)

    def _matches(self, rule: dict, event: dict) -> bool:
        """Evalúa si el evento coincide con las condiciones de la regla."""
        # Condición principal: tipo de evento
        rule_event = rule.get("event_type", "")
        if rule_event and rule_event != event.get("type", ""):
            return False

        # Condición adicional: tipo de condición
        cond_type = rule.get("condition_type") or ""
        cond_value = rule.get("condition_value") or ""

        if cond_type and cond_value:
            if cond_type == "username":
                return (event.get("username", "") or "").lower() == cond_value.lower()
            elif cond_type == "message_contains":
                return cond_value.lower() in (event.get("message", "") or "").lower()
            elif cond_type == "gift_name":
                return (event.get("gift_name", "") or "").lower() == cond_value.lower()
            # Si no se reconoce el tipo, no coincide
            return False

        return True

    def _execute_rule(self, rule: dict, event: dict):
        """Ejecuta las acciones de una regla."""
        if not self.action_manager:
            return
        actions_str = rule.get("actions", "") or ""
        if not actions_str:
            return
        try:
            import json
            actions = json.loads(actions_str)
            if not isinstance(actions, list):
                return
            for action in actions:
                self.action_manager.execute(action, event)
            self.rule_triggered.emit(rule)
        except Exception as e:
            print(f"[RuleEngine] error ejecutando acciones: {e}")