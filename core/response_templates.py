"""Шаблоны ответов бота — единый источник текстов."""


class ResponseTemplates:
    """Централизованные шаблоны ответов."""

    # --- Приветствие ---
    GREETING_RESPONSE = (
        "Привет! Я виртуальный ассистент IT-консалтинговой компании.\n\n"
        "Я могу помочь вам с:\n"
        "- Информацией о продуктах и услугах\n"
        "- Проверкой статуса заказа\n"
        "- Сроками и этапами работы\n"
        "- Технической поддержкой\n"
        "- Обратной связью\n\n"
        "Чем могу помочь?"
    )

    MAIN_MENU_RESPONSE = (
        "Чем могу помочь?\n\n"
        "- Информация о продуктах и услугах\n"
        "- Проверка статуса заказа\n"
        "- Сроки и этапы работы\n"
        "- Техническая поддержка\n"
        "- Обратная связь"
    )

    # --- Ошибки ---
    ERROR_RESPONSE = "Извините, произошла ошибка. Попробуйте перефразировать или напишите «менеджер»."
    ERROR_LATE_RESPONSE = "Извините, произошла ошибка. Попробуйте позже."
    BUTTON_ERROR_RESPONSE = "Произошла ошибка. Попробуйте заново."
    TRY_AGAIN_RESPONSE = "Хорошо, попробуйте задать вопрос другими словами."

    # --- Заказы ---
    ORDER_NOT_FOUND = "Заказ не найден. Проверьте номер заказа."
    ORDER_INPUT_REQUEST = "Пожалуйста, введите номер заказа (формат: A-XXXX):"
    ORDER_STATUS_FOUND_PREFIX = "📦 Заказ {}"
    ORDER_STATUS_STATUS_PREFIX = "Статус: {}"

    # --- Телефон ---
    PHONE_REQUEST = (
        "Пожалуйста, оставьте ваш телефон, чтобы менеджер мог с вами связаться.\n"
        "Формат: +7-XXX-XXX-XX-XX"
    )
    PHONE_CONFIRMATION = (
        "Спасибо! Телефон {} принят.\n"
        "Ваше обращение передано менеджеру. Он свяжется с вами в ближайшее время."
    )
    PHONE_INVALID = (
        "Не удалось распознать номер телефона.\n"
        "Пожалуйста, введите в формате +7-XXX-XXX-XX-XX\n"
        "или напишите «назад» для возврата в меню."
    )

    # --- Покупка ---
    BUY_DETAILS_REQUEST = (
        "Расскажите, что именно вас интересует?\n\n"
        "Опишите, какое решение или продукт вы хотите заказать, "
        "и менеджер свяжется с вами для уточнения."
    )
    BUY_PHONE_REQUEST = (
        "Отлично! Оставьте ваш телефон, и менеджер свяжется с вами для уточнения деталей заказа.\n"
        "Формат: +7-XXX-XXX-XX-XX"
    )
    BUY_PHONE_REQUEST_SHORT = (
        "Отлично! Оставьте ваш телефон, и менеджер свяжется с вами "
        "для уточнения деталей заказа.\n"
        "Формат: +7-XXX-XXX-XX-XX"
    )

    # --- FAQ ---
    FAQ_CHOICE = "Выберите тему:"
    FAQ_NOT_FOUND = "Информация по теме «{}» не найдена. Свяжитесь с менеджером."
    FAQ_PRICING_CONTACT = "По вопросам цен свяжитесь с менеджером."
    FAQ_FOLLOWUP_QUESTION = "Что именно вас интересует? Уточните, пожалуйста."
    FAQ_FOLLOWUP_WITH_ANSWER = "{}\n\nЧто-то ещё хотите узнать?"
    FAQ_WITH_ANSWER = "{}\n\nХотите узнать подробнее или сделать заказ?"
    FAQ_CROSSSELL = "{}\n\nХотите узнать точную цену под ваш бизнес? Оставьте контакт — менеджер рассчитает."

    # --- Уточнение ---
    CLARIFICATION_REQUEST = (
        "Я не совсем понял ваш вопрос. Уточните, пожалуйста:\n"
        "— Вы хотите что-то заказать?\n"
        "— Проверить статус заказа?\n"
        "— Или нужна консультация?"
    )

    # --- Обратная связь ---
    FEEDBACK_INPUT = "Пожалуйста, напишите ваш отзыв:"
    FEEDBACK_CONFIRMATION = "Спасибо за ваш отзыв! Он передан менеджеру."
    FEEDBACK_PHONE_REQUEST = (
        "Спасибо, что хотите поделиться мнением! "
        "Оставьте ваш телефон — менеджер свяжется с вами.\n"
        "Формат: +7-XXX-XXX-XX-XX"
    )

    # --- Поддержка ---
    SUPPORT_PHONE_REQUEST = (
        "Понял, сейчас помогу. Оставьте ваш телефон — "
        "специалист свяжется с вами для решения проблемы.\n"
        "Формат: +7-XXX-XXX-XX-XX"
    )

    # --- Передача менеджеру ---
    HANDOFF_CLIENT_MESSAGE = "Ваш вопрос передан менеджеру."
    HANDOFF_TOPIC_NEW_ORDER = "Новый заказ"
    HANDOFF_TOPIC_PRICING = "Вопрос по ценам"
    HANDOFF_TOPIC_DELIVERY = "Сроки выполнения"
    HANDOFF_TOPIC_SUPPORT = "Техническая поддержка"
    HANDOFF_TOPIC_FEEDBACK = "Обратная связь"
    HANDOFF_TOPIC_MANAGER = "Запрос менеджеру"
    HANDOFF_TOPIC_NO_ANSWER = "Не найден ответ в базе знаний"
    HANDOFF_TOPIC_UNHANDLED = "Необработанный запрос"

    # --- AI ---
    AI_CONTEXT_MAX_ENTRIES = 3

    # --- Детали заказа ---
    BUY_DETAIL_KEYWORDS = ["бот", "решени", "продукт", "услуг", "автоматизац"]

    # --- Кнопки ---
    BUTTON_MAIN_MENU = "main_menu"
    BUTTON_CHECK_ORDER = "check_order"
    BUTTON_ENTER_ORDER = "enter_order"
    BUTTON_FAQ = "faq"
    BUTTON_FEEDBACK = "feedback"
    BUTTON_MANAGER = "manager"
    BUTTON_CONFIRM_MANAGER = "confirm_manager"
    BUTTON_TRY_AGAIN = "try_again"
    BUTTON_FAQ_PRODUCTS = "faq_products"
    BUTTON_FAQ_DELIVERY = "faq_delivery"
    BUTTON_FAQ_SUPPORT = "faq_support"
    BUTTON_FAQ_PRICING = "faq_pricing"

    # --- Topic map для кнопок FAQ ---
    FAQ_TOPIC_MAP = {
        BUTTON_FAQ_PRODUCTS: "продукты",
        BUTTON_FAQ_DELIVERY: "сроки",
        BUTTON_FAQ_SUPPORT: "поддержка",
        BUTTON_FAQ_PRICING: "цены",
    }

    # --- Button payloads ---
    BUTTON_PAYLOADS = {
        BUTTON_MAIN_MENU: {"command": BUTTON_MAIN_MENU},
        BUTTON_CHECK_ORDER: {"command": BUTTON_CHECK_ORDER},
        BUTTON_ENTER_ORDER: {"command": BUTTON_ENTER_ORDER},
        BUTTON_FAQ: {"command": BUTTON_FAQ},
        BUTTON_FEEDBACK: {"command": BUTTON_FEEDBACK},
        BUTTON_MANAGER: {"command": BUTTON_MANAGER},
        BUTTON_CONFIRM_MANAGER: {"command": BUTTON_CONFIRM_MANAGER},
        BUTTON_TRY_AGAIN: {"command": BUTTON_TRY_AGAIN},
        BUTTON_FAQ_PRODUCTS: {"command": BUTTON_FAQ_PRODUCTS},
        BUTTON_FAQ_DELIVERY: {"command": BUTTON_FAQ_DELIVERY},
        BUTTON_FAQ_SUPPORT: {"command": BUTTON_FAQ_SUPPORT},
        BUTTON_FAQ_PRICING: {"command": BUTTON_FAQ_PRICING},
    }
