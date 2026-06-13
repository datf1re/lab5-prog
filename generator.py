import csv
import random
import os

def generate_csv(filename, target_size_gb=0.1):
    """
    Генерирует CSV-файл размером > target_size_gb ГБ
    """
    streets = ["Ленина", "Пушкина", "Гагарина", "Советская", "Мира", 
               "Центральная", "Школьная", "Садовая", "Парковая", "Луговая"]
    actual_row_size = 42
    safety_margin = 1.2
    target_rows = int(target_size_gb * 1024**3 / actual_row_size * safety_margin)
    
    print(f"Целевой размер: {target_size_gb} ГБ")
    print(f"Реальный размер строки (оценка): {actual_row_size} байт")
    print(f"Нужно сгенерировать строк: ~{target_rows}")
    print(f"Ожидаемый размер: ~{target_rows * actual_row_size / (1024**3):.2f} ГБ")
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Улица", "Номер_дома", "Год_постройки", "Аварийный", "Средняя_цена_квартиры"])
        
        for i in range(target_rows):
            street = random.choice(streets)
            house_num = random.randint(1, 200)
            year = random.randint(1950, 2025)
            is_emergency = random.choice([True, False])
            avg_price = round(random.uniform(1000000.0, 15000000.0), 2)
            
            writer.writerow([street, house_num, year, is_emergency, avg_price])
            
            if i % 500000 == 0:
                print(f"Сгенерировано {i} строк...")
    
    actual_size = os.path.getsize(filename) / (1024**3)
    print(f"\nГотово! Размер файла: {actual_size:.2f} ГБ")
    print(f"Количество строк: {target_rows}")

if __name__ == "__main__":
    generate_csv("data.csv", target_size_gb=0.1)