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

def copy_and_process(root_dir, output_root):
    for root, dirs, files in os.walk(root_dir):
        for filename in files:
            if filename.endswith('_seg.nii.gz'):
                # Get the full file path
                source_file = os.path.join(root, filename)

                # Process the file
                processed_image = load_and_process_nii_file(source_file)
                if processed_image is not None:
                    # Get the relative path from the root directory
                    relative_path = os.path.relpath(root, root_dir)

                    # Strip the last directory in the path (e.g., 'ablation_080_0000')
                    stripped_path = os.path.dirname(relative_path)

                    # Use the top-level path and create the output path
                    dest_dir = os.path.join(output_root, stripped_path)

                    # Create the destination directory if it does not exist
                    os.makedirs(dest_dir, exist_ok=True)

                    # Adjust the filename: remove '_seg' and '_0000' and change to '.nrrd'
                    new_filename = filename.replace('_seg.nii.gz', '').replace('_0000', '') + '.nrrd'

                    # Construct the target file path
                    target_file = os.path.join(dest_dir, new_filename)

                    # Save the processed image as .nrrd
                    sitk.WriteImage(processed_image, target_file)

                    print(f"Processed and copied: {source_file} -> {target_file}")


if __name__ == '__main__':
	# Define root directories for source and output
	input_root_dir = input("Input directory of VISTA-3D output here: ")
	output_root_dir = input("Input the output directory of this script here: ")

	#input_root_dir = '/data/REDACTED/VISTA/vista3d/models/prediction/decathlon_110mm'
	#output_root_dir = '/data/REDACTED/VISTA/results'

	# Start processing
	copy_and_process(input_root_dir, output_root_dir)
