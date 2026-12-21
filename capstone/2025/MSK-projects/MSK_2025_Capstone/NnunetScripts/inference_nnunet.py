from nnunetv2.paths import nnUNet_results
from nnunetv2.inference.predict_from_raw_data import nnUNetPredictor
from nnunetv2.utilities.dataset_name_id_conversion import convert_id_to_dataset_name
import os
import nnunet_conversion

# This script will not work until you set up the nnUNet paths
# https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/setting_up_paths.md
# Specifically, nnUNet_results
# If you are doing it on a research server, set it to /data/REDACTED/nnunet_files/nnUNet_results


def predict_files(input_names, output_names, model_number, gpu=0):
    """
    :param input_names: A list of locations of the file you are passing in
        Make sure that if the model expects a bounding box, the image is of a bounding box
        The files must be the type expected by the model, .nrrd if on MSK data
    :param output_names: A list of locations where the output should be created
        The output files must include a directory in the filename (such as ./foo)
        Because they call makedirs on it at some point
        For this, the files must NOT end with .nrrd or the like, because nnU-Net adds the suffix automatically
        So, if you ask for label_5.nrrd, you will end up with label_5.nrrd.nrrd
    :param model_number: Which model you are using, by number
        Note that the tumor numbers are 555 + the bounding box margin
        While the ablation numbers are 557 + the margin
        A margin of 0 means no bounding box
    :param gpu: Which gpu you are running the script on
    """

    if nnUNet_results is None:
        raise RuntimeError("Environment variable nnUNet_results hasn't been set. Read more here: "
                           "https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/setting_up_paths.md")

    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)

    model_location = get_model_location(model_number)

    predictor = nnUNetPredictor()
    # noinspection PyTypeChecker
    predictor.initialize_from_trained_model_folder(model_location, (0, 1, 2, 3, 4))
    predictor.predict_from_files([[name] for name in input_names], output_names)

    # For some reason, inference generates some extra files
    # I'm deleting them before they confuse anyone
    output_dir = os.path.dirname(output_names[0])
    os.remove(os.path.join(output_dir, 'dataset.json'))
    os.remove(os.path.join(output_dir, 'plans.json'))
    os.remove(os.path.join(output_dir, 'predict_from_raw_data_args.json'))


def predict_preloaded_image(images, model_number, gpu=0):
    """
    nnU-Net inference if you already have an image preloaded into SimpleITK
    :param images: An iterable of SimpleITK images
        If the model expects bounding boxes, these images must be bounding boxes
    :param model_number: Which model you are using, by number
        Note that the tumor numbers are 555 + the bounding box margin
        While the ablation numbers are 557 + the margin
        A margin of 0 means no bounding box
    :param gpu: Which gpu you are running the script on
    :return: A list of SimpleITK image segmentations, one per input image
    """
    if nnUNet_results is None:
        raise RuntimeError("Environment variable nnUNet_results hasn't been set. Read more here: "
                           "https://github.com/MIC-DKFZ/nnUNet/blob/master/documentation/setting_up_paths.md")

    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)

    model_location = get_model_location(model_number)

    nnunet_images = (nnunet_conversion.simpleitk_to_nnunet(image) for image in images)
    image_arrays = [image[0] for image in nnunet_images]
    image_properties = [image[1] for image in nnunet_images]

    predictor = nnUNetPredictor()
    # noinspection PyTypeChecker
    predictor.initialize_from_trained_model_folder(model_location, (0, 1, 2, 3, 4))
    results = predictor.predict_from_list_of_npy_arrays(
        image_or_list_of_images=image_arrays,
        segs_from_prev_stage_or_list_of_segs_from_prev_stage=None,
        properties_or_list_of_properties=image_properties,
        truncated_ofname=None
    )
    # Note: I'm pretty sure, but not certain, that results only returns the numpy array, not the properties
    # If something breaks, this is why
    # Since I don't currently have the access to test it
    return [nnunet_conversion.nnunet_to_simpleitk(image, properties)
            for image, properties in zip(results, image_properties)]


def get_model_location(model_number):
    dataset_name = convert_id_to_dataset_name(model_number)
    return os.path.join(nnUNet_results, dataset_name, 'nnUNetTrainer__nnUNetPlans__3d_fullres')


if __name__ == "__main__":  # Demo
    inputs = [
        '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/imagesTs/tumor_006_0000.nrrd', 
        '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/imagesTs/tumor_007_0000.nrrd']
    outputs = ['./cool_file_6', './cool_file_7']
    model_num = 595
    predict_files(inputs, outputs, model_num)
