"""Управление состоянием диалога и flow-логикой."""
from models import MessageIntent, DialogueState
from logger import logger


class DialogueFlow:
    """Управляет переходами между состояниями диалога."""

    def __init__(self):
        self.states: dict[int, DialogueState] = {}

    def get_state(self, user_id: int) -> DialogueState:
        """Получает или создаёт состояние пользователя."""
        if user_id not in self.states:
            self.states[user_id] = DialogueState(user_id=user_id)
        return self.states[user_id]

    def clear_state(self, user_id: int):
        """Удаляет состояние пользователя."""
        if user_id in self.states:
            del self.states[user_id]

    def reset_to_menu(self, user_id: int) -> None:
        """Сбрасывает состояние в главное меню."""
        state = self.get_state(user_id)
        state.reset()
