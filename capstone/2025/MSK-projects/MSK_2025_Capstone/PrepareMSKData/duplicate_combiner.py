import os
import sys
import json
import numpy as np
import SimpleITK as sitk
from collections import defaultdict

sys.path.append("/data/REDACTED/MSK_Capstone/BoundingBoxGenerator")
import centroid  

# Global Variables
# centroid_dict = defaultdict(lambda: defaultdict(list))
# centroid_dict = {}
unique_mask_nums = set()


def get_image_metadata(image_path):
    """Extracts origin, spacing, and size from a SimpleITK image."""
    if os.path.exists(image_path):
        image = sitk.ReadImage(image_path)
        return image.GetOrigin(), image.GetSpacing(), image.GetSize()
    return None


def identify_duplicate_scans(group_path):
    """Identifies duplicate scans within a group based on metadata."""
    scan_metadata = defaultdict(list)
    
    for letter in os.listdir(group_path):
        letter_path = os.path.join(group_path, letter)
        if os.path.isdir(letter_path):
            for filename in os.listdir(letter_path):
                image_path = os.path.join(letter_path, filename)
                if image_path.endswith("0000.nrrd"):
                    metadata = get_image_metadata(image_path)
                    if metadata:
                        for existing_metadata in scan_metadata:
                            if (
                                np.allclose(metadata[0], existing_metadata[0]) and
                                np.allclose(metadata[1], existing_metadata[1]) and
                                metadata[2] == existing_metadata[2]
                            ):
                                scan_metadata[existing_metadata].append(letter_path)
                                break
                        else:
                            scan_metadata[metadata].append(letter_path)
    return scan_metadata


def load_mask(mask_path):
    """Load a NRRD mask file using SimpleITK."""
    return sitk.ReadImage(mask_path) if os.path.exists(mask_path) else None


def merge_masks(mask_paths):
    """Merge multiple masks by performing a pixel-wise OR operation."""
    combined_mask, reference_mask = None, None
    
    for mask_path in mask_paths:
        mask = load_mask(mask_path)
        if mask:
            mask_array = sitk.GetArrayFromImage(mask).astype(np.uint8)
            if combined_mask is None:
                combined_mask, reference_mask = mask_array, mask
            elif combined_mask.shape != mask_array.shape:
                print(f"Mismatched sizes, cannot combine: {mask_path}")
                return None, None
            else:
                combined_mask = np.maximum(combined_mask, mask_array)
    
    return sitk.GetImageFromArray(combined_mask) if combined_mask is not None else None, reference_mask


def get_unique_filename(number):
    """Ensures filename uniqueness."""
    counter = 1
    num = number
    while number in unique_mask_nums:
        number = str(counter) + num
        counter += 1
    return number


def save_merged_data(output_base, combined_mask, reference_mask, group_number, image_paths):
    """Save merged masks and centroid data."""
    data_type = output_base.split('/')[-1][:-1]
    labels_dir = os.path.join(output_base, "labels")
    images_dir = os.path.join(output_base, "images")
    os.makedirs(labels_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)
    
    unique_number = get_unique_filename(group_number) if group_number in unique_mask_nums else group_number
    unique_mask_nums.add(unique_number)
    unique_number = unique_number.zfill(3)
    
    if combined_mask and reference_mask:
        combined_mask.CopyInformation(reference_mask)
        mask_path = os.path.join(labels_dir, f"{data_type}_{unique_number}.nrrd")
        sitk.WriteImage(combined_mask, mask_path, useCompression=True)
        print(f"Saved merged mask: {mask_path}")
    
    image_path = image_paths[0]
    unique_image_path = os.path.join(images_dir, f"{data_type}_{unique_number}_0000.nrrd")
    os.system(f"cp {image_path} {unique_image_path}")
    print(f"Saved image: {unique_image_path}")
    
    return mask_path


def add_centroid_data(image_paths, mask_paths, combined_mask, centroids_dict):
    """Compute and store centroid data."""
    for image_path, mask_path in zip(image_paths, mask_paths):
        mask = load_mask(mask_path)
        center = centroid.calculate_mask_center_physical_space(mask)
        if center:
            centroids_dict[image_path] = ({
                "mask_location": combined_mask,
                "centroid": center
            })


def process_groups(base_dir, output_base, centroids_dict):
    """Process tumor or ablation groups and merge duplicate masks."""
    for group_number in os.listdir(base_dir):
        group_path = os.path.join(base_dir, group_number)
        if os.path.isdir(group_path):
            duplicates = identify_duplicate_scans(group_path)
            for letter_paths in duplicates.values():
                mask_paths = [os.path.join(letter_path, filename)
                              for letter_path in letter_paths
                              for filename in os.listdir(letter_path)
                              if not filename.endswith("0000.nrrd")]
                image_paths = [os.path.join(letter_path, filename)
                               for letter_path in letter_paths
                               for filename in os.listdir(letter_path)
                               if filename.endswith("0000.nrrd")]
                
                combined_mask, reference_mask = merge_masks(mask_paths)
                if combined_mask:
                    combined_mask = save_merged_data(output_base, combined_mask, reference_mask, group_number, image_paths)
                    add_centroid_data(image_paths, mask_paths, combined_mask, centroids_dict)
    return centroids_dict


def save_centroid_data(centroids, output_dir):
    """Save centroid data to JSON."""
    json_path = os.path.join(output_dir, "centroids.json")
    with open(json_path, "w") as json_file:
        json.dump(centroids, json_file, indent=4)


def main():
    """Main function to process tumor and ablation groups."""
    base_dir = input("Source Directory: ")
    output_dir = input("Output Directory: ")
    tumor_centroid_dir = input("Tumor Centroid Directory: ")
    ablation_centroid_dir = input("Ablation Centroid Directory: ")
    # base_dir = "/data/REDACTED/multi"
    # output_dir = "/data/REDACTED"
    # tumor_centroid_dir = "/data/REDACTED/tumor_centroids"
    # ablation_centroid_dir = "/data/REDACTED/ablation_centroids"
    os.makedirs(tumor_centroid_dir, exist_ok=True)
    os.makedirs(ablation_centroid_dir, exist_ok=True)
    
    tumor_dir, ablation_dir = os.path.join(base_dir, "tumor"), os.path.join(base_dir, "ablation")
    output_tumor, output_ablation = os.path.join(output_dir, "tumors"), os.path.join(output_dir, "ablations")

    os.makedirs(output_tumor, exist_ok=True)
    os.makedirs(output_ablation, exist_ok=True)

    tumor_centroids = {}
    tumor_centroids = process_groups(tumor_dir, output_tumor, tumor_centroids)
    unique_mask_nums.clear()
    ablation_centroids = {}
    ablation_centroids = process_groups(ablation_dir, output_ablation, ablation_centroids)
    
    save_centroid_data(tumor_centroids, tumor_centroid_dir)
    save_centroid_data(ablation_centroids, ablation_centroid_dir)


if __name__ == "__main__":
    main()
