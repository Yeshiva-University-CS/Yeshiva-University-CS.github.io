import os

import SimpleITK as sitk

# So, first, we find the locations of the files, both roots
# Given them, we traverse through each one
# All the effort done to figure out malignancy was wasted, because it turns out we don't care
# So, go through each one, so long as we are <1000 IDs granted
# We find its regular image. If there is more than one, we keep the one with more files in its repo
# We then take the image, convert it to NIFTI, and save it
# Next, we look at the labels
# For each ID, we take only the files that include "segmentation"
# We load them into sitk
# We add them all together inside of SimpleITK, because I'm worried that they might be of different sizes and SITK can probably deal with it better
# We make sure that they are the same size as the original image. If not, I'll have to deal with that
# Now, we convert it into numpy
# We calculate the highest value in the image. That's the number of raters we have
# If the answer is 0 (possible but I'm skeptical), then we return and don't save anything
# For each point, we replace 0.5n or higher with 1, and less than that with 0
# Then we convert it back into SimpleITK, using the spacing and origin of the original image
# Finally, we save both of them
# We give them an ID, increasing the number of the next one, stopping if it reaches 1000


def prepare_lidc(images_root, labels_root, destination_folder, max_id=999):
    # Note: This saves all images in the train dir
    # You need to do your own train/test split later
    # First we make the dirs if they don't already exist
    images_dest = os.path.join(destination_folder, 'imagesTr')
    masks_dest = os.path.join(destination_folder, 'labelsTr')
    os.makedirs(images_dest, exist_ok=True)
    os.makedirs(masks_dest, exist_ok=True)

    next_id = 1
    # I'm actually going to deal with the label first, because that's how we decide things
    for lidc_id in os.listdir(labels_root):
        if 'LIDC' not in lidc_id:  # Don't include the license
            continue
        image_path = os.path.join(images_root, lidc_id)
        label_path = os.path.join(labels_root, lidc_id)
        
        # First, let's get the image
        image = find_and_convert_image(image_path)

        # Now, let's get the mask
        mask = find_and_combine_mask(label_path, image)
        if not mask:
            print(f'Skipping {lidc_id} because it has multiple paths that are hard to interpret, or else uneven spacing broke the mask')
            continue

        # Now we save it
        nnunet_id = str(next_id).zfill(3)
        next_id += 1
        # We have to set out own IDs, because their IDs go past 1000, and nnU-Net only supports 3 digits
        # But since we have fewer labels than that, we can still fit the numbers we are using
        image_name = f'lung_{nnunet_id}_0000.nii.gz'
        mask_name = f'lung_{nnunet_id}.nii.gz'
        sitk.WriteImage(image, os.path.join(images_dest, image_name))
        sitk.WriteImage(mask, os.path.join(masks_dest, mask_name))

        print(f'Successfully converted image {nnunet_id} (originally {lidc_id})')

        if next_id > max_id:
            # This shouldn't happen, because there aren't that many labels
            # Unless I specifically choose a low number
            print(f'Returning early, because saved {max_id} images')
            return


def find_and_convert_image(image_path):
    """
    Given an image_path, find the image inside of it and convert it to NIFTI
    Returns that image in SimpleITK
    """
    full_paths = (os.path.join(image_path, possible_path) for possible_path in os.listdir(image_path))
    path_results = [find_and_evaluate_path(possible_path) for possible_path in full_paths]
    dicom_path = max(path_results, key=lambda results: results[1])[0]

    reader = sitk.ImageSeriesReader()
    dicom_series = reader.GetGDCMSeriesFileNames(dicom_path)
    reader.SetFileNames(dicom_series)
    return reader.Execute()


def find_and_evaluate_path(image_path):
    """
    Given image_path, it finds the files within it, as well as the number
    Returns full_path, num_files
    """
    full_path = skip_directory(image_path)
    assert full_path
    num_files = len(os.listdir(full_path))
    return full_path, num_files


def skip_directory(path):
    """
    Given a path that you know has a single directory leading from it, but not what it is
    Returns the path with that directory, or False if there are multiple paths
    """
    sub_paths = os.listdir(path)
    # assert len(sub_paths) == 1  # If there are, this makes it more complicated
    # And this function can't be used
    return False if len(sub_paths) != 1 else os.path.join(path, sub_paths[0])


def find_and_combine_mask(mask_path, image, consensus_fraction=0.5):
    """
    Given mask_path, it finds the masks, combines them, and returns them
    Returns false if there are multiple paths, in which case we are skipping this
    Because I don't know how to interpret it
    consensus_fraction is made changeable if you want
    """
    # First, we get them
    full_path = skip_directory(mask_path)
    if not full_path:
        return False
    for path in os.listdir(full_path):
        if 'Segmentation' in path:
            assert len(os.listdir(os.path.join(full_path, path))) == 1
    segmentation_files = (os.path.join(full_path, path, '1-1.dcm') for path in os.listdir(full_path) if 'Segmentation' in path)
    masks = (sitk.ReadImage(mask) for mask in segmentation_files)
    aligned_masks = [align_mask(mask, image) for mask in masks]
    assert len(aligned_masks) > 0

    # Now, it's time to combine them
    combined_mask = sitk.NaryAdd(aligned_masks)  # hopefully, this works

    # Now, we need to do the numpy part
    combined_array = sitk.GetArrayFromImage(combined_mask)
    num_radiologists = combined_array.max()  # The max value should say how many did things here
    boolean_array = (combined_array >= num_radiologists * consensus_fraction).astype(int)

    # Since SimpleITK makes it stupidly difficult to detect spacing problems, it might be simpler to notice that the mask is broken
    if 0 not in boolean_array:
        return False

    consensus_mask = sitk.GetImageFromArray(boolean_array)
    consensus_mask.CopyInformation(combined_mask)  # To keep the spacing information
    consensus_mask = sitk.Cast(consensus_mask, sitk.sitkUInt8)

    return consensus_mask


def align_mask(mask, image):
    """
    Aligns mask to reference image, so that all the masks can combine and be used with the image later
    """
    resampler = sitk.ResampleImageFilter()
    resampler.SetReferenceImage(image)
    resampler.SetInterpolator(sitk.sitkNearestNeighbor)
    resampler.SetDefaultPixelValue(0)
    resampler.SetOutputPixelType(sitk.sitkUInt8)

    return resampler.Execute(mask)


# Runs the script with a given images and labels root
# You can call the function yourself given your own root
if __name__ == '__main__':
    # Run script
    IMAGES_ROOT = '/data/REDACTED/coding/finetune/lidc_lung/TCIA_LIDC-IDRI_20200921/LIDC-IDRI'
    LABELS_ROOT = '/data/REDACTED/coding/finetune/lidc_lung/LIDC-IDRI-StandardizedRepresentation-March2020-manifest/LIDC-IDRI'
    NNUNET_DIR = os.path.join(os.environ['nnUNet_raw'], 'Dataset551_LIDC')
    prepare_lidc(IMAGES_ROOT, LABELS_ROOT, NNUNET_DIR) # , max_id=1)

