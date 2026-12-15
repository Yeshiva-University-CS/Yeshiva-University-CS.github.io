import os
from sklearn import model_selection

# This does a train-test split of either MSK tumors or ablation zones
# It then moves them to the nnU-Net dataset that we assume already exists
# Note that if the directory only contains some of the files (because they were separated when dealing with multiple tumors), the script will only split the files it sees and won't throw an error
# The assumption is that you will call it again in the other place where the files are found


def split_data(empty_ids=None, is_ablation=True, max_id=89, test_size=0.3):
    """
    Makes a train-test split of the data
    :empty_ids: The set of IDs that should be ignored when splitting
    :is_ablation: Deprecated. If empty_ids is None, gives tumor IDs if False and Ablations if True
    :max_id: The biggest ID that is present
    :test_size: If float, should be between 0.0 and 1.0 and represent the proportion of the dataset to include in the test split.
        If int, represents the absolute number of test samples.
        If None, it will be set to 0.25.
    :return: Arrays train and test
    """
    if empty_ids is None:
        empty_ids = {89} if is_ablation else {33, 89, 28, 53, 71, 26, 46, 63, 29, 22, 20, 12, 60, 74, 21}
    ids = [x for x in range(1, max_id + 1) if x not in empty_ids]
    train, test = model_selection.train_test_split(ids, test_size=test_size, random_state=43)
    print(f'Base sizes are train {len(train)} and test {len(test)}')
    return train, test


def move_files(train, test, input_dir, output_dir, is_ablation):
    image_type = 'ablation' if is_ablation else 'tumor'

    train_moves = 0
    for train_id in train:
        # The easiest way is by calling glob from shell
        # But, my train test split is in python
        # This seemed like a good way of combining them
        id_str = str(train_id).zfill(2)
        if os.path.exists(os.path.join(input_dir, 'labels', f'{image_type}_0{id_str}.nrrd')):
            # If the file exists for the 0, then move all of them
            os.system(f'cp {input_dir}/images/{image_type}_*{id_str}_0000.nrrd {output_dir}/imagesTr')
            os.system(f'cp {input_dir}/labels/{image_type}_*{id_str}.nrrd {output_dir}/labelsTr')
            train_moves += 1

    print(f'Successfully moved {train_moves} ids')

    test_moves = 0
    for test_id in test:
        id_str = str(test_id).zfill(2)
        if os.path.exists(os.path.join(input_dir, 'labels', f'{image_type}_0{id_str}.nrrd')):
            # If the file exists for the 0, then move all of them
            os.system(f'cp {input_dir}/images/{image_type}_*{id_str}_0000.nrrd {output_dir}/imagesTs')
            os.system(f'cp {input_dir}/labels/{image_type}_*{id_str}.nrrd {output_dir}/labelsTs')
            test_moves += 1
    print(f'Successfully moved {test_moves} ids')


if __name__ == '__main__':
    is_tumor = input("Type 'y' if this is tumor, just hit enter for ablation: ")
    train_ids, test_ids = split_data(is_ablation=not is_tumor)
    input_dir_in = input("Location of input files, like dup_results/tumors: ")
    output_dir_in = input("Location of dataset, like nnUNet_raw/Dataset: ")
    move_files(train_ids, test_ids, input_dir_in, output_dir_in, not is_tumor)
    print("Reminder: You might have to call this script multiple times if they are split")

