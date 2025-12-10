#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cstring>
#include <cstdlib>
#include <cstdint>
#include <ctime>
#include <memory>

static inline uint64_t get_ns() {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return static_cast<uint64_t>(t.tv_sec) * 1000000000ULL + t.tv_nsec;
}

struct ShapeConfig {
    int64_t table_rows;
    int64_t table_cols;
    int64_t indices_size;
    int64_t offsets_size;
    
    ShapeConfig() : table_rows(0), table_cols(0), indices_size(0), offsets_size(0) {}
};

// 解析 shapes.txt
bool parse_shapes(const std::string& shapes_file, ShapeConfig& config) {
    std::ifstream fp(shapes_file);
    if (!fp.is_open()) {
        std::cerr << "ERROR: Cannot open shapes file: " << shapes_file << std::endl;
        return false;
    }
    
    std::string line;
    while (std::getline(fp, line)) {
        if (line.find("table:") != std::string::npos) {
            sscanf(line.c_str(), "table: shape=[%ld, %ld]", &config.table_rows, &config.table_cols);
        } else if (line.find("indices:") != std::string::npos) {
            sscanf(line.c_str(), "indices: shape=[%ld]", &config.indices_size);
        } else if (line.find("offsets:") != std::string::npos) {
            sscanf(line.c_str(), "offsets: shape=[%ld]", &config.offsets_size);
        }
    }
    
    fp.close();
    std::cout << "✓ Parsed shapes: table=[" << config.table_rows << "," << config.table_cols 
              << "], indices=[" << config.indices_size << "], offsets=[" << config.offsets_size << "]" << std::endl;
    return true;
}

// 加载二进制文件
template<typename T>
T* load_binary(const std::string& filename, size_t count) {
    std::ifstream fp(filename, std::ios::binary);
    if (!fp.is_open()) {
        std::cerr << "ERROR: Cannot open file: " << filename << std::endl;
        return nullptr;
    }
    
    T* data = static_cast<T*>(aligned_alloc(64, count * sizeof(T)));
    if (!data) {
        std::cerr << "ERROR: Memory allocation failed" << std::endl;
        return nullptr;
    }
    
    fp.read(reinterpret_cast<char*>(data), count * sizeof(T));
    size_t read = fp.gcount() / sizeof(T);
    fp.close();
    
    if (read != count) {
        std::cerr << "ERROR: Expected " << count << " elements, read " << read 
                  << " from " << filename << std::endl;
        free(data);
        return nullptr;
    }
    
    std::cout << "✓ Loaded " << count << " elements from " << filename << std::endl;
    return data;
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cout << "Usage: " << argv[0] << " <data_dir>" << std::endl;
        std::cout << "Example: " << argv[0] << " /data/qc/dlrm_data/embbag_dump/embbag_dump_1000_64000_3025_32" << std::endl;
        return 1;
    }
    
    std::string data_dir = argv[1];
    std::string shapes_file = data_dir + "/shapes.txt";
    std::string table_file = data_dir + "/table.bin";
    std::string indices_file = data_dir + "/indices.bin";
    
    // 解析 shapes
    ShapeConfig config;
    if (!parse_shapes(shapes_file, config)) return 1;
    
    size_t table_bytes = config.table_rows * config.table_cols * sizeof(float);
    size_t output_bytes = config.indices_size * config.table_cols * sizeof(float);
    
    std::cout << "\nEmbedding Table: " << config.table_rows << " Rows, " 
              << config.table_cols << " Cols, " 
              << static_cast<double>(table_bytes)/1024/1024 << " MB" << std::endl;
    std::cout << "Batch Size (indices): " << config.indices_size << std::endl;
    
    // 加载数据
    float* table = load_binary<float>(table_file, config.table_rows * config.table_cols);
    int64_t* indices = load_binary<int64_t>(indices_file, config.indices_size);
    float* output = static_cast<float*>(aligned_alloc(64, output_bytes));
    
    if (!table || !indices || !output) {
        std::cerr << "ERROR: Memory allocation failed" << std::endl;
        if (table) free(table);
        if (indices) free(indices);
        if (output) free(output);
        return 1;
    }
    
    std::cout << "\nStarting Lookup (Batch=" << config.indices_size << ")..." << std::endl;
    
    uint64_t t0 = get_ns();
    
    // 核心逻辑：稀疏查表
    for (int64_t i = 0; i < config.indices_size; i++) {
        int64_t idx = indices[i];
        float* src = &table[idx * config.table_cols];
        float* dst = &output[i * config.table_cols];
        
        // 拷贝整个 embedding 向量
        std::memcpy(dst, src, config.table_cols * sizeof(float));
    }
    
    uint64_t t1 = get_ns();
    double seconds = static_cast<double>(t1 - t0) / 1e9;
    double data_gb = static_cast<double>(config.indices_size * config.table_cols * sizeof(float)) / 1e9;
    double bw = data_gb / seconds;
    
    std::cout << "Done." << std::endl;
    std::cout << "Time: " << seconds << " s" << std::endl;
    std::cout << "Data Transferred: " << data_gb << " GB" << std::endl;
    std::cout << "Effective BW: " << bw << " GB/s (Random Access)" << std::endl;

    // 保存到csv文件中
    std::string output_csv = argv[2];
    std::cout << "\nSaving results to CSV file..." << output_csv << std::endl;
    bool file_exists = (std::ifstream(output_csv).good());
    
    std::ofstream csv_file;
    if (file_exists) {
        std::cout << "✓ Appending results to " << output_csv << std::endl;
        csv_file.open(output_csv, std::ios::app);
        if (csv_file.is_open()) {
            csv_file << config.table_rows << "," << config.table_cols << "," << config.indices_size << "," << seconds << "," << bw << std::endl;
        }
    } else {
        std::cout << "✓ Creating new results file " << output_csv << std::endl;
        csv_file.open(output_csv);
        if (csv_file.is_open()) {
            csv_file << "table_rows,table_cols,indices_size,time_seconds,bandwidth_GB_per_s" << std::endl;
            csv_file << config.table_rows << "," << config.table_cols << "," << config.indices_size << "," << seconds << "," << bw << std::endl;
        }
    }

    
    free(table);
    free(indices);
    free(output);
    return 0;
}