#!/bin/bash -i
# This script should not be called directly. Call make_vista_env.sh instead
# This is because it needs to be run in interactive mode to work properly
# The official version is also easier to use
# $1 is the name, $2 is which server, msk for an msk server, $3 is the installation location, $4 is the cache flag if it exists
env_name="${1:-vista}"
conda create --name $env_name python=3.10 simpleitk --channel conda-forge --override-channels
conda activate $env_name
conda install numpy -n $env_name
conda install pandas -n $env_name
conda install matplotlib -n $env_name
# The following is being replaced so we can properly download the version of PyTorch that VISTA wants
# It's true whether we are on MSK or not
# if [[ "$2" = "msk" ]]; then
#         conda install pytorch==1.13.1 torchvision==0.14.1 torchaudio==0.13.1 pytorch-cuda=11.6 -c pytorch -c nvidia -n $env_name
# else
#         pip install torch torchvision torchaudio --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4
# fi
conda install pytorch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 pytorch-cuda-11.8 -c pytorch -c nvidia

git clone https://github.com/Project-MONAI/VISTA.git $3
pip install -r $3/vista3d/requirements.txt --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4

pip install "monai[fire]" --extra-index-url https://pypi.anaconda.org/sgreenga/simple $4
python -m monai.bundle download "vista3d" --bundle_dir "$3/vista3d/bundles/"
