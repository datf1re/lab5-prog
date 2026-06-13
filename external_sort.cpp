#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <queue>

using namespace std;
namespace fs = std::filesystem;

// Конфигурация
const size_t MEMORY_LIMIT_MB = 100;  // 100 МБ
const size_t ROW_SIZE_ESTIMATE = 50; // байт на строку (примерно)
const size_t ROWS_PER_BLOCK = (MEMORY_LIMIT_MB * 1024 * 1024) / ROW_SIZE_ESTIMATE;

// Структура для хранения строки с ключом (для кучи при слиянии)
struct HeapItem {
    double key;           // ключ для сортировки (цена)
    string row;           // вся строка
    int fileIndex;        // индекс временного файла
    
    // Для max-heap в C++ нужно переопределить operator< (будем использовать min-heap)
    bool operator>(const HeapItem& other) const {
        return key > other.key;
    }
};

// Получение ключа (цены) из строки CSV
double extractPrice(const string& line) {
    // Формат: Улица,Номер_дома,Год_постройки,Аварийный,Средняя_цена_квартиры
    size_t lastComma = line.rfind(',');
    if (lastComma == string::npos) return 0.0;
    
    string priceStr = line.substr(lastComma + 1);
    return stod(priceStr);
}

// Сортировка блока в памяти
vector<string> sortBlock(const vector<string>& block) {
    vector<pair<double, string>> paired;
    paired.reserve(block.size());
    
    for (const auto& line : block) {
        double price = extractPrice(line);
        paired.emplace_back(price, line);
    }
    
    sort(paired.begin(), paired.end());
    
    vector<string> result;
    result.reserve(paired.size());
    for (auto& p : paired) {
        result.push_back(move(p.second));
    }
    return result;
}

// Этап 1: Разбиение файла на отсортированные блоки
vector<string> splitAndSort(const string& inputFile, const string& tempDir, string& header) {
    cout << "\n[Этап 1] Разбиение файла на блоки (память: ~" << MEMORY_LIMIT_MB << " МБ)" << endl;
    auto startTime = chrono::steady_clock::now();
    
    ifstream infile(inputFile);
    if (!infile.is_open()) {
        cerr << "Ошибка: не удалось открыть файл " << inputFile << endl;
        return {};
    }
    
    // Читаем заголовок
    getline(infile, header);
    
    vector<string> tempFiles;
    vector<string> block;
    block.reserve(ROWS_PER_BLOCK);
    int blockNum = 0;
    string line;
    
    while (getline(infile, line)) {
        block.push_back(line);
        
        if (block.size() >= ROWS_PER_BLOCK) {
            // Сортируем блок
            vector<string> sortedBlock = sortBlock(block);
            
            // Сохраняем во временный файл
            string tempFileName = tempDir + "/temp_block_" + to_string(blockNum) + ".csv";
            ofstream outfile(tempFileName);
            outfile << header << "\n";
            for (const auto& sortedLine : sortedBlock) {
                outfile << sortedLine << "\n";
            }
            outfile.close();
            
            tempFiles.push_back(tempFileName);
            blockNum++;
            block.clear();
            
            if (blockNum % 5 == 0) {
                cout << "  Создано блоков: " << blockNum << endl;
            }
        }
    }
    
    // Последний блок
    if (!block.empty()) {
        vector<string> sortedBlock = sortBlock(block);
        string tempFileName = tempDir + "/temp_block_" + to_string(blockNum) + ".csv";
        ofstream outfile(tempFileName);
        outfile << header << "\n";
        for (const auto& sortedLine : sortedBlock) {
            outfile << sortedLine << "\n";
        }
        outfile.close();
        
        tempFiles.push_back(tempFileName);
        blockNum++;
    }
    
    infile.close();
    
    auto endTime = chrono::steady_clock::now();
    double elapsed = chrono::duration<double>(endTime - startTime).count();
    cout << "  Создано " << tempFiles.size() << " блоков за " << elapsed << " сек" << endl;
    
    return tempFiles;
}

