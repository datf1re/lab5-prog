import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from external_sort import external_sort as py_external_sort

def sort_file(input_file, output_file, key_field="Средняя_цена_квартиры", order="По возрастанию"):
    """
    Вызов Python-версии внешней сортировки
    
    Параметры:
        input_file: путь к входному CSV файлу
        output_file: путь к выходному файлу
        key_field: поле для сортировки
        order: порядок сортировки ("По возрастанию" или "По убыванию")
    """
    reverse = (order == "По убыванию")
    
    print(f"\n[Python бэкенд] Сортировка по ключу: {key_field}, порядок: {order}")
    
    # Вызываем основную функцию сортировки с параметром reverse
    stats = py_external_sort(input_file, output_file, key_field, reverse)
    
    # Добавляем информацию о порядке сортировки
    stats["order"] = order
    
    return stats