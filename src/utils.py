from  datetime import datetime
import pandas as pd
import logging
from typing import List, Dict, Any

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_time_greetings() -> str :
    """
        Возвращает приветствие в зависимости от текущего времени.

        Returns:
            str: Приветствие ('Доброе утро', 'Добрый день' и т.д.)
    """
    try:
        now = int(datetime.now().strftime('%H'))
        if 6 <= now <= 10:
            return " Доброе утро"
        elif 10 <= now <= 18:
            return " Добрый день"
        elif 18 <= now <= 22:
            return " Добрый вечер"
        else:
            return " Добрый ночи"
    except Exception as e:
        logger.error(f"Ошибка при определении приветствия: {e}")
        return "Добрый день"

def get_card_statistics(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Анализирует статистику по картам на основе данных транзакций.

    Args:
        df: DataFrame с транзакциями

    Returns:
        List[Dict]: Список словарей с информацией по каждой карте
    """
    try:
        # Фильтруем только расходные операции
        expense_df = df[df['Сумма операции'] < 0].copy()

        # Группируем по номеру карты и суммируем расходы
        card_stats = expense_df.groupby('Номер карты')['Сумма операции'].sum()

        # Преобразуем в список словарей
        result = []
        for card, amount in card_stats.items():
            result.append({
                "last_digits": str(card)[-4:],  # Последние 4 цифры карты
                "total_spend": round(abs(amount)),  # Общая сумма расходов
                                 "cashback": round(abs(amount) * 0.01, 2)  # Кешбэк (1% от суммы)
            })

        return result
    except Exception as e:
        logger.error(f"Ошибка при анализе статистики карт: {e}")
        return []


def load_transactions(filepath: str) -> pd.DataFrame:
    """
    Загружает транзакции из Excel-файла.

    Args:
        filepath: Путь к файлу с транзакциями

    Returns:
        pd.DataFrame: DataFrame с транзакциями
    """
    try:
        df = pd.read_excel(filepath)
        logger.info(f"Успешно загружено {len(df)} транзакций из {filepath}")
        return df
    except Exception as e:
        logger.error(f"Ошибка при загрузке транзакций: {e}")
        return pd.DataFrame()


# def cards(path='../data/operations.xlsx'):
#    df = pd.read_excel(path)
#    filter_df = df[df['Сумма операции']<0]
#
#    sum_number_cards = filter_df.groupby('Номер карты')['Сумма операции'].sum()
#    list_sum_numbers = sum_number_cards.to_dict()
#    result = []
#    for k, v in list_sum_numbers.items():
#        result.append({"last digits": k[1:], "total spend": v*(-1), "cashbaсk": round(v/100*(-1),2)})
#    return result
#if __name__ == '__main__':
#
#    print(get_time_greetings())
#    print(cards())

if __name__ == '__main__':
    # Пример использования функций
    print(get_time_greetings())

    try:
        transactions_df = load_transactions('../data/operations.xlsx')
        if not transactions_df.empty:
            cards_info = get_card_statistics(transactions_df)
            print(cards_info)
    except Exception as e:
        logger.error(f"Ошибка в основном блоке: {e}")
