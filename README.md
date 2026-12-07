# Homework Bot VK

VK-бот, который следит за статусом домашних работ на платформе 
"Практикум Домашка" и присылает уведомления об изменениях
в VK.

## Что делает бот

- Раз в 10 минут опрашивает API Практикум Домашка.
- Проверяет статусы отправленных на ревью домашних работ.
- При изменении статуса отправляет уведомление в VK.
- Логирует свою работу и сообщает о критических проблемах в VK.

## Стек

- Python 3.10+
- vk_api — работа с VK API
- requests — запросы к API Практикум Домашка
- python-dotenv — загрузка переменных окружения
- pytest, flake8 — тесты и линтер

## Установка

1. Клонируйте репозиторий:
    ```bash
    git clone <url-репозитория>
    cd homework_bot-vk
    ```

2. Создайте и активируйте виртуальное окружение:
    ```bash
    python -m venv venv
    source venv/bin/activate  # Linux/macOS
    venv\Scripts\activate     # Windows
    ```

3. Установите зависимости:
    ```bash
    pip install -r requirements.txt
    ```

## Настройка

Создайте в корне проекта файл `.env` и заполните его:

```env
PRACTICUM_TOKEN=ваш_токен_практикума
VK_TOKEN=ваш_токен_vk
VK_USER_ID=ваш_числовой_id_vk
```

Файл `.env` добавлен в `.gitignore` и не попадает в репозиторий.

## Запуск

```bash
python homework.py
```

## Тесты

```bash
pytest
```


## Линтер

```bash
flake8
```

## Структура проекта

```
homework-bot-vk-new/
├── homework.py          # основной код бота
├── exceptions.py        # собственные исключения
├── tests/               # тесты
├── .env                 # переменные окружения (не в git)
├── .gitignore
├── requirements.txt
└── README.md
```
