# !/bin/bash

set -e

make clean
make -j$(nproc)
PARENT_DATA_DIR=/data/qc/dlrm_data/embbag_dump

for DATA_DIR in $(ls $PARENT_DATA_DIR); do
    FULL_PATH="$PARENT_DATA_DIR/$DATA_DIR"
    if [ ! -d "$FULL_PATH" ]; then
        echo "Skipping $FULL_PATH, not a directory."
        continue
    fi
    echo "Running embeddingbag test with data directory: $FULL_PATH"
    ./bin/embeddingbag_arm $FULL_PATH ./output_2.csv
done