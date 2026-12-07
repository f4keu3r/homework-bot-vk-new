"""Собственные исключения проекта Homework Bot."""


class HomeworkBotError(Exception):
    """Базовое исключение для всех ошибок бота."""


class APIRequestError(HomeworkBotError):
    """Сбой при запросе к API Практикум Домашка."""


class HomeworkStatusError(HomeworkBotError):
    """Проблема со статусом домашней работы."""


class VKMessageError(HomeworkBotError):
    """Сбой при отправке сообщения в VK."""
