#!/bin/bash -i
# This script should not be called directly. Call make_finetune_env.sh instead
# This is because it needs to be run in interactive mode to work properly
# The official version is also easier to use
# $1 is the name, $2 is the cache flag if it exists
env_name="${1:-finetune}"
conda create --name $env_name python=3.10 --channel conda-forge --override-channels
conda activate $env_name

pip install torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu118 --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4

conda install ipykernel
pip install "monai-weekly[all]" --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4
pip install matplotlib --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4
conda install pydicom
