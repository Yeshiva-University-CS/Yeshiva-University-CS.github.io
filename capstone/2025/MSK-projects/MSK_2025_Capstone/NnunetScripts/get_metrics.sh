#!/bin/bash
# With nnU-Net, runs inference on the test dataset and evaluates metrics
# Note that the default is to evaluate only on one fold unless specified otherwise
# -d is the dataset number (mandatory)
# -c is the configuration (default `3d_lowres`)
# -g is the gpu number (default `1`)
# -i is the input dir. This folder must contain a imagesTs and a labelsTs folder within it (default the one for the dataset)
# -o is the output dir, created by the script (default `results`)
# -e says that we are using the full model and not just fold 0
config=3d_lowres
gpu_num=1
dataset_num=''
fold_flag='-f 0'
out_dir_name='results'
in_dir_name=''

print_usage() {
  printf "Usage: get_metrics.sh -d DATASET_NUM [-c CONFIG -g GPU_NUM -i INPUT_DIR -o OUTPUT_DIR -e]\n"
}

while getopts 'd:c:g:o:i:e' flag; do
  case "${flag}" in
    d) dataset_num="${OPTARG}" ;;
    c) config="${OPTARG}" ;;
    g) gpu_num="${OPTARG}" ;;
    i) in_dir_name="${OPTARG}" ;;
    e) fold_flag='' ;;  # We no longer need to specify to use fold 0
    o) out_dir_name="${OPTARG}" ;;
    *) print_usage
       exit 1 ;;
  esac
done

if [ ! $dataset_num ] ; then  # It's required
    print_usage
    exit 1
fi

# We need to know where the Python scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
git_path=${script_path%"/NnunetScripts"*}

dataset_dir=$(ls $nnUNet_raw -1 | grep Dataset"$dataset_num")
dataset_path=$nnUNet_raw/$dataset_dir

if [ ! $in_dir_name ] ; then
	in_dir_name=$dataset_path
fi

CUDA_VISIBLE_DEVICES=$gpu_num nnUNetv2_predict -i $in_dir_name/imagesTs -o predicted_files -d $dataset_num $fold_flag -c $config
nnUNetv2_evaluate_folder -djfile predicted_files/dataset.json -pfile predicted_files/plans.json $in_dir_name/labelsTs predicted_files
# Now, let's move the result out of the folder and delete it, since we don't need to keep it

# Now, we run the script
mkdir $out_dir_name
(cd $out_dir_name && python $git_path/MetricEvaluator/analysis_script.py ../predicted_files/summary.json)

mv predicted_files/summary.json $out_dir_name
mv predicted_files $out_dir_name/predicted_files
