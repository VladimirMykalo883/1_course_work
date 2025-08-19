import re
from datetime import datetime
from typing import List, Dict, Any, Optional
import pandas as pd
import logging
import json
from functools import wraps

# Настройка логирования
logger = logging.getLogger(__name__)


def log_service(func):
    """Декоратор для логирования вызовов сервисов."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        logger.info(f"Вызов сервиса {func.__name__} с параметрами: {args}, {kwargs}")
        try:
            result = func(*args, **kwargs)
            logger.info(f"Сервис {func.__name__} выполнен успешно")
            return result
        except Exception as e:
            logger.error(f"Ошибка в сервисе {func.__name__}: {e}")
            return {"error": str(e)}

    return wrapper


@log_service
def cashback_categories(year: int, month: int, transactions: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Анализирует выгодные категории для повышенного кешбэка.

    Args:
        year: Год для анализа
        month: Месяц для анализа
        transactions: Список транзакций

    Returns:
        Словарь {категория: сумма кешбэка}
    """
    try:
        df = pd.DataFrame(transactions)
        df['Дата операции'] = pd.to_datetime(df['Дата операции'])

        # Фильтрация по году и месяцу
        filtered = df[(df['Дата операции'].dt.year == year) &
                      (df['Дата операции'].dt.month == month) &
                      (df['Сумма операции'] < 0)].copy()

        if filtered.empty:
            return {}

        # Расчет потенциального кешбэка (1% от суммы)
        filtered['cashback'] = filtered['Сумма операции'].abs() * 0.01
        result = filtered.groupby('Категория')['cashback'].sum().round(2).to_dict()

        return dict(sorted(result.items(), key=lambda item: item[1], reverse=True))

    except Exception as e:
        logger.error(f"Ошибка в cashback_categories: {e}")
        raise


@log_service
def investment_bank(month: str, transactions: List[Dict[str, Any]], round_limit: int = 10) -> Dict[str, Any]:
    """
    Рассчитывает сумму для инвесткопилки через округление трат.

    Args:
        month: Месяц в формате 'YYYY-MM'
        transactions: Список транзакций
        round_limit: Шаг округления (10, 50 или 100)

    Returns:
        Словарь с результатами расчета
    """
    try:
        if round_limit not in {10, 50, 100}:
            raise ValueError("Недопустимый шаг округления (допустимо: 10, 50, 100)")

        year, month = map(int, month.split('-'))
        df = pd.DataFrame(transactions)
        df['Дата операции'] = pd.to_datetime(df['Дата операции'])

        # Фильтрация по месяцу и расходам
        filtered = df[(df['Дата операции'].dt.year == year) &
                      (df['Дата операции'].dt.month == month) &
                      (df['Сумма операции'] < 0)].copy()

        if filtered.empty:
            return {"total_saved": 0, "transactions": []}

        # Расчет округления
        filtered['rounded'] = filtered['Сумма операции'].abs().apply(
            lambda x: round(x / round_limit) * round_limit
        )
        filtered['saved'] = filtered['rounded'] - filtered['Сумма операции'].abs()

        total_saved = filtered['saved'].sum()
        top_transactions = filtered.nlargest(5, 'saved')[
            ['Дата операции', 'Сумма операции', 'Категория', 'saved']
        ].rename(columns={'saved': 'Отложено'})

        return {
            "total_saved": round(total_saved, 2),
            "round_limit": round_limit,
            "top_transactions": top_transactions.to_dict('records')
        }

    except Exception as e:
        logger.error(f"Ошибка в investment_bank: {e}")
        raise


@log_service
def simple_search(query: str, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Простой поиск транзакций по запросу.

    Args:
        query: Строка для поиска
        transactions: Список транзакций

    Returns:
        Список найденных транзакций
    """
    try:
        df = pd.DataFrame(transactions)
        query = query.lower()

        # Поиск в описании и категории
        mask = (df['Описание'].str.lower().str.contains(query)) | \
               (df['Категория'].str.lower().str.contains(query))

        return df[mask].to_dict('records')

    except Exception as e:
        logger.error(f"Ошибка в simple_search: {e}")
        raise


@log_service
def phone_transactions(transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Поиск транзакций с телефонными номерами в описании.

    Args:
        transactions: Список транзакций

    Returns:
        Список транзакций с телефонными номерами
    """
    try:
        phone_regex = re.compile(r'(\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}')
        df = pd.DataFrame(transactions)

        # Поиск номеров в описании
        mask = df['Описание'].apply(lambda x: bool(phone_regex.search(str(x))))
        return df[mask].to_dict('records')

    except Exception as e:
        logger.error(f"Ошибка в phone_transactions: {e}")
        raise


@log_service
def person_transfers(transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Поиск переводов физическим лицам.

    Args:
        transactions: Список транзакций

    Returns:
        Список переводов физ. лицам
    """
    try:
        person_regex = re.compile(r'[А-Я][а-я]+\s[А-Я]\.')
        df = pd.DataFrame(transactions)

        # Фильтрация по категории и шаблону имени
        mask = (df['Категория'] == 'Переводы') & \
               df['Описание'].apply(lambda x: bool(person_regex.search(str(x))))

        return df[mask].to_dict('records')

    except Exception as e:
        logger.error(f"Ошибка в person_transfers: {e}")
        raise
