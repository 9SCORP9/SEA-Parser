import requests
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import re

pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', None)


def parse_table_with_links(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table')

    if not table:
        return []

    # Собираем все ссылки на суда
    ship_links = []
    
    # Ищем все строки таблицы
    for row in table.find_all('tr'):
        # Ищем ячейки
        for cell in row.find_all(['td', 'th']):
            # Ищем ссылки, содержащие 'vessel'
            a_tags = cell.find_all('a', href=True)
            for a_tag in a_tags:
                href = a_tag.get('href', '')
                if 'vessel' in href:
                    # Формируем полную ссылку
                    if not href.startswith('http'):
                        # Если ссылка относительная, добавляем базовый URL
                        base_url = "https://lk.rs-class.org/regbook/"
                        if href.startswith('/'):
                            href = href[1:]
                        full_link = base_url + href
                    else:
                        full_link = href
                    ship_links.append(full_link)
                    break
    
    # Удаляем дубликаты, сохраняя порядок
    seen = set()
    unique_links = []
    for link in ship_links:
        if link not in seen:
            seen.add(link)
            unique_links.append(link)
    
    return unique_links


def get_marine_page(url):
    # Данные для отправки
    payload = {
        'namer': '*',  # значение из input field
    }

    # POST запрос
    session = requests.Session()
    
    # Добавляем заголовки для имитации браузера
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    })

    # Получение страницы с формой
    response = session.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    # Поиск скрытых полей формы
    form = soup.find('form')
    if form:
        for hidden in form.find_all('input', type='hidden'):
            payload[hidden.get('name')] = hidden.get('value', '')

    # Отправление заполненной формы
    response = session.post(url, data=payload)

    return response.text


def fix_table(df):
    # Проверяем, что DataFrame не пустой
    if df.empty:
        return df
    
    # Если первая строка содержит заголовки
    if len(df) > 0:
        new_columns = df.iloc[0].tolist()
        new_data = df.iloc[1:].values.tolist()
        
        # Создаем новый DataFrame с правильными заголовками
        df_corrected = pd.DataFrame(new_data, columns=new_columns)
        return df_corrected
    return df


def convert_speed(value):
    """Преобразование скорости из строки с запятой в число"""
    if pd.isna(value) or value is None:
        return np.nan
    
    # Преобразуем в строку
    str_value = str(value).strip()
    
    # Если строка пустая
    if not str_value:
        return np.nan
    
    # Заменяем запятую на точку для преобразования в float
    # Также удаляем все лишние символы, оставляя цифры, точку и запятую
    str_value = re.sub(r'[^\d,.]', '', str_value)
    
    # Заменяем запятую на точку
    str_value = str_value.replace(',', '.')
    
    try:
        return float(str_value)
    except (ValueError, TypeError):
        return np.nan


def convert_columns_types(df):
    """Преобразование типов данных в DataFrame"""
    
    # Словарь соответствия названий столбцов и типов
    column_types = {
        'Регистровый номер': 'reg_num',
        'Название судна': 'str',
        'Номер ИМО': 'str',
        'Бывшее название': 'str',
        'Строительный номер': 'str',
        'Скорость': 'speed'  
    }
    
    for col in df.columns:
        # Ищем соответствие в названии столбца (регистронезависимо)
        for key_col, col_type in column_types.items():
            if key_col.lower() in col.lower():
                if col_type == 'str':
                    df[col] = df[col].astype(str)
                    df[col] = df[col].replace('nan', '')
                    df[col] = df[col].replace('None', '')
                elif col_type == 'reg_num':
                    # Преобразуем в строку и добавляем префикс
                    df[col] = df[col].astype(str)
                    df[col] = df[col].replace('nan', '')
                    df[col] = df[col].replace('None', '')
                    # Добавляем префикс, если значение не пустое
                    df[col] = df[col].apply(lambda x: f"RNum {x}" if x is not None else x)
                elif col_type == 'speed':
                    df[col] = df[col].apply(convert_speed)
                break
    
    return df


def get_table(link, k):
    if k % 200 == 0:
        print(f"Обработано {k}")
    
    try:
        tables = pd.read_html(link, flavor='lxml')
        
        # Транспонируем каждую таблицу
        tables = [table.T for table in tables if not table.empty]
        
        # Исправляем каждую таблицу
        tables = [fix_table(table) for table in tables if not table.empty]
        
        if not tables:
            print(f"Предупреждение: не удалось получить данные для ссылки {link}")
            return pd.DataFrame()
        
        # Объединяем все таблицы
        combined_table = pd.concat(tables, axis=1, ignore_index=False)
        
        # Преобразуем типы данных
        combined_table = convert_columns_types(combined_table)
        
        return combined_table
        
    except Exception as e:
        print(f"Ошибка при обработке {link}: {e}")
        return pd.DataFrame()


# Основной код
print("Чтение ссылки из файла...")
with open('regbook_link.txt', 'r') as file:
    regbook_link = file.read().strip()

print("Получение страницы...")
html_content = get_marine_page(regbook_link)

print("Парсинг ссылок на суда...")
link_list = parse_table_with_links(html_content)
print(f"Найдено {len(link_list)} судов")

print("Создание таблиц...")
table_list = []

for i, link in enumerate(link_list, 1):
    table = get_table(link, i)
    if not table.empty:
        table_list.append(table)
    
    # Небольшая задержка, чтобы не нагружать сервер
    if i % 10 == 0:
        import time
        time.sleep(1)

print(f"Создано {len(table_list)} таблиц")

if table_list:
    print("Объединение таблиц...")
    final_table = pd.concat(table_list, ignore_index=True, sort=False)
    
    print(f"Итоговая таблица: {final_table.shape[0]} строк, {final_table.shape[1]} столбцов")
    
    # Сохраняем в файлы
    print("Сохранение результатов...")
    
    # В CSV сохраняем с разделителем ';' и правильной кодировкой
    #final_table.to_csv('files/sea_reg.csv', index=False, encoding='utf-8-sig', sep=';')
    
    # В Excel сохраняем с правильными типами данных
    with pd.ExcelWriter('files/sea_reg.xlsx', engine='openpyxl') as writer:
        final_table.to_excel(writer, index=False, sheet_name='Суда')
    
    print("Готово!")
    
    # Вывод информации о типах данных
    print("\nТипы данных в итоговой таблице:")
    for col in final_table.columns:
        if 'Скорость' in col:
            print(f"{col}: {final_table[col].dtype} (числовой с ',')")
        elif any(key in col for key in ['Регистровый', 'Название', 'ИМО', 'Бывшее', 'Строительный']):
            print(f"{col}: {final_table[col].dtype} (строчный)")
else:
    print("Не удалось создать ни одной таблицы!")