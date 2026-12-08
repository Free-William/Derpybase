#!/usr/bin/env bash
# The whole SV-1..SV-6 run inside a CUDA PyTorch container (RISK-POLICY: sandbox first). From the repo root:
#   docker run --rm --gpus all -v "$PWD":/work -v <hf-cache>:/hf -e HF_HOME=/hf -w /work/modules/savant \
#     pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime bash lora/run_beast.sh
# Each stage prints its own wall time; everything lands in work/ and work/run/.
set -euo pipefail
# transformers 5 swaps in Hub-downloaded Triton kernels by default; they need a C compiler the runtime image lacks,
# and they run code fetched at run time. Plain PyTorch keeps the run reproducible.
export USE_HUB_KERNELS=NO
stage() { echo; echo "=== $1  ($(date -u +%H:%M:%SZ))"; }
stage "pip"
pip install -q transformers peft tokenizers pyyaml numpy 2>&1 | tail -n 2
python -c "import torch, transformers, peft; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '', '| transformers', transformers.__version__, '| peft', peft.__version__)"
stage "SV-1 run_all";    python run_all.py --work work
stage "make_sft";       python lora/make_sft.py work/train.jsonl work/sft_train.jsonl --max 6000
                        python lora/make_sft.py work/held.jsonl  work/sft_held.jsonl  --max 300
                        python lora/make_sft.py work/heronwood/heronwood.json work/sft_heronwood.jsonl
stage "SV-2 smoke";      python lora/train_lora.py work/sft_train.jsonl work/smoke --smoke --steps 30
stage "SV-3 train";      python lora/train_lora.py work/sft_train.jsonl work/run --steps 600
stage "SV-4 base-only";  python lora/eval_lora.py work/sft_held.jsonl work/run --base-only
stage "SV-4b base heronwood"; python lora/eval_lora.py work/sft_heronwood.jsonl work/run --base-only
stage "SV-5 lora held";  python lora/eval_lora.py work/sft_held.jsonl work/run
stage "SV-6 lora heronwood"; python lora/eval_lora.py work/sft_heronwood.jsonl work/run
stage "done"
