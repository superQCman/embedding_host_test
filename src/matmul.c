#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <stdint.h>

// 获取纳秒时间戳
static inline uint64_t get_ns() {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ULL + t.tv_nsec;
}

// 简单的 32x32 分块矩阵乘法，利于 Cache 命中
void matmul_tiled(float *A, float *B, float *C, int N) {
    int tile_size = 32; 
    for (int i = 0; i < N; i += tile_size) {
        for (int j = 0; j < N; j += tile_size) {
            for (int k = 0; k < N; k += tile_size) {
                //处理块内部
                for (int ii = i; ii < i + tile_size && ii < N; ii++) {
                    for (int kk = k; kk < k + tile_size && kk < N; kk++) {
                        float temp = A[ii * N + kk];
                        for (int jj = j; jj < j + tile_size && jj < N; jj++) {
                            C[ii * N + jj] += temp * B[kk * N + jj];
                        }
                    }
                }
            }
        }
    }
}

int main(int argc, char **argv) {
    int N = 512; // 矩阵大小 512x512
    if (argc > 1) N = atoi(argv[1]);

    size_t size = N * N * sizeof(float);
    printf("Matrix Size: %dx%d, Memory Usage: %.2f MB\n", N, N, 3.0 * size / 1024 / 1024);

    float *A = (float*)aligned_alloc(64, size);
    float *B = (float*)aligned_alloc(64, size);
    float *C = (float*)aligned_alloc(64, size);

    // 初始化
    for (int i = 0; i < N * N; i++) {
        A[i] = (float)(i % 100) / 100.0f;
        B[i] = (float)((i + 1) % 100) / 100.0f;
        C[i] = 0.0f;
    }

    printf("Starting MatMul...\n");
    uint64_t t0 = get_ns();
    
    matmul_tiled(A, B, C, N);
    
    uint64_t t1 = get_ns();
    double seconds = (double)(t1 - t0) / 1e9;
    
    // 2 * N^3 Operations
    double gflops = 2.0 * N * N * N / seconds / 1e9;

    printf("Done.\n");
    printf("Time:   %.6f s\n", seconds);
    printf("Perf:   %.2f GFLOPS\n", gflops);

    free(A); free(B); free(C);
    return 0;
}
