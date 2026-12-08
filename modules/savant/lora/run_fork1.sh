#!/usr/bin/env bash
# Fork 1 inside the same CUDA container as run_beast.sh (needs work/ from that run). From the repo root:
#   docker run --rm --gpus all -v "$PWD":/work -v <hf-cache>:/hf -e HF_HOME=/hf -w /work/modules/savant \
#     pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime bash lora/run_fork1.sh
set -euo pipefail
export USE_HUB_KERNELS=NO
pip install -q transformers==5.27.0 peft==0.22.0 tokenizers pyyaml numpy 2>&1 | tail -n 2
echo "=== fork1 ($(date -u +%H:%M:%SZ))"
python lora/fork1.py work/fork1 --checkpoints 100,150,200
echo "=== done ($(date -u +%H:%M:%SZ))"
