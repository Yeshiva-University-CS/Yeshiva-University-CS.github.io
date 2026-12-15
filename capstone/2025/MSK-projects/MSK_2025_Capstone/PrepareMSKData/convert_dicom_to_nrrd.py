import os
import SimpleITK as sitk

def load_dicom(dicom_path):
    """
    Loads a DICOM file as a SimpleITK image
    :param dicom_path: The path of the folder containing the DICOM slices and XML
    """
    reader = sitk.ImageSeriesReader()
    dicom_series = reader.GetGDCMSeriesFileNames(dicom_path)
    reader.SetFileNames(dicom_series)
    return reader.Execute()


def convert_dicom(input_folder, output_folder, suffix='.nrrd'):
    """
    Converts a DICOM image into an NRRD file
    :param input_folder: The path of the folder containing the DICOM slices and XML
    :param output_folder: The path of the folder where the new file should be written
        The new file's name is <folder_name>.<suffix>
        If the new file ends with <suffix> (see next parameter), it is instead interpreted as the full output file
    :param suffix: The suffix of the new file, which determines what type of image it is converted into
        For example, if you specify .nii.gz, it is converted into NIFTI instead
        The type must be supported by SimpleITK
    """

    image = load_dicom(input_folder)

    if output_folder.endswith(suffix):
        output_path = output_folder
    else:
        stripped_input = input_folder.rstrip('/')
        folder_name = os.path.basename(stripped_input)
        output_path = os.path.join(output_folder, folder_name + suffix)

    sitk.WriteImage(image, output_path)


if __name__ == '__main__':  # Demo
    input_name = input('Insert input folder name here: ')
    output_name = input('Insert output folder name here: ')
    convert_dicom(input_name, output_name)