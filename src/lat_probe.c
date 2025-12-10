#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>

static inline uint64_t get_ns() {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ULL + t.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc < 4) return 1;
    long size_bytes = atol(argv[1]);
    long stride_bytes = atol(argv[2]); 
    long iters = atol(argv[3]);

    long num_elements = size_bytes / sizeof(uint64_t);
    long stride = stride_bytes / sizeof(uint64_t);

    if (num_elements < stride) { printf("0.0\n"); return 0; }

    uint64_t *buf = (uint64_t*)aligned_alloc(64, num_elements * sizeof(uint64_t));
    if (!buf) return 1;

    // 环形链表构造
    for (long i = 0; i < num_elements; i++) {
        long next = i + stride;
        if (next >= num_elements) next -= num_elements;
        buf[i] = next;
    }

    // Warmup
    volatile uint64_t idx = 0;
    for (long i = 0; i < iters / 10; i++) idx = buf[idx];

    // Measure
    idx = 0;
    uint64_t t0 = get_ns();
    for (long i = 0; i < iters; i++) idx = buf[idx];
    uint64_t t1 = get_ns();

    double ns_per_access = (double)(t1 - t0) / iters;
    
    // Anti-optimization
    if (idx == 0xDEADBEEF) fprintf(stderr, "Magic"); 

    printf("%.4f\n", ns_per_access);
    free(buf);
    return 0;
}