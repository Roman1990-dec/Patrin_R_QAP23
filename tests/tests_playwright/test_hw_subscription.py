import pytest
from playwright.sync_api import Page, expect


@pytest.fixture(scope="function")
def page(page: Page) -> Page:
    page.goto("http://localhost:3000/automation-lab/subscription")
    page.wait_for_selector("text=StreamVibe", timeout=5000)
    return page


# 1. Проверка открытия формы и главных элементов
#Проверка заголовка
def test_streamvibe_header_visible(page: Page) -> None:
    expect(page.locator("text=StreamVibe").first).to_be_visible()

# Есть кнопки выбора периода подписки и текст на них верный
@pytest.mark.parametrize("test_id, expected_text",
        [
            ("period-1", "1 месяц"),
            ("period-3", "3 месяца"),
            ("period-12", "12 месяцев"),
        ],
    )
def test_period_button_visible(page: Page, test_id: str, expected_text: str) -> None:
        button = page.get_by_test_id(test_id)
        expect(button).to_be_visible()
        expect(button.locator(".period-name")).to_have_text(expected_text)

@pytest.mark.parametrize("test_id, expected_text", [
    ("tariff-basic", "Базовый"),
    ("tariff-premium", "Премиум"),
    ("tariff-family", "Семейный"),
])
def test_tariff_card_visible(page: Page, test_id: str, expected_text: str) -> None:
    tariff_card = page.get_by_test_id(test_id)
    expect(tariff_card).to_be_visible()
    expect(tariff_card.locator(".tariff-name")).to_have_text(expected_text)

# Проверка формы ввода карты (поле для номера)
def test_card_number_field_visible(page: Page) -> None:
        expect(page.locator("[data-testid='card-number']")).to_be_visible()

# Проверка кнопки подключения=оплаты
def test_pay_button_visible(page: Page) -> None:
    expect(page.locator("[data-testid='pay-button'] span.pay-btn-text:has-text('Подключить за')")).to_be_visible()

# 2. Проверка валидных промокодов

@pytest.mark.parametrize(
    "promocode, expected_message",
    [
        ("Always", "Промокод применён: Скидка 15% для для всех тарифов"),
        ("BASIC199", "Промокод применён: Специальная цена 199₷/мес на Базовый тариф"),
    ],
)
def test_valid_promocode(page: Page, promocode: str, expected_message: str) -> None:
    # Выбираем тариф "Базовый" и период "3 месяца"
    page.get_by_test_id("tariff-basic").click()
    page.get_by_test_id("period-3").click()

    # Находим поле промокода
    promo_input = page.get_by_test_id("promo-input")
    promo_input.fill(promocode)
    # Кнопка "Применить"
    apply_btn = page.get_by_test_id("promo-apply-btn")
    apply_btn.click()

    # Проверяем успех: появились разные сообщения для промокодов
    success_msg = page.get_by_test_id("promo-message")
    expect(success_msg).to_be_visible(timeout=3000)
    expect(success_msg).to_have_text(expected_message)


# 3. Проверка НЕ валидных промокодов (параметризация)


@pytest.mark.parametrize(
    "promocode, expected_message",
    [
        ("BASIC199", "Промокод только для: Базовый"),
        ("WELCOME10", "Промокод истек 31.12.2024"),
    ],
)
def test_invalid_promocode(page: Page, promocode: str, expected_message: str) -> None:
    # Выбираем тариф "Премиум" и период "3 месяца"
    page.get_by_test_id("tariff-premium").click()
    page.get_by_test_id("period-3").click()

    # Находим поле промокода
    promo_input = page.get_by_test_id("promo-input")
    promo_input.fill(promocode)
    # Кнопка "Применить"
    apply_btn = page.get_by_test_id("promo-apply-btn")
    apply_btn.click()

    # Проверяем успех: появились разные сообщения для промокодов
    success_msg = page.get_by_test_id("promo-message")
    expect(success_msg).to_be_visible(timeout=3000)
    expect(success_msg).to_have_text(expected_message)


# 4. Проверка формы Тестовые карты для оплаты (5 кейсов - приоритет и критичность)

test_cards_data = [
    {
        "name": "Успешная оплата",
        "card_number": "4242424242424242",
        "expiry": "12/30",
        "cvv": "123",
        "expected": "success",
        "priority": "P0",
        "critical": True,
    },
    {
        "name": "Недостаточно средств",
        "card_number": "4000000000009995",
        "expiry": "12/30",
        "cvv": "123",
        "expected": "insufficient_funds",
        "priority": "P1",
        "critical": False,
    },
    {
        "name": "Отказ в оплате",
        "card_number": "4000000000000002",
        "expiry": "12/30",
        "cvv": "123",
        "expected": "declined",
        "priority": "P1",
        "critical": False,
    },
    {
        "name": "Истекший срок карты",
        "card_number": "4000000000000069",
        "expiry": "12/20",
        "cvv": "123",
        "expected": "expired",
        "priority": "P1",
        "critical": False,
    },
    {
        "name": "Ошибка проверки CVV",
        "card_number": "4000000000000119",
        "expiry": "12/30",
        "cvv": "999",
        "expected": "cvv_error",
        "priority": "P2",
        "critical": False,
    },
]


@pytest.mark.parametrize("card_case", test_cards_data, ids=lambda x: x["name"])
def test_payment_with_test_cards(page: Page, card_case):
    page.get_by_test_id("tariff-premium").click()
    page.get_by_test_id("period-3").click()

    page.get_by_test_id("card-number").fill(card_case["card_number"])
    page.get_by_test_id("card-expiry").fill(card_case["expiry"])
    page.get_by_test_id("card-cvv").fill(card_case["cvv"])

    expected = card_case["expected"]

    # Отдельный случай: истек срок действия карты > Кнопка оплаты неактивна, оплата невозможна
    if expected == "expired":
        pay_button = page.get_by_test_id("pay-button")
        expect(pay_button).to_be_disabled(timeout=3000)
        print(
            f"\n[Тест: {card_case['name']}] Приоритет: {card_case['priority']}, Критичность: {card_case['critical']}"
        )
        return
    # Для остальных кейсов > Кнопка оплаты будет доступна
    pay_button = page.get_by_test_id("pay-button")
    expect(pay_button).to_be_enabled(timeout=5000)
    pay_button.click()

    # Проверяем оставшиеся случаи
    if expected == "success":
        success_title = page.locator("text=Успешно!")
        expect(success_title).to_be_visible(timeout=5000)
        ok_button = page.locator("button:has-text('Отлично!')")
        expect(ok_button).to_be_visible()
    elif expected == "insufficient_funds":
        error = page.get_by_test_id("card-errors")
        expect(error).to_be_visible()
        expect(error).to_have_text("Недостаточно средств на карте")
    elif expected == "declined":
        error = page.get_by_test_id("card-errors")
        expect(error).to_be_visible()
        expect(error).to_have_text("Карта отклонена. Попробуйте другую карту")
    elif expected == "cvv_error":
        error = page.get_by_test_id("card-errors")
        expect(error).to_be_visible()
        expect(error).to_have_text("Ошибка обработки платежа. Попробуйте позже")
    else:
        pytest.fail(f"Неизвестный ожидаемый результат: {expected}")

    print(
        f"\n[Тест: {card_case['name']}] Приоритет: {card_case['priority']}, Критичность: {card_case['critical']}"
    )
