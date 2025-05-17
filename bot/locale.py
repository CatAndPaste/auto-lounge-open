# meta
DESC = "Telegram-бот магазина автозапчастей AutoLounge. Оформляйте заявки, следите за заказами, общайтесь с менеджером."
DESC_SHORT = "Подбор автозапчастей"

HELP_TEXT = ("📦 Подбор автозапчастей — ИП Ракитин Михаил Владимирович\n"
             "ИНН: 290123353464\n"
             "ОГРНИП: 325290000022260\n"
             "Телефон: 8(960)009-97-97 (доступен в Telegram, VK, WhatsApp)\n\n"
             "📍 Адрес точки выдачи:\n"
             "г. Архангельск, ул. Тимме, д. 30, 1 этаж (вход с ул. Тимме)\n\n"
             "🕒 График работы:\n"
             "Пн–Пт: 10:00–19:00\n"
             "Сб: 11:00–17:00\n"
             "Вс: выходной\n\n"
             "💬 По всем вопросам: @auto\_lounge\n\n"
             "📄 Политика конфиденциальности (PDF): https://auto-lounge.ru/media/eula.pdf")

POSTFIX_EULA = ("Продолжая, вы соглашаетесь с "
                "обработкой персональных данных (PDF): https://auto-lounge.ru/media/eula.pdf")

# commands
CMD_START = "Главное меню"
CMD_HELP = "О компании"
CMD_NEW_REQUEST = "Оставить заявку"
CMD_MY_REQUESTS = "Ваши заявки"
CMD_MY_ORDERS = "Ваши заказы"
CMD_MY_CARS = "Ваш гараж"

# /start
# Main Menu
START_TEXT = "Добро пожаловать! Выберите, что хотите сделать:"
BTN_MAKE_REQUEST = "🔧 Оставить заявку на подбор"
BTN_AI_CHAT = "🤖 Подобрать с помощью ИИ (скоро)"
BTN_CHECK_STOCK = "🔎 Посмотреть наличие и цены (скоро)"
BTN_MY_REQUESTS = "📋 Мои заявки"
BTN_MY_ORDERS = "📑 История заказов"
BTN_MY_CARS = "🚗 Гараж"
BTN_HELP = "📞 О компании"
BTN_WRITE_US = "📨 Напишите нам"

# add_car
BTN_BACK = "Назад"
BTN_CANCEL = "Отмена"
BTN_EDIT = "✏️ Изменить"
BTN_DELETE = "🗑️ Удалить"
BTN_CONFIRM = "✅ Всё верно"
BTN_EXIT = "❌ Отменить и выйти"
BTN_SAVE_CAR = "💾 Добавить в гараж"
BTN_ADD_CAR = "➕ Добавить автомобиль"
BTN_ADD_OTHER_CAR = "➕ Добавить другой автомобиль"
BTN_TO_HOME = "🏠 В главное меню"
BTN_SEND_MESSAGE = "📨 Отправить сообщение"
BTN_CANCEL_REQUEST = "🚫 Отменить заявку"
BTN_SKIP = "Пропустить"
BTN_CONTINUE = "Продолжить"
BTN_NEW_PART = "Новая"
BTN_USED_PART = "Б/У"
BTN_NOT_FROM_GARAGE = "Не из гаража"
BTN_CONFIRM_REQUEST = "✅ Подтвердить"
BTN_CANCEL_ACTION = "❌ Отменить"
BTN_ADD_TO_GARAGE_SWITCH = "Добавить в гараж"
BTN_CONTINUE_AND_ADD = "✅ Добавить в гараж и продолжить"
BTN_CONTINUE_WITHOUT_ADD = "➡️ Продолжить без добавления"

MSG_CAR_EDIT_CANCELLED = "Редактирование отменено, информация не сохранена"
MSG_CAR_ADD_CANCELLED = "Добавление автомобиля отменено"

MSG_VIN_PROMPT = "Пожалуйста введите VIN.\n_Эта информация нужна для подбора товара_"

MSG_VIN_TEXT_ONLY = "❗️ Введите VIN **текстом**, мы пока не поддерживаем распознавание изображений"
MSG_VIN_INVALID = "❗️ VIN некорректен, попробуйте ещё раз:"
MSG_VIN_DUPLICATE = "❗️ У вас в гараже уже есть машина с таким VIN!"
MSG_FETCHING_CAR = "⏳ Получаю данные об автомобиле..."

TEMPLATE_CAR_FOUND = (
    "Удалось найти следующую информацию:\n"
    "• Производитель: *{brand}*\n"
    "• Модель: *{model}*\n"
    "• Год: *{year}*\n"
    "• Номер: *{plate}*\n\n"
    "Всё правильно?"
)

TEMPLATE_STEP_PROMPT = (
    "*Шаг {step}/4*: Введите {name}:\n\nТекущее: `{current}`"
)
TEMPLATE_STEP_PROMPT_EMPTY = (
    "*Шаг {step}/4*: Введите {name}:"
)

TEMPLATE_FINAL_CHECK = (
    "*Проверьте данные автомобиля:*\n"
    "VIN: `{vin}`\n"
    "Производитель: {brand}\n"
    "Модель: {model}\n"
    "Год: {year}\n"
    "Номер: {plate}"
)

TEMPLATE_CAR_DETAILS = (
    "*{name}*\n"
    "VIN: `{vin}`\n"
    "Год: {year}\n"
    "Номер: {plate}\n"
    "Добавлен: {date:%d.%m.%Y}"
)

STEP_BRAND = "производителя"
STEP_MODEL = "модель"
STEP_YEAR = "год производства"
STEP_PLATE = "госномер (или примечание, оно отобразится в гараже)"

MSG_TEXT_ONLY = "❗️ Пожалуйста, отправьте **текстовое сообщение**."
MSG_INPUT_INVALID = "❗️ Некорректный ввод, попробуйте ещё раз:"
MSG_USE_INLINE = "Пожалуйста, воспользуйтесь кнопками под сообщением."
MSG_CAR_SAVED = "✅ Автомобиль добавлен в ваш гараж!"
MSG_CHANGES_SAVED = "✅ Изменения сохранены."

MSG_GARAGE_EMPTY = "Ваш гараж пуст"
MSG_GARAGE_TITLE = "Ваш гараж:"
MSG_CAR_NOT_FOUND = "❗️ Автомобиль не найден."
MSG_CAR_DELETED = "Автомобиль удалён!"

REQ_ITEM_PREFIX = "Заявка №"

# Placeholders
WIP = "Данный раздел пока недоступен. Следите за новостями!"
