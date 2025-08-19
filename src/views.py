from datetime import datetime
import pandas as pd
import logging
import json
from typing import Dict, Any, Optional, List
from src.utils import get_time_greetings, get_card_statistics, load_transactions

# Настройка логирования
logger = logging.getLogger(__name__)


def home_page(date_time: str) -> Dict[str, Any]:
    """
    Формирует JSON-ответ для главной страницы.

    Args:
        date_time: Дата и время в формате 'YYYY-MM-DD HH:MM:SS'

    Returns:
        Dict: JSON-ответ с данными для главной страницы
    """
    try:
        # Валидация даты
        datetime.strptime(date_time, '%Y-%m-%d %H:%M:%S')

        # Загрузка данных
        df = load_transactions('../data/operations.xlsx')
        if df.empty:
            raise ValueError("Не удалось загрузить данные транзакций")

        # Фильтрация данных по текущему месяцу
        current_date = datetime.strptime(date_time, '%Y-%m-%d %H:%M:%S')
        start_of_month = current_date.replace(day=1)
        filtered_df = df[pd.to_datetime(df['Дата операции']) >= start_of_month]

        # Формирование ответа
        response = {
            "greeting": get_time_greetings(),
            "cards": get_card_statistics(filtered_df),
            "top_transactions": get_top_transactions(filtered_df),
            "currency_rates": get_currency_rates(),
            "stock_prices": get_stock_prices()
        }

        logger.info(f"Успешно сформирован ответ для главной страницы на {date_time}")
        return response

    except ValueError as e:
        logger.error(f"Ошибка валидации даты: {e}")
        return {"error": "Неверный формат даты"}
    except Exception as e:
        logger.error(f"Ошибка при формировании главной страницы: {e}")
        return {"error": str(e)}


def events_page(df: pd.DataFrame, date_range: str = 'M') -> Dict[str, Any]:
    """
    Формирует JSON-ответ для страницы событий.

    Args:
        df: DataFrame с транзакциями
        date_range: Диапазон данных ('W' - неделя, 'M' - месяц, 'Y' - год, 'ALL' - все)

    Returns:
        Dict: JSON-ответ с данными для страницы событий
    """
    try:
        # Фильтрация данных по выбранному диапазону
        filtered_df = filter_by_date_range(df, date_range)

        # Расчет расходов
        expenses = {
            "total_amount": round(filtered_df[filtered_df['Сумма операции'] < 0]['Сумма операции'].abs().sum()),
            "main": get_top_categories(filtered_df, 'expenses'),
            "transfers_and_cash": get_transfers_and_cash(filtered_df)
        }

        # Расчет поступлений
        income = {
            "total_amount": round(filtered_df[filtered_df['Сумма операции'] > 0]['Сумма операции'].sum()),
            "main": get_top_categories(filtered_df, 'income')
        }

        response = {
            "expenses": expenses,
            "income": income,
            "currency_rates": get_currency_rates(),
            "stock_prices": get_stock_prices()
        }

        logger.info(f"Успешно сформирован ответ для страницы событий (диапазон: {date_range})")
        return response

    except Exception as e:
        logger.error(f"Ошибка при формировании страницы событий: {e}")
        return {"error": str(e)}


# Вспомогательные функции
def get_top_transactions(df: pd.DataFrame, limit: int = 5) -> List[Dict[str, Any]]:
    """Возвращает топ-N транзакций по сумме платежа."""
    top_df = df.nlargest(limit, 'Сумма операции')
    return top_df[['Дата операции', 'Сумма операции', 'Категория', 'Описание']].to_dict('records')


def filter_by_date_range(df: pd.DataFrame, date_range: str) -> pd.DataFrame:
    """Фильтрует транзакции по выбранному диапазону дат."""
    df['Дата операции'] = pd.to_datetime(df['Дата операции'])
    last_date = df['Дата операции'].max()

    if date_range == 'W':
        start_date = last_date - pd.Timedelta(days=7)
    elif date_range == 'M':
        start_date = last_date.replace(day=1)
    elif date_range == 'Y':
        start_date = last_date.replace(month=1, day=1)
    else:  # 'ALL'
        return df

    return df[df['Дата операции'] >= start_date]


def get_top_categories(df: pd.DataFrame, transaction_type: str) -> List[Dict[str, Any]]:
    """Возвращает топ-категории по расходам/доходам."""
    filtered = df[df['Сумма операции'] < 0] if transaction_type == 'expenses' else df[df['Сумма операции'] > 0]

    category_stats = filtered.groupby('Категория')['Сумма операции'].sum().abs().sort_values(ascending=False)

    # Берем топ-6 категорий, остальные объединяем в "Остальное"
    top_categories = category_stats.head(6)
    if len(category_stats) > 6:
        other_amount = category_stats[6:].sum()
        top_categories['Остальное'] = other_amount

    return [{"category": k, "amount": round(v)} for k, v in top_categories.items()]


def get_transfers_and_cash(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Возвращает данные по переводам и наличным."""
    transfers = df[df['Категория'] == 'Переводы']['Сумма операции'].abs().sum()
    cash = df[df['Категория'] == 'Наличные']['Сумма операции'].abs().sum()

    result = []
    if transfers > 0:
        result.append({"category": "Переводы", "amount": round(transfers)})
    if cash > 0:
        result.append({"category": "Наличные", "amount": round(cash)})

    return sorted(result, key=lambda x: x['amount'], reverse=True)


def get_currency_rates() -> List[Dict[str, Any]]:
    """Получает текущие курсы валют (заглушка для примера)."""
    # В реальной реализации здесь должен быть запрос к API
    return [
        {"currency": "USD", "rate": 73.21},
        {"currency": "EUR", "rate": 87.08}
    ]


def get_stock_prices() -> List[Dict[str, Any]]:
    """Получает текущие цены акций (заглушка для примера)."""
    # В реальной реализации здесь должен быть запрос к API
    return [
        {"stock": "AAPL", "price": 150.12},
        {"stock": "AMZN", "price": 3173.18},
        {"stock": "GOOGL", "price": 2742.39}
    ]
