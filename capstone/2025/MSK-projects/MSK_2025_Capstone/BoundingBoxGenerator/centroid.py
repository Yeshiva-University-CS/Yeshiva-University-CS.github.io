import SimpleITK as sitk
import numpy as np

"""
@params: img: the mask (label) image read into SimpleITK
@returns: the center of the mask in voxel space as a tuple (x,y,z)
"""
def calculate_mask_center_voxel_space(img):
    mask_np = sitk.GetArrayFromImage(img)
    tumor_voxels = np.argwhere(mask_np == 1)
    centroid = tumor_voxels.mean(axis=0)
    

    centroid = centroid[::-1] # reverse the order of the array to match the order of the voxel space Generated in x,y,z

    return tuple(centroid) # generated in x,y,z

"""
@params: img: the mask (label) image read into SimpleITK
@returns: the center of the mask in physical space as a tuple (x,y,z)
"""
def calculate_mask_center_physical_space(img):
    label_stats = sitk.LabelShapeStatisticsImageFilter()
    label_stats.Execute(img)

    label = 1 

    return (label_stats.GetCentroid(label)) # generated in x,y,z


def main():# Example usage
    img = sitk.ReadImage("BoundingBoxGenerator\data\lung_066_label.nii.gz")
    print(calculate_mask_center_voxel_space(img))
    print(calculate_mask_center_physical_space(img))

if __name__ == "__main__":
    main()

