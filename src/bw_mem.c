#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

int main(int argc, char **argv) {
    if (argc < 3) return 1;
    long N = atol(argv[1]); 
    int nt = atoi(argv[2]);
    size_t size = N * sizeof(double);
    
    // OpenMP settings
    omp_set_num_threads(nt);

    double *a = (double*)aligned_alloc(64, size);
    double *b = (double*)aligned_alloc(64, size);
    double *c = (double*)aligned_alloc(64, size);
    if (!a || !b || !c) return 1;
    
    #pragma omp parallel for
    for (long i = 0; i < N; i++) { a[i]=1.0; b[i]=2.0; c[i]=0.0; }
    
    // Warmup
    #pragma omp parallel for
    for (long i = 0; i < N; i++) { c[i] = a[i] + 3.0 * b[i]; }

    double t0 = omp_get_wtime();
    #pragma omp parallel for
    for (long i = 0; i < N; i++) { c[i] = a[i] + 3.0 * b[i]; }
    double t1 = omp_get_wtime();
    
    double mb = ((double)N * 24.0) / 1024.0 / 1024.0;
    printf("%.2f\n", mb / (t1 - t0));
    return 0;
}