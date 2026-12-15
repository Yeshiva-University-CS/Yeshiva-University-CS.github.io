#!/bin/bash
# This script trains an nnU-Net model fold
# It automatically trains it in the background
# Results are printed to train_results`f`.txt and errors printed to train_errors`f`.txt, where `f` is the fold number
# -d is the dataset number (mandatory)
# -c is the configuration (default `3d_fullres`)
# -g is the gpu number (default `1`)
# -f is the fold number (default `0`)
# -s means that before training, it must create plans
#	 This is necessary for the first fold you train for each configuration but not subsequent folds
# -r means that this is using a ResNet planner
config=3d_fullres
gpu_num=1
fold_num=0
dataset_num=''
must_plan=true
using_resnet=''

print_usage() {
  printf "Usage: train_nnunet.sh -d DATASET_NUM [-c CONFIG -g GPU_NUM -f FOLD_NUM -s -r]\n"
}

while getopts 'd:c:g:f:sr' flag; do
  case "${flag}" in
    d) dataset_num="${OPTARG}" ;;
    c) config="${OPTARG}" ;;
    g) gpu_num="${OPTARG}" ;;
    f) fold_num="${OPTARG}" ;;
    s) must_plan='' ;;
    r) using_resnet='true' ;;
    *) print_usage
       exit 1 ;;
  esac
done

if [ ! $dataset_num ] ; then  # It's required
    print_usage
    exit 1
fi

# Now, we start running the nnU-Net model on it
# Only plan if needed, otherwise it's wasting time
if [ $must_plan ] ; then
	resnet_flag=''
	if [ $using_resnet ] ; then
		resnet_flag='-pl nnUNetPlannerResEncL'
	fi
	CUDA_VISIBLE_DEVICES=$gpu_num nnUNetv2_plan_and_preprocess -d $dataset_num -c $config $resnet_flag --verify_dataset_integrity
elif [ $using_resnet ] ; then # If we aren't preprocessing but are using resnet, we still need their preparation
	nnUNetv2_plan_experiment -d $dataset_num -pl nnUNetPlannerResEncL
fi

# Now we actually train
resnet_flag=''
if [ $using_resnet ] ; then
	resnet_flag='-p nnUNetResEncUNetLPlans'
fi
CUDA_VISIBLE_DEVICES=$gpu_num nnUNet_compile=0 nohup nnUNetv2_train $dataset_num $config $fold_num $resnet_flag > train_results$fold_num.txt 2> train_errors$fold_num.txt &

# Now the script should end as our model is training in the background
