# This script creates an Anaconda environment to run nnU-Net in
# $1 is the environment name, $2 is which server, msk for an msk server
# $3 is the cache dir if absent (optional)
# Put a cache dir to enable installation on an MSK server without filling up the cache in ~
env_name="${1:-sitk}"
cache_dir=''
if [ $3 ]; then
	cache_dir=" --cache-dir $3 "
fi

# We need to know where the other scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
base_dir_path=${script_path%"/make_nnunet_env.sh"}

bash -i $base_dir_path/real_scripts/make_nnunet_env_i.sh "$env_name" "$2" "$cache_dir"
