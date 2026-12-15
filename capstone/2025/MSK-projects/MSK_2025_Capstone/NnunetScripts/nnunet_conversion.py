import SimpleITK as sitk
import numpy as np

# This file contains utilities to convert files in and out of nnU-Net's format
# Since, annoyingly, nnU-Net doesn't have them built-in
# I had to cannibalize their code


def simpleitk_to_nnunet(image):
    """
    Converts a SimpleITK image into the nnU-Net equivalent
    :param image: SimpleITK image
    :return: numpy array of image, nnU-Net information dict
    """
    spacing = image.GetSpacing()
    origin = image.GetOrigin()
    direction = image.GetDirection()
    npy_image = sitk.GetArrayFromImage(image)
    if npy_image.ndim == 2:
        # 2d
        npy_image = npy_image[None, None]
        max_spacing = max(spacing)
        spacing_for_nnunet = (max_spacing * 999, *list(spacing)[::-1])
    elif npy_image.ndim == 3:
        # 3d, as in original nnunet
        npy_image = npy_image[None]
        spacing_for_nnunet = list(spacing)[::-1]
    elif npy_image.ndim == 4:
        # 4d, multiple modalities in one file
        spacing_for_nnunet = list(spacing)[::-1][1:]
        pass
    else:
        raise RuntimeError(f"Unexpected number of dimensions: {npy_image.ndim} in image")

    spacing_for_nnunet = list(np.abs(spacing_for_nnunet))
    nnunet_dict = {
        'sitk_stuff': {
            # this saves the sitk geometry information. This part is NOT used by nnU-Net!
            'spacing': spacing,
            'origin': origin,
            'direction': direction
        },
        # the spacing is inverted with [::-1] because sitk returns the spacing in the wrong order lol. Image arrays
        # are returned x,y,z but spacing is returned z,y,x. Duh.
        'spacing': spacing_for_nnunet
    }
    return npy_image, nnunet_dict


def nnunet_to_simpleitk(nnunet_image, nnunet_dict=None):
    """
    Converts an nnU-Net format image back into SimpleITK
    :param nnunet_image: numpy array containing image
    :param nnunet_dict: dictionary that comes with the image
        If None, assumed that image is a tuple containing both
    :return: SimpleITK image
    """
    if nnunet_dict is None:
        assert len(nnunet_image) == 2
        nnunet_dict = nnunet_image[1]
        nnunet_image = nnunet_image[0]

    if nnunet_image.ndim == 4 and nnunet_image.shape[0] == 1:
        # This happened in my test example
        # It could be that their segmentations never have this problem...
        nnunet_image = np.squeeze(nnunet_image, 0)

    # assert nnunet_image.ndim == 3, ('segmentation must be 3d. If you are exporting a 2d segmentation, please provide '
    #                                 'it as shape 1,x,y')
    output_dimension = len(nnunet_dict['sitk_stuff']['spacing'])
    assert 1 < output_dimension < 4
    if output_dimension == 2:
        nnunet_image = nnunet_image[0]

    itk_image = sitk.GetImageFromArray(
        nnunet_image.astype(np.uint8 if np.max(nnunet_image) < 255 else np.uint16, copy=False)
    )
    itk_image.SetSpacing(nnunet_dict['sitk_stuff']['spacing'])
    itk_image.SetOrigin(nnunet_dict['sitk_stuff']['origin'])
    itk_image.SetDirection(nnunet_dict['sitk_stuff']['direction'])
    return itk_image


# Demo moving it back and forth
if __name__ == '__main__':
    image_name = '../BoundingBoxGenerator/data/lung_066_label.nii.gz'
    original_image = sitk.ReadImage(image_name)
    nnunet_im = simpleitk_to_nnunet(original_image)
    final_image = nnunet_to_simpleitk(nnunet_im)
    # It changes types, so I need to cast back for the comparison to work
    assert final_image == original_image
