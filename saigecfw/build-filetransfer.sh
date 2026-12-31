docker run --rm -v "$(cd "$(dirname "$0")/filetransfer" && pwd):/work" -w /work skylyrac/blocksds:slim-v1.24.0 make -j4
