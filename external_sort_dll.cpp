#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <queue>

#ifdef _WIN32
#include <direct.h>
#define mkdir(dir) _mkdir(dir)
#else
#include <sys/stat.h>
#endif

using namespace std;

const size_t MEMORY_LIMIT_MB = 100;
const size_t ROWS_PER_BLOCK = (MEMORY_LIMIT_MB * 1024 * 1024) / 50;

int getKeyIndex(const string& keyField) {
    if (keyField == "Улица") return 0;
    if (keyField == "Номер_дома") return 1;
    if (keyField == "Год_постройки") return 2;
    if (keyField == "Аварийный") return 3;
    if (keyField == "Средняя_цена_квартиры") return 4;
    return -1;
}

string getField(const string& line, int index) {
    vector<string> parts;
    stringstream ss(line);
    string part;
    while (getline(ss, part, ',')) parts.push_back(part);
    return (index >= 0 && index < (int)parts.size()) ? parts[index] : "";
}

double getKeyAsDouble(const string& line, int keyIndex) {
    string field = getField(line, keyIndex);
    if (field.empty()) return 0.0;
    if (keyIndex == 3) return (field == "True" || field == "true") ? 1.0 : 0.0;
    return stod(field);
}

string createTempDir() {
    string tempDir = "temp_sort_" + to_string(chrono::steady_clock::now().time_since_epoch().count());
#ifdef _WIN32
    _mkdir(tempDir.c_str());
#else
    mkdir(tempDir.c_str(), 0777);
#endif
    return tempDir;
}

void deleteTempDir(const string& tempDir) {
#ifdef _WIN32
    system(("rmdir /s /q " + tempDir).c_str());
#else
    system(("rm -rf " + tempDir).c_str());
#endif
}

// Структура для кучи
struct HeapItem {
    double keyNum;
    string keyStr;
    bool isNumeric;
    int fileIndex;
    string row;
};

// Компаратор для min-heap (по возрастанию)
struct CompareMin {
    bool operator()(const HeapItem& a, const HeapItem& b) {
        if (a.isNumeric && b.isNumeric) return a.keyNum > b.keyNum;
        if (!a.isNumeric && !b.isNumeric) return a.keyStr > b.keyStr;
        return a.isNumeric > b.isNumeric;
    }
};

// Компаратор для max-heap (по убыванию)
struct CompareMax {
    bool operator()(const HeapItem& a, const HeapItem& b) {
        if (a.isNumeric && b.isNumeric) return a.keyNum < b.keyNum;
        if (!a.isNumeric && !b.isNumeric) return a.keyStr < b.keyStr;
        return a.isNumeric < b.isNumeric;
    }
};

vector<string> splitAndSort(const string& inputFile, const string& tempDir, 
                            string& header, int keyIndex, bool descending,
                            double& splitTime) {
    auto splitStart = chrono::steady_clock::now();
    
    ifstream infile(inputFile);
    if (!infile.is_open()) return {};
    
    getline(infile, header);
    vector<string> tempFiles;
    vector<string> block;
    int blockNum = 0;
    string line;
    bool isNumeric = (keyIndex != 0);
    
    while (getline(infile, line)) {
        block.push_back(line);
        if (block.size() >= ROWS_PER_BLOCK) {
            if (isNumeric) {
                vector<pair<double, string>> items;
                for (const auto& r : block) items.push_back({getKeyAsDouble(r, keyIndex), r});
                sort(items.begin(), items.end());
                if (descending) reverse(items.begin(), items.end());
                
                string tempFile = tempDir + "/block_" + to_string(blockNum) + ".csv";
                ofstream out(tempFile);
                out << header << "\n";
                for (const auto& item : items) out << item.second << "\n";
                tempFiles.push_back(tempFile);
            } else {
                vector<pair<string, string>> items;
                for (const auto& r : block) items.push_back({getField(r, keyIndex), r});
                sort(items.begin(), items.end());
                if (descending) reverse(items.begin(), items.end());
                
                string tempFile = tempDir + "/block_" + to_string(blockNum) + ".csv";
                ofstream out(tempFile);
                out << header << "\n";
                for (const auto& item : items) out << item.second << "\n";
                tempFiles.push_back(tempFile);
            }
            blockNum++;
            block.clear();
        }
    }
    
    if (!block.empty()) {
        if (isNumeric) {
            vector<pair<double, string>> items;
            for (const auto& r : block) items.push_back({getKeyAsDouble(r, keyIndex), r});
            sort(items.begin(), items.end());
            if (descending) reverse(items.begin(), items.end());
            
            string tempFile = tempDir + "/block_" + to_string(blockNum) + ".csv";
            ofstream out(tempFile);
            out << header << "\n";
            for (const auto& item : items) out << item.second << "\n";
            tempFiles.push_back(tempFile);
        } else {
            vector<pair<string, string>> items;
            for (const auto& r : block) items.push_back({getField(r, keyIndex), r});
            sort(items.begin(), items.end());
            if (descending) reverse(items.begin(), items.end());
            
            string tempFile = tempDir + "/block_" + to_string(blockNum) + ".csv";
            ofstream out(tempFile);
            out << header << "\n";
            for (const auto& item : items) out << item.second << "\n";
            tempFiles.push_back(tempFile);
        }
    }
    
    infile.close();
    
    auto splitEnd = chrono::steady_clock::now();
    splitTime = chrono::duration<double>(splitEnd - splitStart).count();
    
    return tempFiles;
}

