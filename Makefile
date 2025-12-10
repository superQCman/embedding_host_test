# Compiler and target architecture
CC := aarch64-linux-gnu-gcc
CPP := aarch64-linux-gnu-g++
TARGET_ARCH := arm

# Directories
SRC_DIR := src
BIN_DIR := bin
BUILD_DIR := build

# Common compiler flags for ARM Cortex-A76
CFLAGS_COMMON := -O3 -static -Wall -mcpu=cortex-a76
CFLAGS_OPTIMIZED := -O3 -mcpu=cortex-a76 -ffast-math -static

# C++ specific flags (without static for stdlib)
CXXFLAGS_OPTIMIZED := -O3 -mcpu=cortex-a76 -ffast-math

# Library flags
LDFLAGS := -lrt -lm
LDFLAGS_OPENMP := -fopenmp
LDFLAGS_CXX := -lrt -lm -lstdc++

# Targets
TARGETS := $(BIN_DIR)/lat_probe_$(TARGET_ARCH) \
           $(BIN_DIR)/bw_mem_$(TARGET_ARCH) \
           $(BIN_DIR)/matmul_$(TARGET_ARCH) \
           $(BIN_DIR)/embedding_$(TARGET_ARCH) \
		   $(BIN_DIR)/embeddingbag_$(TARGET_ARCH)

# Source files
SOURCES := $(SRC_DIR)/lat_probe.c \
           $(SRC_DIR)/bw_mem.c \
           $(SRC_DIR)/matmul.c \
           $(SRC_DIR)/embedding.c \
		   $(SRC_DIR)/embeddingbag.cpp

# Default target
all: $(TARGETS)

# Create binary directory
$(BIN_DIR):
	@mkdir -p $(BIN_DIR)

# Target 1: Latency probe (without OpenMP)
$(BIN_DIR)/lat_probe_$(TARGET_ARCH): $(SRC_DIR)/lat_probe.c | $(BIN_DIR)
	$(CC) $(CFLAGS_COMMON) -o $@ $< $(LDFLAGS)

# Target 2: Bandwidth test (with OpenMP)
$(BIN_DIR)/bw_mem_$(TARGET_ARCH): $(SRC_DIR)/bw_mem.c | $(BIN_DIR)
	$(CC) $(CFLAGS_COMMON) $(LDFLAGS_OPENMP) -o $@ $< $(LDFLAGS)

# Target 3: Matrix multiplication (optimized for Cortex-A76)
$(BIN_DIR)/matmul_$(TARGET_ARCH): $(SRC_DIR)/matmul.c | $(BIN_DIR)
	$(CC) $(CFLAGS_OPTIMIZED) -o $@ $< $(LDFLAGS)

# Target 4: Embedding operations (optimized for Cortex-A76)
$(BIN_DIR)/embedding_$(TARGET_ARCH): $(SRC_DIR)/embedding.c | $(BIN_DIR)
	$(CC) $(CFLAGS_OPTIMIZED) -o $@ $< $(LDFLAGS)

# Target 5: EmbeddingBag operations (optimized for Cortex-A76)
$(BIN_DIR)/embeddingbag_$(TARGET_ARCH): $(SRC_DIR)/embeddingbag.cpp | $(BIN_DIR)
	$(CPP) -O3 -mcpu=cortex-a76 -ffast-math -o $@ $< $(LDFLAGS) -std=c++11

# Debug build with debug symbols
debug: CFLAGS_COMMON += -g -DDEBUG
debug: CFLAGS_OPTIMIZED += -g -DDEBUG
debug: $(TARGETS)

# Show build information
info:
	@echo "Compiler: $(CC)"
	@echo "Targets: $(TARGETS)"
	@echo "Common CFLAGS: $(CFLAGS_COMMON)"
	@echo "Optimized CFLAGS: $(CFLAGS_OPTIMIZED)"

# Clean build artifacts
clean:
	rm -rf $(BIN_DIR)/*

# Clean and rebuild
rebuild: clean all

.PHONY: all clean rebuild debug info