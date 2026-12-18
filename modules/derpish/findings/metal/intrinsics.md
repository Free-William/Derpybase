# Derpish SIMD experiments

From this directory run `python3 check_intrinsics.py` on x86-64 Linux with AVX-512F, GCC, Zig cc and qemu-aarch64-static on PATH. No NumPy required. ARM execution is emulated. The SVE test runs each case at 128, 384 and 1024 bits. A failure returns nonzero. One row per program and family counts the inputs once across widths. The test compiles kernel and caller separately to keep constant inputs out of the optimizer.

The columns of intrinsics.csv implement rows/primitives.csv plus broadcast and two stores. Member folds equality tests with OR. intrinsics.source reads lower.Program trees. Pass initialized, vector-padded arrays for fixed widths. SVE uses a predicate on the last iteration. Ignore unused output lanes and treat known as authoritative. Inputs must fit signed 32-bit lanes, including intermediate calculations. Only use trusted lowering rows and templates. This experiment has no CPU dispatch.

To compare throughput run `taskset -c 3 python3 roofline.py` on an available CPU. This test needs GCC and AVX-512F only. The control changes the arithmetic while reading and writing the same buffers. Process 4096 seeded rows repeated in separate memory, check both output planes after each kernel timing, alternate order and discard the first pair. Useful traffic per row is 12 bytes of values plus five bits. Timings include the Python call and exclude encoding, allocation and verification. They do not measure actual bus traffic or end-to-end ingestion.

## Take the same test to a phone or laptop

Generate one C file here with Python 3. The file carries the 4,096 seeded fair rolls and the interpreter answers with it. Build on the target with an existing native compiler. No Python is needed there.

    python3 native_bench.py neon > bench.c
    clang -O3 bench.c -o bench
    ./bench --check
    ./bench > samples.csv

Use a native ARM64 shell on Android or Windows. On Windows use clang targeting ARM64, name the executable bench.exe and run it with .\bench.exe. Use a shell that preserves plain ASCII on redirection. For an OS and CPU exposing SVE2, generate with sve2 and compile with -march=armv8.5-a+sve2. The predicates use the SVE subset available on SVE2. For AVX-512F generate with avx512 and compile with -mavx512f. Check support first. There is no runtime feature detection.

A check runs both loops once without reporting speed. A full run checks both outputs after each batch against the interpreter or the simple XOR control, skips a warmup pair and records nine alternating pairs. Take the median by row count and loop. Exit codes 1, 2 and 3 indicate a mismatch, argument or allocation error, and clock failure respectively. Discard partial results on failure. Report chip, OS, compiler, flags, core selection, power mode and any throttling with the CSV.

The largest ARM run uses 512 MiB. Its five flags cost four bytes each, so a billion rows per second requires 32 GB/s of useful traffic. The packed x86 format requires 12.625 GB/s. Compare the loops on each device first. A shrinking gap as buffers grow suggests that moving data takes most of the time. The control is a comparison point, not a measured memory limit. The layouts differ, so a speed difference across devices cannot be attributed solely to the processors.
