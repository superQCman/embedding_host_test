#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <stdint.h>

static inline uint64_t get_ns() {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ULL + t.tv_nsec;
}

// Embedding 参数
#define EMB_DIM 128         // 每个向量 128 float (512 Bytes)
#define TABLE_SIZE 250000   // 表大小：250,000 行 -> 约 122 MB (击穿 L3)
#define BATCH_SIZE 10000    // 一次查 10,000 个 ID

int main() {
    size_t table_bytes = (size_t)TABLE_SIZE * EMB_DIM * sizeof(float);
    size_t output_bytes = (size_t)BATCH_SIZE * EMB_DIM * sizeof(float);
    
    printf("Embedding Table: %ld Rows, %d Dim, %.2f MB\n", TABLE_SIZE, EMB_DIM, (double)table_bytes/1024/1024);
    
    // 分配内存
    float *table = (float*)aligned_alloc(64, table_bytes);
    int *indices = (int*)aligned_alloc(64, BATCH_SIZE * sizeof(int));
    float *output = (float*)aligned_alloc(64, output_bytes);

    if (!table || !indices || !output) return 1;

    // 初始化：随机 Indices 模拟稀疏访问
    srand(1234);
    for (int i=0; i<BATCH_SIZE; i++) {
        indices[i] = rand() % TABLE_SIZE;
    }
    // 初始化表 (触碰页面，防止缺页中断干扰测试)
    for (size_t i=0; i< TABLE_SIZE * EMB_DIM; i+=1024) table[i] = 1.0f;

    printf("Starting Lookup (Batch=%d)...\n", BATCH_SIZE);
    
    uint64_t t0 = get_ns();

    // 核心逻辑：稀疏查表
    for (int i = 0; i < BATCH_SIZE; i++) {
        int idx = indices[i];
        float *src = &table[idx * EMB_DIM];
        float *dst = &output[i * EMB_DIM];
        
        // 模拟 memcpy (每个向量 512 字节)
        for (int j = 0; j < EMB_DIM; j++) {
            dst[j] = src[j];
        }
    }

    uint64_t t1 = get_ns();
    double seconds = (double)(t1 - t0) / 1e9;
    double bw = (double)(BATCH_SIZE * EMB_DIM * sizeof(float)) / seconds / 1e9; // GB/s

    printf("Done.\n");
    printf("Time: %.6f s\n", seconds);
    printf("Eff BW: %.2f GB/s (Random Access)\n", bw);

    free(table); free(indices); free(output);
    return 0;
}