import os
import shutil

# This script prepares MSK data for nnU-Net
# It assumes that the directories below don't already exist, and throws an error if they do (so as not to accidentally overwrite data)
# It also identifies and separates tumors and ablations with more than one tumor/ablation to be dealt with separately
# NOTE: This script was too narrow in focus. A new script has been made, preprocess_msk_data.py, that should be used instead

# Defining these dirs here, globally
tumor_image_dir = "tumors/images"
tumor_label_dir = "tumors/labels"
ablation_image_dir = "ablations/images"
ablation_label_dir = "ablations/labels"
multi_tumor_dir = "multi/tumor"
multi_ablation_dir = "multi/ablation"


def filter_msk_data(input_dir):
    print('Warning: This script is deprecated. Use preprocess_msk_data.py instead')
    # I've decided that it should throw an error if these already exist
    os.makedirs(tumor_image_dir)
    os.makedirs(tumor_label_dir)
    os.makedirs(ablation_image_dir)
    os.makedirs(ablation_label_dir)
    os.makedirs(multi_tumor_dir)
    os.makedirs(multi_ablation_dir)

    subjects = os.listdir(input_dir)
    num_tumor_ids = 0
    num_ablation_ids = 0
    num_tumor_scans = 0
    num_ablation_scans = 0
    missing_tumor_ids = set()
    missing_ablation_ids = set()
    for subject in subjects:
        if "subj" in subject:  # They should all be, but just in case
            subj_num = subject[4:6]
            subj_path = os.path.join(input_dir, subject)
            (new_tumor_ids, new_tumor_scans), (new_ablation_ids, new_ablation_scans) = \
                process_subject(subj_path, subj_num)
            num_tumor_ids += new_tumor_ids
            num_tumor_scans += new_tumor_scans
            num_ablation_ids += new_ablation_ids
            num_ablation_scans += new_ablation_scans
            if new_tumor_ids == 0:
                missing_tumor_ids.add(subj_num)
            if new_ablation_ids == 0:
                missing_ablation_ids.add(subj_num)
    print("Script completed successfully")
    print(f"Result is {num_tumor_ids} tumor ids with {num_tumor_scans} scans")
    if not len(missing_tumor_ids) == 0:
        print(f"Missing tumor ids are {missing_tumor_ids}")
    print(f"Result is {num_ablation_ids} ablation ids with {num_ablation_scans} scans")
    if not len(missing_ablation_ids) == 0:
        print(f"Missing ablation ids are {missing_ablation_ids}")


def process_subject(subj_path, subj_num):
    pre_dir = os.path.join(subj_path, 'pre')
    post_dir = os.path.join(subj_path, 'post')
    pre_results = process_tumor_or_ablation(pre_dir, 'pre', subj_num)
    post_results = process_tumor_or_ablation(post_dir, 'post', subj_num)
    return pre_results, post_results


def process_tumor_or_ablation(image_dir, image_type, subj_num, version_letter=''):
    """
    Processes the tumor or ablation, moving it to the new dir, renaming it, and giving to Moshe if necessary
    :param image_dir: the subject directory where the image and label are found
    :param image_type: 'pre' or 'post', where pre means tumor and post means ablation
    :param subj_num: the two or three-digit number, a string, that identifies this subject
    :param version_letter: if this is a single version, the letter that identifies it, blank otherwise
    :return: a tuple of (number_of_ids, number_of_scans)
    number_of_ids is 0 if the dir is empty, 1 otherwise
    """
    # First, make sure it contains nrrd files
    # If there is no version letter, it's blank, so there is no problem doing this
    image_name = f'{image_type}_subj{subj_num}{version_letter}.nrrd'
    label_name = f'{image_type}_subj{subj_num}{version_letter}_seg.nrrd'
    image_file = os.path.join(image_dir, image_name)
    label_file = os.path.join(image_dir, label_name)

    # If the files exist, we extract them
    if os.path.exists(image_file) and os.path.exists(label_file):
        new_image_name, new_label_name = get_nrrd_names(subj_num, image_type == 'pre')
        # We move them, and then rename them, first with the image
        image_dest = tumor_image_dir if image_type == 'pre' else ablation_image_dir
        move_and_rename_file(image_name, new_image_name, image_file, image_dest)

        # Now again with the label
        label_dest = tumor_label_dir if image_type == 'pre' else ablation_label_dir
        move_and_rename_file(label_name, new_label_name, label_file, label_dest)
        return 1, 1  # Since we have one file with 1 itself
    else:  # If not, we hand it off to Moshe
        dest_root = multi_tumor_dir if image_type == 'pre' else multi_ablation_dir
        dest_folder = os.path.join(dest_root, subj_num)  # So, folder/06/a, for example
        subscans = [folder for folder in os.listdir(image_dir) if 'subj' in folder]
        num_subscans = len(subscans)
        if num_subscans == 1:
            # Then it's not really a multi scan
            subversion = subscans[0][-1]  # Make sure this is correct
            subdir = os.path.join(image_dir, subscans[0])
            return process_tumor_or_ablation(subdir, image_type, subj_num, subversion)
            # No count, because we'll do it on the inside
        elif num_subscans == 0:
            # Then, the dir is actually empty
            # In which case, we return failure
            return 0, 0
        else:  # Then it's a real multiscan
            successful_scans = 0
            for folder in subscans:
                successful_scans += process_multi_scan(folder, os.path.join(image_dir, folder), dest_folder)
            return 1, num_subscans


def process_multi_scan(scan_name, scan_dir, dest_folder):
    # So, we make a new folder based on the name
    # Then we take the important files, move them, and rename them
    iteration_letter = scan_name[-1]  # I'm assuming no more than 26 per patient ever
    iteration_dir = os.path.join(dest_folder, iteration_letter)
    is_tumor = scan_name[:3] == 'pre'
    subj_num = scan_name[-3:-1]
    image_name = f'{scan_name}.nrrd'
    label_name = f'{scan_name}_seg.nrrd'
    image_file = os.path.join(scan_dir, image_name)
    label_file = os.path.join(scan_dir, label_name)
    if not os.path.exists(image_file) or not os.path.exists(label_file):
        print(f'Problem with {scan_name}')
        return 0
    # NOTE: You will need to replace these with the real version if Moshe tells you the format
    new_image_name, new_label_name = get_nrrd_names(subj_num, is_tumor)
    # First we move the image, then the label
    move_and_rename_file(image_name, new_image_name, image_file, iteration_dir)
    move_and_rename_file(label_name, new_label_name, label_file, iteration_dir)
    # Now it should be in its new place. Yay!
    return 1


# Given a number and type, get the new image names
def get_nrrd_names(subj_num, is_tumor):
    type_name = 'tumor' if is_tumor else 'ablation'
    subj_num_3_digit = subj_num.zfill(3)
    return f'{type_name}_{subj_num_3_digit}_0000.nrrd', f'{type_name}_{subj_num_3_digit}.nrrd',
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
