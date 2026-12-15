import SimpleITK as sitk
import centroid
import transformation as transform


def make_bounding_box_clinic(image, center_physical, margin, anterior_negative=False):
    """
    Creates a bounding box crop of an image
    This is the version that doesn't require a mask and is intended for outside use
    :param image: in SimpleITK form that is being sliced
    :param center_physical: the centroid of the tumor in physical space
    :param margin: the physical distance for each side of the box in physical space, in millimeters
        Note that while you could choose any amount, nnU-Net models only exist for tumors for values 40, 50, 60, 70, 90, 110
        And for ablation zones, values 50, 60, 70, 80, 100, 120
    :anterior_negative: Whether or not the script needs to flip an axis at some point
        I'm not entirely sure why this is sometimes needed
        For MSK NRRD data, this is not needed (hence it defaulting to False for this script)
        But for Medical Segmentation Decathlon NIFTI data, this was needed
        If this is set wrong, the bounding box will not contain the tumor
    """

    start_index_physical = [coord - (margin / 2) for coord in center_physical]  # It's half the margin back
    if anterior_negative:  # Adjust for differences in coordinate systems
        start_index_physical[1] += margin

    start_index = transform.world_to_voxel(image, start_index_physical)
    logical_margin = list(transform.distance_world_to_voxel(image, margin))
    # list, so I can modify the margins if necessary

    start_index = [round(x) for x in start_index]

    # We add padding equal to the margin before extracting
    # First, we find the minimum values to pad with
    image_min, _ = sitk.MinimumMaximum(image)

    # Apparently, the way this works is that rather than providing indices, I am telling them how much to pad by
    # Which isn't a terrible design, but it was not at all clear from their documentation
    # I've decided not to pad everything constantly, because it makes it really slow
    start_pad = [-extend if extend < 0 else 0 for extend in start_index]
    image_size = image.GetSize()
    end_pad = [(start + margin) - size if (start + margin) > size else 0
               for start, margin, size in zip(start_index, logical_margin, image_size)]

    padded_image = sitk.ConstantPad(image, start_pad, end_pad, image_min)

    # Now let's convert it into what they are expecting

    padded_start_index = [index + pad for index, pad in zip(start_index, start_pad)]

    output_image = sitk.Extract(padded_image, index=padded_start_index, size=logical_margin)

    return output_image


def make_bounding_box(image, mask, center_physical, margin, anterior_negative=True):
    """
    Creates a bounding box slice of an image
    :param image: in SimpleITK form that is being sliced
    :param mask: the binary mask and label for the image, as a SimpleITK image
    :param center_physical: the center of the tumor in physical space
    :param margin: the physical distance for each side of the box in physical space
    :param anterior_negative: if the image's anterior is naturally negative or not
        I'm not fully certain that this is what's going on and might redefine this later
    :return: a SimpleITK image that only contains the desired region
    """

    start_index_physical = [coord - (margin / 2) for coord in center_physical]  # It's half the margin back
    if anterior_negative:  # Adjust for differences in coordinate systems
        start_index_physical[1] += margin

    start_index = transform.world_to_voxel(image, start_index_physical)
    logical_margin = list(transform.distance_world_to_voxel(image, margin))
    # list, so I can modify the margins if necessary

    start_index = [round(x) for x in start_index]

    # We add padding equal to the margin before extracting
    # First, we find the minimum values to pad with
    image_min, _ = sitk.MinimumMaximum(image)
    mask_min, _ = sitk.MinimumMaximum(mask)

    # Apparently, the way this works is that rather than providing indices, I am telling them how much to pad by
    # Which isn't a terrible design, but it was not at all clear from their documentation
    # I've decided not to pad everything constantly, because it makes it really slow
    start_pad = [-extend if extend < 0 else 0 for extend in start_index]
    image_size = image.GetSize()
    end_pad = [(start + margin) - size if (start + margin) > size else 0
               for start, margin, size in zip(start_index, logical_margin, image_size)]

    padded_image = sitk.ConstantPad(image, start_pad, end_pad, image_min)
    padded_mask = sitk.ConstantPad(mask, start_pad, end_pad, mask_min)

    # print(f'Center physical is {center_physical}')
    # print(f'Start physical is {start_index_physical}')

    # Now let's convert it into what they are expecting

    padded_start_index = [index + pad for index, pad in zip(start_index, start_pad)]

    output_image = sitk.Extract(padded_image, index=padded_start_index, size=logical_margin)
    output_mask = sitk.Extract(padded_mask, index=padded_start_index, size=logical_margin)

    return output_image, output_mask


def main():
    """Example usage. Replace downloads with your choice of output directory"""

    downloads = 'C://Users/shimm/Downloads/'

    image = sitk.ReadImage(f"{downloads}/lung_001_0000.nii.gz")  # Load the original image
    mask = sitk.ReadImage(f"{downloads}/lung_001.nii.gz")  # Load the mask

    world_point = centroid.calculate_mask_center_physical_space(mask)

    output_image, output_mask = make_bounding_box(image, mask, world_point, 50)

    # Save the modified image
    sitk.WriteImage(output_image, f"{downloads}lung_001_image_bbox.nii.gz")
    sitk.WriteImage(output_mask, f"{downloads}lung_001_mask_bbox.nii.gz")


if __name__ == "__main__":
    main()
