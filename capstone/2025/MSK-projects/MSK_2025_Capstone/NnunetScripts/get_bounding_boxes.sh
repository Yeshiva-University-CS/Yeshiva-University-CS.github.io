# This script extracts bounding box regions from an entire nnU-Net Dataset
# It then creates a new dataset with those regions
# The new number is 666 + the margin
# The new name is LungAlt concatenated with the margin
# $1 contains the margin in millimeters, let's first make sure it's here
# $2 contains the name of the directory, with the default being Dataset666_LungAlt
if [ "$#" -lt 1 ]; then
    echo "Usage: get_bounding_boxes.sh MARGIN_MM"
    exit 1
fi
input_dir="${2:-Dataset666_LungAlt}"

# We need to know where the Python scripts are, using where this scipt is as a reference
script_path=$(echo $BASH_SOURCE | xargs realpath)
git_path=${script_path%"/NnunetScripts"*}

python $git_path/BoundingBoxGenerator/pipeline.py $nnUNet_raw/$input_dir/imagesTr $nnUNet_raw/$input_dir/labelsTr train_boxed $1
python $git_path/BoundingBoxGenerator/pipeline.py $nnUNet_raw/$input_dir/imagesTs $nnUNet_raw/$input_dir/labelsTs test_boxed $1

# Next, we make the directory if it doesn't exist
dataset_num=$(($1+666))
dataset_dir=$nnUNet_raw/Dataset"$dataset_num"_LungAlt$1
mkdir $dataset_dir

# Now we make the dataset file
cp $nnUNet_raw/$input_dir/dataset.json $dataset_dir
sed -i 's/LungAlt/LungAlt'$1'/g' $dataset_dir/dataset.json

# Now we port the data over under a different name
mv train_boxed/box_images_$1 $dataset_dir/imagesTr
mv train_boxed/box_masks_$1 $dataset_dir/labelsTr
mv test_boxed/box_images_$1 $dataset_dir/imagesTs
mv test_boxed/box_masks_$1 $dataset_dir/labelsTs

# And delete the old directories so they don't take up space
rm -r train_boxed
rm -r test_boxed
