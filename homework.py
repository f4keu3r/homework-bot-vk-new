from http import HTTPStatus
import logging
import os
import random
import sys
import time

import requests
import vk_api
from dotenv import load_dotenv
from vk_api.exceptions import VkApiError


from exceptions import (
    APIRequestError,
    HomeworkBotError,
    HomeworkStatusError,
    VKMessageError,
)


load_dotenv()

PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
VK_TOKEN = os.getenv('VK_TOKEN')
VK_USER_ID = os.getenv('VK_USER_ID')

RETRY_PERIOD = 600
RETRY_PERIOD_IN_SECONDS = RETRY_PERIOD
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}

HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.'
}

logger = logging.getLogger(__name__)


def check_tokens():
    """Проверяет доступность обязательных переменных окружения.

    Returns:
        bool: True, если все переменные заданы, иначе False.
    """
    tokens = {
        'PRACTICUM_TOKEN': PRACTICUM_TOKEN,
        'VK_TOKEN': VK_TOKEN,
        'VK_USER_ID': VK_USER_ID,
    }
    missing = [name for name, token in tokens.items() if not token]
    for name in missing:
        logger.critical(
            f'Отсутствует обязательная переменная окружения: {name!r}'
        )
    return not missing


def send_message(vk, message):
    """Отправляет сообщение в VK пользователю VK_USER_ID.

    Args:
        vk: Экземпляр VK API для отправки сообщения.
        message: Текст сообщения.

    Raises:
        VKMessageError: Если отправка сообщения завершилась ошибкой.
    """
    try:
        vk.messages.send(
            user_id=VK_USER_ID,
            message=message,
            random_id=random.randint(0, 2**31 - 1),
        )
    except (VkApiError, requests.RequestException) as error:
        raise VKMessageError(
            f'Сбой при отправке сообщения в VK: {error}'
        ) from error

    logger.debug(f'Бот отправил сообщение {message!r}')


def get_api_answer(timestamp):
    """Делает запрос к API Практикума и возвращает ответ в виде dict.

    Args:
        timestamp: Временная метка в формате Unix time, с которой
            запрашиваются обновления статусов домашних работ.

    Returns:
        dict: Ответ API, приведённый к типам данных Python.

    Raises:
        APIRequestError: Если запрос завершился сетевой ошибкой, эндпоинт
            вернул код ответа, отличный от 200, или ответ не удалось
            привести к формату JSON.
    """
    params = {'from_date': timestamp}
    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params=params,
            timeout=30,
        )
    except requests.RequestException as error:
        raise APIRequestError(
            f'Сбой при запросе к эндпоинту {ENDPOINT}: {error}'
        ) from error

    if response.status_code != HTTPStatus.OK:
        raise APIRequestError(
            f'Эндпоинт {ENDPOINT} недоступен. '
            f'Параметры запроса: {params}. '
            f'Код ответа API: {response.status_code}. '
            f'Тело ответа: {response.text[:500]}'
        )

    try:
        return response.json()
    except ValueError as error:
        raise APIRequestError(
            f'Ответ API не удалось привести к формату JSON: {error}'
        ) from error


def check_response(response_data):
    """Проверяет ответ API и возвращает список домашних работ.

    Args:
        response_data: Ответ API, приведённый к типам данных Python.

    Returns:
        list: Список домашних работ.

    Raises:
        TypeError: Если ответ API не является словарём или значение
            ключа homeworks не является списком.
        KeyError: Если в ответе API отсутствуют обязательные ключи.
    """
    if not isinstance(response_data, dict):
        response_type = type(response_data)
        raise TypeError(
            f'Ответ API не является словарём: {response_type}'
        )

    for key in ('homeworks', 'current_date'):
        if key not in response_data:
            raise KeyError(
                f'В ответе API отсутствует ключ {key!r}'
            )

    homeworks = response_data['homeworks']
    if not isinstance(homeworks, list):
        homeworks_type = type(homeworks)
        raise TypeError(
            f'Ключ homeworks не является списком: {homeworks_type}'
        )

    if not homeworks:
        logger.debug('В ответе API отсутствуют новые статусы домашних работ')

    return homeworks


def parse_status(homework):
    """Извлекает статус домашней работы и формирует сообщение для VK.

    Args:
        homework: Элемент списка домашних работ из ответа API.

    Returns:
        str: Сообщение с вердиктом по домашней работе.

    Raises:
        HomeworkStatusError: Если элемент не является словарём, отсутствуют
            обязательные ключи или статус не описан в HOMEWORK_VERDICTS.
    """
    if not isinstance(homework, dict):
        homework_type = type(homework)
        raise HomeworkStatusError(
            f'Элемент списка homeworks должен быть словарём: '
            f'получен {homework_type}.'
        )

    for key in ('homework_name', 'status'):
        if key not in homework:
            raise HomeworkStatusError(
                f'В информации о домашней работе отсутствует ключ {key!r}'
            )

    homework_name = homework['homework_name']
    status = homework['status']

    if status not in HOMEWORK_VERDICTS:
        raise HomeworkStatusError(
            f'Неожиданный статус домашней работы: {status!r}'
        )

    verdict = HOMEWORK_VERDICTS[status]
    logger.debug(f'Статус работы {homework_name}: {status}')
    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def setup_logging():
    """Настраивает логирование с выводом в стандартный поток sys.stdout."""
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s, %(name)s, %(levelname)s, %(message)s',
        handlers=(logging.StreamHandler(sys.stdout),),
    )


def send_error_to_vk(vk, error_message, last_error_message):
    """
    Отправляет сообщение об ошибке в VK, если оно ещё не отправлялось.

    Если текст ошибки совпадает с предыдущим отправленным сообщением,
    повторная отправка не выполняется. Это защищает от спама однотипными
    ошибками в VK.

    Args:
        vk: Экземпляр VK API для отправки сообщения.
        error_message: Текст текущей ошибки.
        last_error_message: Текст предыдущей обработанной ошибки.

    Returns:
        str: Текст последней обработанной ошибки.
    """
    if error_message == last_error_message:
        return last_error_message
    try:
        send_message(vk, error_message)
    except VKMessageError as send_error:
        logger.error(
            f'Не удалось отправить сообщение об ошибке: {send_error}'
        )
    return error_message


def main():
    """Основная логика работы бота.

    Настраивает логирование, проверяет переменные окружения,
    инициализирует VK API и запускает бесконечный цикл опроса
    API Практикума с отправкой уведомлений в VK.
    """
    setup_logging()

    if not check_tokens():
        sys.exit('Программа принудительно остановлена.')

    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    timestamp = int(time.time())
    last_error_message = None

    while True:
        try:
            response_data = get_api_answer(timestamp)
            homeworks = check_response(response_data)

            for homework in homeworks:
                send_message(vk, parse_status(homework))

            timestamp = response_data.get('current_date', timestamp)
            last_error_message = None

        except HomeworkBotError as error:
            error_message = f'Сбой в работе программы: {error}'
            logger.error(error_message)
            last_error_message = send_error_to_vk(
                vk, error_message, last_error_message
            )

        except Exception as error:
            error_message = f'Непредвиденная ошибка: {error}'
            logger.exception(error_message)
            last_error_message = send_error_to_vk(
                vk, error_message, last_error_message
            )

        finally:
            time.sleep(RETRY_PERIOD_IN_SECONDS)


if __name__ == '__main__':
    main()
