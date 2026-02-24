import requests
from bs4 import BeautifulSoup
import pandas as pd
import requests

pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', None)


def parse_table_with_links(html_content):
    soup=BeautifulSoup(html_content, 'html.parser')
    table=soup.find('table')

    if not table:
        return pd.DataFrame()

    #заголовки
    headers=[]

    header_row=table.find('tr')
    for th in header_row.find_all(['th', 'td']):
        headers.append(th.get_text(strip=True))
        if len(headers)>0:
            break

    #столбец для ссылок
    headers.append('ship_link')

    #данные
    data=[]
    for row in table.find_all('tr')[1:]:
        row_data=[]
        link_found=None

        for cell in row.find_all(['td', 'th']):
            #извлечение текста
            if len(row_data)==0:
                cell_text=cell.get_text(strip=True)
                row_data.append(cell_text)

            #поиск ссылки
            a_tags=cell.find_all('a')
            for a_tag in a_tags:
                if a_tag and a_tag.get('href') and 'vessel' in a_tag.get('href'):
                    link_found=a_tag.get('href')
                    break

        #добавление ссылки в конец строки
        row_data.append(link_found)
        data.append(row_data)
    last_column_list=pd.DataFrame(data, columns=headers).iloc[:, -1].tolist()

    return last_column_list



def get_marine_page(url):
    #данные для отправки
    payload = {
        'namer': '*',  #значение из input field
    }

    #POST запрос
    session = requests.Session()

    #получение страницы с формой
    response = session.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')

    #поиск скрытых полей формы
    form = soup.find('form')
    if form:
        for hidden in form.find_all('input', type='hidden'):
            payload[hidden.get('name')] = hidden.get('value', '')

    #отправление заполненной формы
    response = session.post(url, data=payload)

    #результат
    html_content = response.text
    #print(html_content)
    #get_tables0(html_content, 0)
    #print(parse_table_with_links(html_content))
    return html_content

#исправление
def fix_table(df):
    new_columns=df.iloc[0].tolist()
    new_data=df.iloc[1:].values.tolist()

    df_corrected=pd.DataFrame(new_data, columns=new_columns)
    return df_corrected

def get_table(vl, k):
    if k%200 == 0:
        print(f"Обработано {k}")
    tables=pd.read_html(f"https://lk.rs-class.org/regbook/{vl}", flavor='lxml')
    tables = [table.T for table in tables]
    tables=[fix_table(table) for table in tables]

    combined_table = pd.concat(tables, axis=1, ignore_index=False)
    return combined_table

regbook_link = ""
with open('regbook_link.txt', 'r') as file:
    regbook_link = file.read()

html_content = get_marine_page(regbook_link)
link_list = parse_table_with_links(html_content)
print(f"Найдено {len(link_list)} судов")
print(f"Создаются таблицы")
table_list = [get_table(link_list[i], i+1) for i in range(len(link_list))]
print(f"Создано {len(table_list)} таблиц")
print(f"Объединение")
final_table = pd.concat(table_list, ignore_index=True, sort=False)
#final_table.to_csv('files/sea_reg.csv', index=False, encoding='utf-8-sig', sep=';')
final_table.to_excel('files/sea_reg.xlsx', index=False)
