#!/bin/bash
# Runs evaluation on already inferenced results (assumed from VISTA-3D, but it could be from anywhere)
# -d is the dataset number (mandatory)
# -v is the Vista3D results folder (mandatory), must already be formatted like nnU-Net
# -o is the output directory name (default results)
dataset_num=''
vista_results_dir=''
out_dir_name='results'

print_usage() {
  printf "Usage: get_vista_metrics.sh -d DATASET_NUM -v VISTA_RESULTS_DIR [-o OUTPUT_DIR]\n"
}

while getopts 'd:v:o:' flag; do
  case "${flag}" in
    d) dataset_num="${OPTARG}" ;;
    v) vista_results_dir="${OPTARG}" ;;
    o) out_dir_name="${OPTARG}" ;;
    *) print_usage
       exit 1 ;;
  esac
done

if [ ! $dataset_num ] ; then  # It's required
    print_usage
    exit 1
fi

if [ ! $vista_results_dir ] ; then  # It's also required
    print_usage
    exit 1
fi

mkdir $out_dir_name

dataset_dir=$(ls $nnUNet_raw -1 | grep Dataset"$dataset_num")
dataset_path=$nnUNet_raw/$dataset_dir
nnunet_dir=$nnUNet_preprocessed/$dataset_dir  # Where you find the setting files to use for the evaluation

nnUNetv2_evaluate_folder -djfile $nnunet_dir/dataset.json -pfile $nnunet_dir/nnUNetPlans.json -o $out_dir_name/summary.json \
$dataset_path/labelsTs $vista_results_dir

# We need to know where the Python scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
git_path=${script_path%"/NnunetScripts"*}

(cd $out_dir_name && python /data/REDACTED/VISTA/analysis_script.py summary.json)

