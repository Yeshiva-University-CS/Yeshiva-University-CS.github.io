# This prepares a dataset, given the parent datasets from MSK and Decathlon
# The one thing this doesn't do is create a dataset.json, you will have to do that yourself
# Note that we assume that it's 556 + the bounding box size, for the purposes of naming things
# So, first we make the new directory given the number
# Inputs are the new number, the MSK directory, and the Decathlon directory
# MSK directory defaults to the one at 555 + the number, while Decathlon to 666 + the number
dataset_num=''
msk_dir=''
decathlon_dir=''

print_usage() {
  printf "Usage: prepare_joined_dataset.sh -d DATASET_NUM [-m MSK data directory -s Decathlon dataset directory]\n"
}

while getopts 'd:m:s:' flag; do
  case "${flag}" in
    d) dataset_num="${OPTARG}" ;;
    m) msk_dir="${OPTARG}" ;;
    s) decathlon_dir="${OPTARG}" ;;
    *) print_usage
       exit 1 ;;
  esac
done

if [ ! dataset_num ] ; then
	echo "Dataset number -d is required"
	exit 1
fi
tumor_size=$((dataset_num-556))
if [ ! msk_dir ] ; then
	msk_dir=Dataset$((tumor_size+555))_Tumor$tumor_size
fi
if [ ! decathlon_dir ] ; then
	decathlon_dir=Dataset$((tumor_size+666))_LungAlt$tumor_size
fi

# First, we make the new directory, and create the various folders
new_dir=Dataset"$dataset_num"_LungJoin$tumor_size
mkdir $nnUNet_raw/$new_dir
mkdir $nnUNet_raw/$new_dir/imagesTr
mkdir $nnUNet_raw/$new_dir/labelsTr
mkdir $nnUNet_raw/$new_dir/imagesTs
mkdir $nnUNet_raw/$new_dir/labelsTs

# Then, we add the Decathlon data, calling the script I wrote for that
cp $nnUNet_raw/$decathlon_dir/imagesTr/* $nnUNet_raw/$new_dir/imagesTr
cp $nnUNet_raw/$decathlon_dir/labelsTr/* $nnUNet_raw/$new_dir/labelsTr
cp $nnUNet_raw/$decathlon_dir/imagesTs/* $nnUNet_raw/$new_dir/imagesTs
cp $nnUNet_raw/$decathlon_dir/labelsTs/* $nnUNet_raw/$new_dir/labelsTs

# We need to know where the Python scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
git_path=${script_path%"/PrepareMSKData"*}

python $git_path/PrepareMSKData/convert_nii_to_nrrd.py $nnUNet_raw/$new_dir/imagesTr tumor
python $git_path/PrepareMSKData/convert_nii_to_nrrd.py $nnUNet_raw/$new_dir/labelsTr tumor
python $git_path/PrepareMSKData/convert_nii_to_nrrd.py $nnUNet_raw/$new_dir/imagesTs tumor
python $git_path/PrepareMSKData/convert_nii_to_nrrd.py $nnUNet_raw/$new_dir/labelsTs tumor

# Then, we add the MSK data
cp $nnUNet_raw/$msk_dir/imagesTr/* $nnUNet_raw/$new_dir/imagesTr
cp $nnUNet_raw/$msk_dir/labelsTr/* $nnUNet_raw/$new_dir/labelsTr
cp $nnUNet_raw/$msk_dir/imagesTs/* $nnUNet_raw/$new_dir/imagesTs
cp $nnUNet_raw/$msk_dir/labelsTs/* $nnUNet_raw/$new_dir/labelsTs
