import os
import shutil
import SimpleITK as sitk
import numpy as np

def load_and_process_nii_file(source_file):
    try:
        # Load the image
        image = sitk.ReadImage(source_file)
        array = sitk.GetArrayFromImage(image)
        array = np.round(array).astype(np.int32)
        print(f"Processing {source_file}")
        print(f"Image dimensions: {image.GetSize()}")
        print(f"Array shape: {array.shape}")
        print(f"Data type: {array.dtype}")

        if np.isnan(array).any():
            print("Warning: NaN values detected in the array")

        unique_values = np.unique(array)
        print(f"Unique values: {unique_values}")

        # Replace all 23's with 1's
        array[array == 23] = 1

        unique_values = np.unique(array)
        print(f"Unique values after transform: {unique_values}")
        # Convert back to SimpleITK image
        processed_image = sitk.GetImageFromArray(array)
        processed_image.CopyInformation(image)

        return processed_image
    
    except Exception as e:
        print(f"Error processing {source_file}: {e}")
        return None

# Original and '_array' directories
source_dirs = [
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_40mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_50mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_60mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_70mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_90mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_110mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/tumor_0mm',

    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_50mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_60mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_70mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_80mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_100mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_120mm',
    '/data/REDACTED/VISTA/vista3d/models/prediction/ablation_0mm',



]

# Corresponding destination directories
destination_dirs = [
    '/data/REDACTED/VISTA/results/point_click_tumor_40mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_50mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_60mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_70mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_90mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_110mm',
    '/data/REDACTED/VISTA/results/point_click_tumor_0mm',

    '/data/REDACTED/VISTA/results/point_click_ablation_50mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_60mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_70mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_80mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_100mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_120mm',
    '/data/REDACTED/VISTA/results/point_click_ablation_0mm',

]
if len(source_dirs) != len(destination_dirs):
    raise ValueError("Source and dest dir len must be equal")
# Ensure all destination directories exist
for dir in destination_dirs:
    if not os.path.exists(dir):
        os.makedirs(dir)

# Loop through each source directory and corresponding destination directories
for source_dir, dest_dir in zip(source_dirs, destination_dirs):
    for root, dirs, files in os.walk(source_dir):
        for filename in files:
            # Check if the file ends with '_seg.nii.gz'
            if filename.endswith('_seg.nii.gz'):
                # Get the full file path
                source_file = os.path.join(root, filename)

                # Construct the new filename by removing the '_seg' part
                new_filename = filename.replace('_0000_seg', '')

                # Process the file
                processed_image = load_and_process_nii_file(source_file)
                if processed_image is not None:
                    # Build the target path in the results directory
                    target_file = os.path.join(dest_dir, new_filename)

                    # Copy the processed file to the appropriate 'results' directory
                    sitk.WriteImage(processed_image, target_file)

                    print(f"Copied and processed: {filename} -> {new_filename} in {dest_dir}")
