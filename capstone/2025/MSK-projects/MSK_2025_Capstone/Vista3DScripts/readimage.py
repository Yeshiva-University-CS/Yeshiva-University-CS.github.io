import SimpleITK as sitk
import numpy as np


image = sitk.ReadImage("Vista3DScripts/tumor_065_0000_seg.nii.gz")
array = sitk.GetArrayFromImage(image)
array = np.round(array).astype(np.int32)

img = sitk.GetImageFromArray(array)
img.CopyInformation(image)
sitk.WriteImage(img, "tst.nii.gz")
print(np.unique(array))