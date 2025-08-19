from datetime import datetime, timedelta
import pandas as pd
import logging
from typing import Dict, List, Optional
import functools
import json
import calendar

# Настройка логирования
logger = logging.getLogger(__name__)


def report_decorator(filename: Optional[str] = None):
    """
    Декоратор для сохранения результатов отчета в файл.

    Args:
        filename: Имя файла для сохранения (если None - генерируется автоматически)
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)

                # Генерация имени файла, если не указано
                report_filename = filename or f"{func.__name__}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

                # Сохранение в файл
                with open(report_filename, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

                logger.info(f"Отчет сохранен в файл: {report_filename}")
                return result
            except Exception as e:
                logger.error(f"Ошибка при сохранении отчета: {e}")
                raise

        return wrapper

    return decorator


@report_decorator()
def spending_by_category(df: pd.DataFrame, category: str, date: Optional[str] = None) -> Dict[str, List[Dict]]:
    """
    Анализ трат по категории за последние 3 месяца.

    Args:
        df: DataFrame с транзакциями
        category: Название категории для анализа
        date: Дата отсчета (если None - текущая дата)

    Returns:
        Словарь с данными по месяцам
    """
    try:
        # Преобразование и фильтрация дат
        df['Дата операции'] = pd.to_datetime(df['Дата операции'])
        end_date = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
        start_date = end_date - timedelta(days=90)

        # Фильтрация данных
        filtered = df[(df['Дата операции'] >= start_date) &
                      (df['Дата операции'] <= end_date) &
                      (df['Категория'] == category) &
                      (df['Сумма операции'] < 0)].copy()

        if filtered.empty:
            return {"error": f"Нет данных по категории '{category}' за указанный период"}

        # Группировка по месяцам
        filtered['month'] = filtered['Дата операции'].dt.to_period('M')
        monthly_stats = filtered.groupby('month')['Сумма операции'].agg(['sum', 'count'])
        monthly_stats['sum'] = monthly_stats['sum'].abs().round(2)

        # Формирование результата
        result = {
            "category": category,
            "period": {
                "start": start_date.strftime('%Y-%m-%d'),
                "end": end_date.strftime('%Y-%m-%d')
            },
            "months": [
                {
                    "month": str(month),
                    "total_spent": row['sum'],
                    "transactions_count": int(row['count'])
                }
                for month, row in monthly_stats.iterrows()
            ]
        }

        return result

    except Exception as e:
        logger.error(f"Ошибка в spending_by_category: {e}")
        return {" error": str(e)}


@report_decorator()
def spending_by_weekday(df: pd.DataFrame, date: Optional[str] = None) -> Dict[str, Dict]:
    """
    Анализ средних трат по дням недели за последние 3 месяца.

    Args:
        df: DataFrame с транзакциями
        date: Дата отсчета (если None - текущая дата)

    Returns:
        Словарь со средними тратами по дням недели
    """
    try:
        # Преобразование и фильтрация дат
        df['Дата операции'] = pd.to_datetime(df['Дата операции'])
        end_date = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
        start_date = end_date - timedelta(days=90)

        # Фильтрация данных
        filtered = df[(df['Дата операции'] >= start_date) &
                      (df['Дата операции'] <= end_date) &
                      (df['Сумма операции'] < 0)].copy()

        if filtered.empty:
            return {"error": "Нет данных о расходах за указанный период"}

        # Анализ по дням недели
        filtered['weekday'] = filtered['Дата операции'].dt.day_name()
        filtered['amount'] = filtered['Сумма операции'].abs()
        weekday_stats = filtered.groupby('weekday')['amount'].agg(['mean', 'count'])

        # Упорядочивание дней недели
        weekdays_ordered = list(calendar.day_name)
        weekday_stats = weekday_stats.reindex(weekdays_ordered)

        # Формирование результата
        result = {
            "period": {
                "start": start_date.strftime('%Y-%m-%d'),
                "end": end_date.strftime('%Y-%m-%d')
            },
            "weekdays": {
                day: {
                    "average_spent": round(stats['mean'], 2),
                    "transactions_count": int(stats['count'])
                }
                for day, stats in weekday_stats.iterrows()
                if not pd.isna(stats['mean'])
            }
        }

        return result

    except Exception as e:
        logger.error(f"Ошибка в spending_by_weekday: {e}")
        return {"error": str(e)}


@report_decorator(filename="workday_vs_weekend_report.json")
def spending_by_workday(df: pd.DataFrame, date: Optional[str] = None) -> Dict[str, Dict]:
    """
    Сравнение трат в рабочие и выходные дни за последние 3 месяца.

    Args:
        df: DataFrame с транзакциями
        date: Дата отсчета (если None - текущая дата)

    Returns:
        Словарь с сравнением трат
    """
    try:
        # Преобразование и фильтрация дат
        df['Дата операции'] = pd.to_datetime(df['Дата операции'])
        end_date = datetime.strptime(date, '%Y-%m-%d') if date else datetime.now()
        start_date = end_date - timedelta(days=90)

        # Фильтрация данных
        filtered = df[(df['Дата операции'] >= start_date) &
                      (df['Дата операции'] <= end_date) &
                      (df['Сумма операции'] < 0)].copy()

        if filtered.empty:
            return {"error": "Нет данных о расходах за указанный период"}

        # Определение типа дня (рабочий/выходной)
        filtered['is_weekend'] = filtered['Дата операции'].dt.weekday >= 5
        filtered['amount'] = filtered['Сумма операции'].abs()

        # Группировка и расчет статистик
        day_type_stats = filtered.groupby('is_weekend')['amount'].agg(['sum', 'mean', 'count'])
        day_type_stats = day_type_stats.rename(index={False: 'workdays', True: 'weekends'})

        # Формирование результата
        result = {
            "period": {
                "start": start_date.strftime('%Y-%m-%d'),
                "end": end_date.strftime('%Y-%m-%d')
            },
            "stats": {
                day_type: {
                    "total_spent": round(stats['sum'], 2),
                    "average_spent": round(stats['mean'], 2),
                    "transactions_count": int(stats['count'])
                }
                for day_type, stats in day_type_stats.iterrows()
            },
            "comparison": {
                "weekends_to_workdays_ratio": round(
                    day_type_stats.loc['weekends', 'sum'] / day_type_stats.loc['workdays', 'sum'], 2
                ) if 'workdays' in day_type_stats.index and 'weekends' in day_type_stats.index else 0
            }
        }

        return result

    except Exception as e:
        logger.error(f"Ошибка в spending_by_workday: {e}")
        return {"error": str(e)}