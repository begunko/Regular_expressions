import pandas as pd
import re


# Функция для нормализации ФИО
def normalize_name(name):
    if pd.isna(name):
        return "", "", ""
    parts = name.split()
    if len(parts) >= 3:
        return parts[0], parts[1], parts[2]
    elif len(parts) == 2:
        return parts[0], parts[1], ""
    else:
        return parts[0], "", ""


# Функция для приведения телефона к единому виду
def normalize_phone(phone):
    if pd.isna(phone):
        return ""

    # Удаляем все нечисловые символы
    cleaned = re.sub(r"\D", "", str(phone))

    # Заменяем 8 на 7 если номер начинается с 8
    if cleaned.startswith("8"):
        cleaned = "7" + cleaned[1:]

    # Добавляем 7 если его нет
    if len(cleaned) == 10:
        cleaned = "7" + cleaned

    # Проверяем длину
    if len(cleaned) != 11:
        return ""

    return cleaned


# Функция для форматирования телефона
def format_phone(phone):
    if pd.isna(phone):
        return ""

    # Регулярное выражение для поиска основного номера и добавочного
    pattern = re.compile(r"(\d{10,11})(?:\D*(?:ext|доб)\.?\s*(\d+))?")
    match = pattern.search(str(phone))

    if match:
        main_number = match.group(1)
        extension = match.group(2) if match.group(2) else None

        # Гарантируем, что номер начинается с 7
        if main_number.startswith("8"):
            main_number = "7" + main_number[1:]
        elif not main_number.startswith("7"):
            main_number = "7" + main_number

        # Форматируем основной номер
        formatted = f"+7({main_number[1:4]}){main_number[4:7]}-{main_number[7:9]}-{main_number[9:]}"

        # Добавляем добавочный номер если есть
        if extension:
            return f"{formatted} доб.{extension}"
        return formatted

    # Если не удалось найти номер, форматируем его вручную
    cleaned = re.sub(r"\D", "", str(phone))
    if cleaned.startswith("8"):
        cleaned = "7" + cleaned[1:]
    elif len(cleaned) == 10:
        cleaned = "7" + cleaned

    if len(cleaned) == 11:
        return f"+7({cleaned[1:4]}){cleaned[4:7]}-{cleaned[7:9]}-{cleaned[9:]}"

    return phone


# Основная обработка
try:
    # Читаем файл с ansi кодировкой
    df = pd.read_csv("phonebook_raw.csv", sep=";", encoding="ansi")

    # Создаем временный столбец для нормализации телефонов
    df["normalized_phone"] = df["phone"].apply(normalize_phone)

    # Объединяем все части имени в одну строку
    df["full_name"] = (
        df["lastname"].astype(str)
        + " "
        + df["firstname"].astype(str)
        + " "
        + df["surname"].astype(str)
    )

    # Нормализуем ФИО
    df[["lastname", "firstname", "surname"]] = df["full_name"].apply(
        lambda x: pd.Series(normalize_name(x))
    )

    # Форматируем телефоны
    df["phone"] = df["phone"].apply(format_phone)

    # Дополнительная проверка форматирования телефонов
    df["phone"] = df["phone"].apply(
        lambda x: (
            x.replace("8(", "+7(") if isinstance(x, str) and x.startswith("8(") else x
        )
    )

    # Очищаем данные перед удалением дубликатов
    df.dropna(subset=["email", "phone"], inplace=True)

    # Удаляем дубликаты по email и нормализованному телефону
    df.drop_duplicates(subset=["email", "normalized_phone"], keep="first", inplace=True)

    # Удаляем временный столбец
    df.drop(columns=["normalized_phone"], inplace=True)

    # Дополнительная очистка форматирования
    df["phone"] = df["phone"].apply(
        lambda x: re.sub(r"^8\(", "+7(", x) if isinstance(x, str) else x
    )

    # Была проблема с nan, поэтому добавил явное преобразование каждого столбца с заменой nan
    df = df.apply(lambda col: col.astype(str).replace("nan", ""))

    # Сохраняем результат с ansi кодировкой
    df.to_csv("phonebook.csv", index=False, sep=";", encoding="ansi")

    print("Обработка завершена успешно")

except Exception as e:
    print(f"Произошла ошибка: {e}")
