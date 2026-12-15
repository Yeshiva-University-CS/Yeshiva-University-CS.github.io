import os
import shutil

# This script prepares MSK data for nnU-Net
# It also identifies and separates tumors and ablations with more than one tumor/ablation to be dealt with separately
# After this, use a modified version of duplicate_combiner and create_bounding_box_scans
# Then use train_test_split


def filter_msk_data(input_dir, output_dir=".", scan_dir='post'):
    """
    Filters multi-lesion images from single-lesion images
    Note that single images and lables are in output_dir/images and output_dir/labels
    Multi-lesions are found in output_dir/multi
    In multi, each 2-digit ID with multi-lesions gets its own directory, and each version letter inside of that
    :param input_dir: Where the files are currently, in MSK format
        It assumes that each subject is called subjXX, where XX is a 2-digit ID, with arbitrary stuff afterwards
        Inside, each subject has a pre and a post directory (which I call its type), along with maybe some others
        In each of those, it contains the following format: f'{image_type}_subj{subj_num}{version_letter}.nrrd'
        And for the lable: f'{image_type}_subj{subj_num}{version_letter}_seg.nrrd'
        Version letter is blank if there's only one version
        If there is more than one file, then instead we have the following format subdirectories: {image_type}_subj{subj_num}{version_letter}
        They each contain a label and image like the above format
    :param output_dir: Where the output files are written
    :param scan_dir: Which directory within each subject you are looking for
        pre contains tumors, post contains ablation zones, there may be others
        If you would like to use a different path, modify process_lesion accordingly
    :return: Any IDs that don't have data, so you can tell train_test_split to ignore them
    """

    image_dir = os.path.join(output_dir, 'images')
    label_dir = os.path.join(output_dir, 'labels')
    multi_dir = os.path.join(output_dir, 'multi')
    os.makedirs(image_dir, exist_ok=True)
    os.makedirs(label_dir, exist_ok=True)
    os.makedirs(multi_dir, exist_ok=True)

    subjects = os.listdir(input_dir)
    num_ids = 0
    num_scans = 0
    missing_ids = set()
    for subject in subjects:
        if "subj" in subject:  # They should all be, but just in case
            subj_num = subject[4:6]
            subj_path = os.path.join(input_dir, subject, scan_dir)
            (new_ids, new_scans) = process_lesion(subj_path, scan_dir, subj_num, image_dir, label_dir, multi_dir)
            num_ids += new_ids
            num_scans += new_scans
            if new_ids == 0:
                missing_ids.add(subj_num)
    print("Script completed successfully")
    print(f"Result is {num_ids} ids with {num_scans} scans")
    if not len(missing_ids) == 0:
        print(f"Missing tumor ids are {missing_ids}")
    return missing_ids


def process_lesion(subject_dir, image_type, subj_num, image_dir, label_dir, multi_dir, version_letter=''):
    """
    Processes the tumor or ablation, moving it to the new dir, renaming it, and giving to Moshe if necessary
    :param image_dir: the subject directory where the image and label are found
    :param image_type: 'pre' or 'post', where pre means tumor and post means ablation
        Other types might also exist
    :param subj_num: the two or three-digit number, a string, that identifies this subject
    :param version_letter: if this is a single version, the letter that identifies it, blank otherwise
    :return: a tuple of (number_of_ids, number_of_scans)
    number_of_ids is 0 if the dir is empty, 1 otherwise
    """
    # TODO: Double-check that nothing beyond pre or post is supported, because it might be
    # First, make sure it contains nrrd files
    # If there is no version letter, it's blank, so there is no problem doing this
    image_name = f'{image_type}_subj{subj_num}{version_letter}.nrrd'
    label_name = f'{image_type}_subj{subj_num}{version_letter}_seg.nrrd'
    image_file = os.path.join(subject_dir, image_name)
    label_file = os.path.join(subject_dir, label_name)

    # If the files exist, we extract them
    if os.path.exists(image_file) and os.path.exists(label_file):
        new_image_name, new_label_name = get_nrrd_names(subj_num)
        # We move them, and then rename them, first with the image
        move_and_rename_file(image_name, new_image_name, image_file, image_dir)

        # Now again with the label
        move_and_rename_file(label_name, new_label_name, label_file, label_dir)
        return 1, 1  # Since we have one file with 1 itself
    else:  # If not, we hand it off to Moshe
        subscans = [folder for folder in os.listdir(subject_dir) if 'subj' in folder]
        num_subscans = len(subscans)
        if num_subscans == 1:
            # Then it's not really a multi scan
            subversion = subscans[0][-1]
            subdir = os.path.join(subject_dir, subscans[0])
            return process_lesion(subdir, image_type, subj_num, image_dir, label_dir, multi_dir, subversion)
            # No count, because we'll do it on the inside
        elif num_subscans == 0:
            # Then, the dir is actually empty
            # In which case, we return failure
            return 0, 0
        else:  # Then it's a real multiscan
            dest_folder = os.path.join(multi_dir, subj_num)  # So, folder/06/a, for example
            successful_scans = 0
            for folder in subscans:
                successful_scans += process_multi_scan(folder, os.path.join(subject_dir, folder), dest_folder)
            return 1, successful_scans


def process_multi_scan(scan_name, scan_dir, dest_folder):
    # So, we make a new folder based on the name
    # Then we take the important files, move them, and rename them
    iteration_letter = scan_name[-1]  # I'm assuming no more than 26 per patient ever
    iteration_dir = os.path.join(dest_folder, iteration_letter)
    subj_num = scan_name[-3:-1]
    image_name = f'{scan_name}.nrrd'
    label_name = f'{scan_name}_seg.nrrd'
    image_file = os.path.join(scan_dir, image_name)
    label_file = os.path.join(scan_dir, label_name)
    if not os.path.exists(image_file) or not os.path.exists(label_file):
        print(f'Problem with {scan_name}')
        return 0
    new_image_name, new_label_name = get_nrrd_names(subj_num)
    # First we move the image, then the label
    move_and_rename_file(image_name, new_image_name, image_file, iteration_dir)
    move_and_rename_file(label_name, new_label_name, label_file, iteration_dir)
    # Now it should be in its new place. Yay!
    return 1


def get_nrrd_names(subj_num: str):
    """
    Given a number, get the new image names
    :param subj_number: 2 or 3 digit ID number string
    """
    subj_num_3_digit = subj_num.zfill(3)
    return f'lung_{subj_num_3_digit}_0000.nrrd', f'lung_{subj_num_3_digit}.nrrd',
    # It's still nrrd, we can't forget that


def move_and_rename_file(file_name, new_name, file_path, new_dir):
    os.makedirs(new_dir, exist_ok=True)  # Since many times this won't be necessary
    shutil.copy(file_path, new_dir)
    new_image_path = os.path.join(new_dir, file_name)
    renamed_image_path = os.path.join(new_dir, new_name)
    os.rename(new_image_path, renamed_image_path)


if __name__ == '__main__':
    input_location = input("Location of ablation input: ")
    filter_msk_data(input_location)
