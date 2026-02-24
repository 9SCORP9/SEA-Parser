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