// Этап 2: Многопутевое слияние
void mergeFiles(const vector<string>& tempFiles, const string& outputFile, const string& header) {
    cout << "\n[Этап 2] Слияние " << tempFiles.size() << " блоков" << endl;
    auto startTime = chrono::steady_clock::now();
    
    // Открываем все временные файлы
    vector<ifstream> files;
    vector<bool> fileActive;
    
    for (const auto& fname : tempFiles) {
        ifstream file(fname);
        if (file.is_open()) {
            string firstLine;
            getline(file, firstLine); // пропускаем заголовок
            files.push_back(move(file));
            fileActive.push_back(true);
        } else {
            fileActive.push_back(false);
        }
    }
    
    // Минимальная куча (priority_queue с greater)
    priority_queue<HeapItem, vector<HeapItem>, greater<HeapItem>> pq;
    
    // Инициализация кучи: читаем по первой строке из каждого файла
    for (size_t i = 0; i < files.size(); i++) {
        if (!fileActive[i]) continue;
        
        string line;
        if (getline(files[i], line)) {
            double price = extractPrice(line);
            pq.push({price, line, (int)i});
        }
    }
    
    // Запись результата
    ofstream outfile(outputFile);
    outfile << header << "\n";
    
    long long rowsWritten = 0;
    while (!pq.empty()) {
        HeapItem item = pq.top();
        pq.pop();
        
        outfile << item.row << "\n";
        rowsWritten++;
        
        // Читаем следующую строку из того же файла
        if (getline(files[item.fileIndex], item.row)) {
            item.key = extractPrice(item.row);
            pq.push(item);
        }
        
        if (rowsWritten % 1000000 == 0) {
            cout << "  Записано строк: " << rowsWritten / 1000000 << " млн" << endl;
        }
    }
    
    outfile.close();
    
    // Закрываем все файлы
    for (auto& f : files) {
        if (f.is_open()) f.close();
    }
    
    auto endTime = chrono::steady_clock::now();
    double elapsed = chrono::duration<double>(endTime - startTime).count();
    cout << "  Слияние завершено за " << elapsed << " сек, записано " << rowsWritten << " строк" << endl;
}

// Главная функция внешней сортировки
void externalSort(const string& inputFile, const string& outputFile) {
    cout << "\n================================================" << endl;
    cout << "ВНЕШНЯЯ СОРТИРОВКА (C++)" << endl;
    cout << "Исходный файл: " << inputFile << endl;
    cout << "Ключ сортировки: Средняя_цена_квартиры" << endl;
    cout << "================================================" << endl;
    
    auto totalStart = chrono::steady_clock::now();
    
    // Создаём временную директорию
    string tempDir = "temp_sort_" + to_string(chrono::steady_clock::now().time_since_epoch().count());
    fs::create_directory(tempDir);
    
    string header;
    vector<string> tempFiles = splitAndSort(inputFile, tempDir, header);
    
    if (tempFiles.empty()) {
        cerr << "Ошибка: не удалось создать временные файлы" << endl;
        return;
    }
    
    mergeFiles(tempFiles, outputFile, header);
    
    // Удаляем временные файлы и директорию
    cout << "\n[Очистка] Удаление временных файлов..." << endl;
    for (const auto& fname : tempFiles) {
        fs::remove(fname);
    }
    fs::remove(tempDir);
    
    auto totalEnd = chrono::steady_clock::now();
    double totalTime = chrono::duration<double>(totalEnd - totalStart).count();
    
    cout << "\n================================================" << endl;
    cout << "ИТОГО:" << endl;
    cout << "  Общее время: " << totalTime << " сек" << endl;
    cout << "================================================" << endl;
}

int main(int argc, char* argv[]) {
    string inputFile = "data.csv";
    string outputFile = "sorted_cpp.txt";
    
    if (argc >= 2) inputFile = argv[1];
    if (argc >= 3) outputFile = argv[2];
    
    externalSort(inputFile, outputFile);
    
    return 0;
}