long long mergeFiles(const vector<string>& tempFiles, const string& outputFile,
                     const string& header, int keyIndex, bool descending,
                     double& mergeTime) {
    auto mergeStart = chrono::steady_clock::now();
    
    // Открываем все файлы
    vector<ifstream> files;
    for (const auto& fname : tempFiles) {
        ifstream f(fname);
        if (f.is_open()) {
            string firstLine;
            getline(f, firstLine); // пропускаем заголовок
            files.push_back(move(f));
        }
    }
    
    bool isNumeric = (keyIndex != 0);
    
    // Выбираем тип кучи в зависимости от направления
    if (descending) {
        // Max-heap (по убыванию)
        priority_queue<HeapItem, vector<HeapItem>, CompareMax> pq;
        
        // Инициализация кучи
        for (size_t i = 0; i < files.size(); i++) {
            string line;
            if (getline(files[i], line)) {
                HeapItem item;
                item.fileIndex = i;
                item.row = line;
                item.isNumeric = isNumeric;
                if (isNumeric) {
                    item.keyNum = getKeyAsDouble(line, keyIndex);
                } else {
                    item.keyStr = getField(line, keyIndex);
                }
                pq.push(item);
            }
        }
        
        ofstream out(outputFile);
        out << header << "\n";
        long long rows = 0;
        
        while (!pq.empty()) {
            HeapItem item = pq.top();
            pq.pop();
            out << item.row << "\n";
            rows++;
            
            string nextLine;
            if (getline(files[item.fileIndex], nextLine)) {
                HeapItem nextItem;
                nextItem.fileIndex = item.fileIndex;
                nextItem.row = nextLine;
                nextItem.isNumeric = isNumeric;
                if (isNumeric) {
                    nextItem.keyNum = getKeyAsDouble(nextLine, keyIndex);
                } else {
                    nextItem.keyStr = getField(nextLine, keyIndex);
                }
                pq.push(nextItem);
            }
        }
        out.close();
        
        auto mergeEnd = chrono::steady_clock::now();
        mergeTime = chrono::duration<double>(mergeEnd - mergeStart).count();
        return rows;
        
    } else {
        // Min-heap (по возрастанию)
        priority_queue<HeapItem, vector<HeapItem>, CompareMin> pq;
        
        // Инициализация кучи
        for (size_t i = 0; i < files.size(); i++) {
            string line;
            if (getline(files[i], line)) {
                HeapItem item;
                item.fileIndex = i;
                item.row = line;
                item.isNumeric = isNumeric;
                if (isNumeric) {
                    item.keyNum = getKeyAsDouble(line, keyIndex);
                } else {
                    item.keyStr = getField(line, keyIndex);
                }
                pq.push(item);
            }
        }
        
        ofstream out(outputFile);
        out << header << "\n";
        long long rows = 0;
        
        while (!pq.empty()) {
            HeapItem item = pq.top();
            pq.pop();
            out << item.row << "\n";
            rows++;
            
            string nextLine;
            if (getline(files[item.fileIndex], nextLine)) {
                HeapItem nextItem;
                nextItem.fileIndex = item.fileIndex;
                nextItem.row = nextLine;
                nextItem.isNumeric = isNumeric;
                if (isNumeric) {
                    nextItem.keyNum = getKeyAsDouble(nextLine, keyIndex);
                } else {
                    nextItem.keyStr = getField(nextLine, keyIndex);
                }
                pq.push(nextItem);
            }
        }
        out.close();
        
        auto mergeEnd = chrono::steady_clock::now();
        mergeTime = chrono::duration<double>(mergeEnd - mergeStart).count();
        return rows;
    }
}

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

extern "C" {

EXPORT int external_sort(const char* inputFile, const char* outputFile,
                          const char* keyField, int reverseFlag,
                          double* splitTime, double* mergeTime, double* totalTime,
                          int* numBlocks, long long* rowsProcessed) {
    try {
        auto totalStart = chrono::steady_clock::now();
        
        int keyIndex = getKeyIndex(string(keyField));
        if (keyIndex < 0) return -2;
        
        bool descending = (reverseFlag != 0);
        string tempDir = createTempDir();
        string header;
        double splitTimeVal = 0.0;
        
        vector<string> tempFiles = splitAndSort(inputFile, tempDir, header, 
                                                 keyIndex, descending, splitTimeVal);
        
        if (tempFiles.empty()) {
            deleteTempDir(tempDir);
            return -1;
        }
        
        double mergeTimeVal = 0.0;
        long long rows = mergeFiles(tempFiles, outputFile, header, 
                                     keyIndex, descending, mergeTimeVal);
        
        deleteTempDir(tempDir);
        
        auto totalEnd = chrono::steady_clock::now();
        
        *splitTime = splitTimeVal;
        *mergeTime = mergeTimeVal;
        *totalTime = chrono::duration<double>(totalEnd - totalStart).count();
        *numBlocks = (int)tempFiles.size();
        *rowsProcessed = rows;
        
        return 0;
        
    } catch (const exception& e) {
        return -1;
    } catch (...) {
        return -1;
    }
}

} // extern "C"