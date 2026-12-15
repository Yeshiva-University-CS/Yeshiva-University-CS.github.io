#!/bin/bash
# This script installs VISTA-3D for inference
# It also installs their source code
# -n is the environment name (default `vista`)
# -d is the installation directory for the source code (default `VISTA`)
# -m is deprecated and can be omitted
# -c is the cache dir used for pip, allowing installation on an MSK server without filling up the cache in ~

env_name="vista"
install_dir="VISTA"
server="default"
cache_flag=''

print_usage() {
  printf "Usage: make_vista_env.sh [-h -n ENV_NAME -d INSTALL_DIR -m -c CACHE_DIR]\n"
}

print_usage_verbose() {
	echo "Usage: make_vista_env.sh [-h -n ENV_NAME -d INSTALL_DIR -m -c CACHE_DIR]"
	echo "-n ENV_NAME is the new conda environment name (default vista)"
	echo "-d INSTALL_DIR is the location for the Vista3D installation, must be empty (default VISTA)"
	echo "-m means that this is on MSK's server, so we need a different PyTorch version"
	echo "-c CACHE_DIR is the directory to be used for caching. You must specify this on MSK's server or you will likely fail"
}

while getopts 'n:d:c:mh' flag; do
  case "${flag}" in
    h) print_usage_verbose && exit 1 ;;
    n) env_name="${OPTARG}" ;;
    d) install_dir="${OPTARG}" ;;
    m) server="msk" ;;
    c) cache_flag="--cache-dir ${OPTARG} " ;;
    *) print_usage
       exit 1 ;;
  esac
done

if [ server == "msk" ] && [ ! cache_flag ]; then
	echo "Warning: Cache isn't specified on MSK server."
fi

# We need to know where the other scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
base_dir_path=${script_path%"/make_vista_env.sh"}

bash -i $base_dir_path/real_scripts/make_vista_env_i.sh "$env_name" "$server" "$install_dir" "$cache_flag"
