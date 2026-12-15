#!/bin/bash -i
# This script should not be called directly. Call make_nnunet_env.sh instead
# This is because it needs to be run in interactive mode to work properly
# $1 is the name, $2 is which server, msk for an msk server
# $3 for the command to add a cache dir, including the flag name
env_name="${1:-sitk}"
conda create --name $env_name python=3.10 simpleitk --channel conda-forge --override-channels
conda activate $env_name
conda install numpy -n $env_name
conda install pandas -n $env_name
conda install matplotlib -n $env_name
conda install scipy -n $env_name

if [[ "$2" = "msk" ]]; then
	# conda install pytorch==1.13.1 torchvision==0.14.1 torchaudio==0.13.1 pytorch-cuda=11.6 -c pytorch -c nvidia -n $env_name
	#pip install torch==1.13.1+cu116 torchvision==0.14.1+cu116 torchaudio==0.13.1 \
	#	--extra-index-url https://download.pytorch.org/whl/cu116 \
	#	--extra-index-url https://pypi.anaconda.org/sgreenga/simple $3
	pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118 \
		--extra-index-url https://pypi.anaconda.org/sgreenga/simple $3
else
	pip install torch torchvision torchaudio --extra-index-url https://pypi.anaconda.org/sgreenga/simple $3
fi
pip install nnunetv2 --extra-index-url https://pypi.anaconda.org/sgreenga/simple $3
