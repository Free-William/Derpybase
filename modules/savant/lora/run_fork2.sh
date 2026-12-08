#!/usr/bin/env bash
# Fork 2 inside the same CUDA container (needs work/ from run_beast.sh and work/fork1/ckpt-100 from run_fork1.sh):
#   docker run --rm --gpus all -v "$PWD":/work -v <hf-cache>:/hf -e HF_HOME=/hf -w /work/modules/savant \
#     pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime bash lora/run_fork2.sh
set -euo pipefail
export USE_HUB_KERNELS=NO
pip install -q transformers==5.27.0 peft==0.22.0 tokenizers pyyaml numpy 2>&1 | tail -n 1
echo "=== fork2 ($(date -u +%H:%M:%SZ))"
python lora/fork2.py work/fork1/ckpt-100 work/fork2
echo "=== done ($(date -u +%H:%M:%SZ))"
