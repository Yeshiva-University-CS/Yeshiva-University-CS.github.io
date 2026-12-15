#!/bin/bash
# This script installs VISTA-3D for finetuning
# -n is the environment name (default `finetune`)
# -c is the cache dir used for pip, allowing installation on an MSK server without filling up the cache in ~

env_name="vista"
cache_flag=''

print_usage() {
  printf "Usage: make_finetune_env.sh [-h -n ENV_NAME -c CACHE_DIR]\n"
}

print_usage_verbose() {
	echo "Usage: make_finetune_env.sh [-h -n ENV_NAME -c CACHE_DIR]"
	echo "-n ENV_NAME is the new conda environment name (default vista)"
	echo "-c CACHE_DIR is the directory to be used for caching. You must specify this on MSK's server or you will likely fail"
}

while getopts 'n:c:h' flag; do
  case "${flag}" in
    h) print_usage_verbose && exit 1 ;;
    n) env_name="${OPTARG}" ;;
    c) cache_flag="--cache-dir ${OPTARG} " ;;
    *) print_usage
       exit 1 ;;
  esac
done

# We need to know where the other scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
base_dir_path=${script_path%"/make_finetune_env.sh"}

bash -i $base_dir_path/real_scripts/make_finetune_env_i.sh "$env_name" "$cache_flag"
