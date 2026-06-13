import ctypes
import os

dll_path = os.path.join(os.path.dirname(__file__), "external_sort.dll")
lib = ctypes.CDLL(dll_path)

lib.external_sort.argtypes = [
    ctypes.c_char_p,      # inputFile
    ctypes.c_char_p,      # outputFile
    ctypes.c_char_p,      # keyField
    ctypes.c_int,         # reverse (0=возрастание, 1=убывание)
    ctypes.POINTER(ctypes.c_double),
    ctypes.POINTER(ctypes.c_double),
    ctypes.POINTER(ctypes.c_double),
    ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_longlong)
]
lib.external_sort.restype = ctypes.c_int

def sort_file(input_file, output_file, key_field="Средняя_цена_квартиры", order="По возрастанию"):
    """
    Вызов C++ внешней сортировки через DLL
    """
    split_time = ctypes.c_double()
    merge_time = ctypes.c_double()
    total_time = ctypes.c_double()
    num_blocks = ctypes.c_int()
    rows_processed = ctypes.c_longlong()
    
    reverse = 1 if order == "По убыванию" else 0
    
    result = lib.external_sort(
        input_file.encode('utf-8'),
        output_file.encode('utf-8'),
        key_field.encode('utf-8'),
        reverse,
        ctypes.byref(split_time),
        ctypes.byref(merge_time),
        ctypes.byref(total_time),
        ctypes.byref(num_blocks),
        ctypes.byref(rows_processed)
    )
    
    if result == -2:
        raise ValueError(f"Неверный ключ сортировки: {key_field}")
    if result != 0:
        raise RuntimeError("Ошибка при выполнении внешней сортировки (C++)")
    
    return {
        "split_time": split_time.value,
        "merge_time": merge_time.value,
        "total_time": total_time.value,
        "num_blocks": num_blocks.value,
        "rows_processed": rows_processed.value,
        "key_field": key_field,
        "order": order
    }

if __name__ == "__main__":
    stats = sort_file("data.csv", "sorted_cpp_desc.txt", key_field="Средняя_цена_квартиры", order="По убыванию")
    print(f"Статистика C++: {stats}")