import json


def _button(text: str, payload: dict = None, color: str = "secondary") -> dict:
    btn = {
        "action": {
            "type": "text",
            "label": text,
        }
    }
    if payload:
        btn["action"]["payload"] = json.dumps(payload)
    if color:
        btn["color"] = color
    return btn


def _make_keyboard(buttons: list[list[dict]], one_time: bool = False, inline: bool = False) -> str:
    keyboard = {
        "one_time": one_time,
        "inline": inline,
        "buttons": buttons,
    }
    return json.dumps(keyboard, ensure_ascii=False)


def get_main_keyboard() -> str:
    return _make_keyboard(
        [
            [_button("Проверить заказ", {"command": "check_order"}, "primary"),
             _button("Частые вопросы", {"command": "faq"}, "primary")],
            [_button("Оставить отзыв", {"command": "feedback"}, "secondary"),
             _button("Связаться с менеджером", {"command": "manager"}, "positive")],
        ],
        inline=True,
    )


def get_faq_keyboard() -> str:
    return _make_keyboard(
        [
            [_button("Автоматизация продаж", {"command": "faq_products"})],
            [_button("Сроки", {"command": "faq_delivery"})],
            [_button("Техническая поддержка", {"command": "faq_support"})],
            [_button("Стоимость", {"command": "faq_pricing"})],
            [_button("Назад", {"command": "main_menu"})],
        ],
        inline=True,
    )


def get_order_keyboard() -> str:
    return _make_keyboard(
        [
            [_button("Назад", {"command": "main_menu"})],
        ],
        inline=True,
    )


def get_manager_keyboard() -> str:
    return _make_keyboard(
        [
            [_button("Да, передать менеджеру", {"command": "confirm_manager"}, "positive")],
            [_button("Назад", {"command": "main_menu"})],
        ],
        inline=True,
    )


def get_back_keyboard() -> str:
    return _make_keyboard(
        [
            [_button("Назад в меню", {"command": "main_menu"})],
        ],
        inline=True,
    )
