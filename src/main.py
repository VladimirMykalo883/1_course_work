from src.services import *
from src.utils import load_transactions

#
def analyze_transactions():
    transactions = load_transactions()

    # Пример использования сервисов
    cashback = cashback_categories(2023, 5, transactions)
    investments = investment_bank('2023-05', transactions, 50)

    print(f"Рекомендуемые категории для кешбэка: {cashback}")
    print(f"Сумма в инвесткопилке: {investments['total_saved']}")