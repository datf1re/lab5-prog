import csv
import os
import tempfile
import time
import heapq
from typing import List, Tuple

MEMORY_LIMIT_MB = 100
ROW_SIZE_ESTIMATE = 50
ROWS_PER_BLOCK = int(MEMORY_LIMIT_MB * 1024 * 1024 / ROW_SIZE_ESTIMATE)

def get_sort_key_index(key_field: str) -> int:
    headers = ["Улица", "Номер_дома", "Год_постройки", "Аварийный", "Средняя_цена_квартиры"]
    try:
        return headers.index(key_field)
    except ValueError:
        raise ValueError(f"Некорректное поле для сортировки: {key_field}")

def parse_row(row: List[str], key_index: int):
    raw_key = row[key_index]
    if key_index == 0:
        key = raw_key
    elif key_index == 1:
        key = int(raw_key)
    elif key_index == 2:
        key = int(raw_key)
    elif key_index == 3:
        key = (raw_key.lower() == "true")
    elif key_index == 4:
        key = float(raw_key)
    else:
        key = raw_key
    return (key, row)

def normalize_key_for_heap(key, reverse):
    """Преобразует ключ для использования в куче с учётом направления сортировки"""
    if reverse:
        if isinstance(key, (int, float)):
            return -key
        elif isinstance(key, str):
            # Для строк нельзя просто взять отрицание, используем кортеж
            return (key, True)  # TODO: для строк reverse не поддерживается в этой версии
    return key

def split_and_sort(input_file: str, key_field: str, temp_dir: str, reverse: bool = False):
    print(f"\n[Этап 1] Разбиение файла на блоки (память: ~{MEMORY_LIMIT_MB} МБ)")
    start_time = time.time()
    
    key_index = get_sort_key_index(key_field)
    temp_files = []
    
    with open(input_file, 'r', encoding='utf-8') as infile:
        reader = csv.reader(infile)
        header = next(reader)
        
        block = []
        block_num = 0
        
        for row in reader:
            block.append(row)
            if len(block) >= ROWS_PER_BLOCK:
                block_with_keys = [parse_row(r, key_index) for r in block]
                block_with_keys.sort(key=lambda x: x[0], reverse=reverse)
                sorted_block = [row for _, row in block_with_keys]
                
                temp_filename = os.path.join(temp_dir, f"temp_block_{block_num}.csv")
                with open(temp_filename, 'w', encoding='utf-8', newline='') as outfile:
                    writer = csv.writer(outfile)
                    writer.writerow(header)
                    writer.writerows(sorted_block)
                
                temp_files.append(temp_filename)
                block_num += 1
                block = []
                
                if block_num % 5 == 0:
                    print(f"  Создано блоков: {block_num}")
        
        if block:
            block_with_keys = [parse_row(r, key_index) for r in block]
            block_with_keys.sort(key=lambda x: x[0], reverse=reverse)
            sorted_block = [row for _, row in block_with_keys]
            temp_filename = os.path.join(temp_dir, f"temp_block_{block_num}.csv")
            with open(temp_filename, 'w', encoding='utf-8', newline='') as outfile:
                writer = csv.writer(outfile)
                writer.writerow(header)
                writer.writerows(sorted_block)
            temp_files.append(temp_filename)
            block_num += 1
    
    elapsed = time.time() - start_time
    print(f"  Создано {len(temp_files)} блоков за {elapsed:.2f} сек")
    return temp_files, header

def merge_files(temp_files: List[str], output_file: str, key_field: str, header: List[str], reverse: bool = False):
    print(f"\n[Этап 2] Слияние {len(temp_files)} блоков {'(по убыванию)' if reverse else '(по возрастанию)'}")
    start_time = time.time()
    
    key_index = get_sort_key_index(key_field)
    
    readers = []
    for fname in temp_files:
        f = open(fname, 'r', encoding='utf-8')
        reader = csv.reader(f)
        next(reader)
        readers.append((f, reader))
    
    heap = []
    for i, (f, reader) in enumerate(readers):
        try:
            row = next(reader)
            key = parse_row(row, key_index)[0]
            # Для reverse используем отрицательные значения для чисел
            if reverse and isinstance(key, (int, float)):
                key = -key
            heapq.heappush(heap, (key, i, row))
        except StopIteration:
            pass
    
    with open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        writer = csv.writer(outfile)
        writer.writerow(header)
        
        rows_written = 0
        while heap:
            key, file_idx, row = heapq.heappop(heap)
            writer.writerow(row)
            rows_written += 1
            
            f, reader = readers[file_idx]
            try:
                next_row = next(reader)
                next_key = parse_row(next_row, key_index)[0]
                if reverse and isinstance(next_key, (int, float)):
                    next_key = -next_key
                heapq.heappush(heap, (next_key, file_idx, next_row))
            except StopIteration:
                pass
            
            if rows_written % 1000000 == 0:
                print(f"  Записано строк: {rows_written // 1000000} млн")
    
    for f, _ in readers:
        f.close()
    
    elapsed = time.time() - start_time
    print(f"  Слияние завершено за {elapsed:.2f} сек, записано {rows_written} строк")
    return rows_written

def external_sort(input_file: str, output_file: str, key_field: str = "Средняя_цена_квартиры", reverse: bool = False) -> dict:
    print(f"\n{'='*50}")
    print(f"ВНЕШНЯЯ СОРТИРОВКА (Python)")
    print(f"Исходный файл: {input_file}")
    print(f"Ключ сортировки: {key_field}")
    print(f"Направление: {'По убыванию' if reverse else 'По возрастанию'}")
    print(f"{'='*50}")
    
    total_start = time.time()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Временная директория: {temp_dir}")
        
        split_start = time.time()
        temp_files, header = split_and_sort(input_file, key_field, temp_dir, reverse)
        split_time = time.time() - split_start
        
        merge_start = time.time()
        rows_written = merge_files(temp_files, output_file, key_field, header, reverse)
        merge_time = time.time() - merge_start
    
    total_time = time.time() - total_start
    
    stats = {
        "split_time": split_time,
        "merge_time": merge_time,
        "total_time": total_time,
        "num_blocks": len(temp_files),
        "rows_processed": rows_written,
        "memory_limit_mb": MEMORY_LIMIT_MB,
        "key_field": key_field,
        "reverse": reverse
    }
    
    print(f"\n{'='*50}")
    print(f"ИТОГО:")
    print(f"  Разбиение: {split_time:.2f} сек")
    print(f"  Слияние:   {merge_time:.2f} сек")
    print(f"  Общее:     {total_time:.2f} сек")
    print(f"{'='*50}")
    
    return stats

if __name__ == "__main__":
    # Тест сортировки по возрастанию
    stats = external_sort("data.csv", "sorted_py_asc.txt", key_field="Средняя_цена_квартиры", reverse=False)
    print(f"\nСтатистика (возрастание): {stats}")
    
    # Тест сортировки по убыванию
    stats = external_sort("data.csv", "sorted_py_desc.txt", key_field="Средняя_цена_квартиры", reverse=True)
    print(f"\nСтатистика (убывание): {stats}")