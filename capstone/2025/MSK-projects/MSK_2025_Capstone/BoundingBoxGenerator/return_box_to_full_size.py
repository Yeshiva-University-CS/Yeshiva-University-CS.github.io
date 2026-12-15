import SimpleITK as sitk


def uncrop_mask_files(mask_path, image_path, output_path):
    """
    Given a bounding box mask, likely created by an nnU-Net model
    Change it to be full-sized, with the same dimensions as the reference image
    Extra space replaced by zeros
    :param mask_path: Path to bounding box mask file
    :param image_path: Path to full-sized reference image file
    :param output_path: Path to where full-sized mask will be written
    """
    mask_sitk = sitk.ReadImage(mask_path)
    image_sitk = sitk.ReadImage(image_path)
    uncropped_mask = uncrop_mask(mask_sitk, image_sitk)
    sitk.WriteImage(uncropped_mask, output_path)


def uncrop_mask(mask, reference_image):
    """
    Given a bounding box mask, likely created by an nnU-Net model
    Change it to be full-sized, with the same dimensions as the reference image
    Extra space replaced by zeros
    :param mask: Bounding box mask SimpleITK image
    :param reference_image: Full-size reference SimpleITK image
    """
    resampler = sitk.ResampleImageFilter()
    resampler.SetReferenceImage(reference_image)
    resampler.SetInterpolator(sitk.sitkNearestNeighbor)
    resampler.SetDefaultPixelValue(0)

    return resampler.Execute(mask)


if __name__ == '__main__':  # A demo of using this
    mask_input = input("Give mask file location: ")
    image_input = input('Give reference image file location: ')
    uncrop_mask_files(mask_input, image_input, "uncropped_mask.nrrd")