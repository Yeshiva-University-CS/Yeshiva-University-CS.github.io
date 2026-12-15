import os
import sys
import json
import numpy as np
import SimpleITK as sitk
from collections import defaultdict
from threading import Lock
import concurrent.futures

# Append custom module path and import external modules
sys.path.append("/data/REDACTED/MSK_Capstone/BoundingBoxGenerator")
import box_maker
import centroid

def load_image(image_path):
    """
    Load a NRRD image using SimpleITK if it exists.

    Parameters:
        image_path (str): Path to the NRRD image file.

    Returns:
        SimpleITK.Image or None: The loaded image if the file exists, otherwise None.
    """
    return sitk.ReadImage(image_path) if os.path.exists(image_path) else None

def load_json(json_dir):
    """
    Load JSON data from a file named 'centroids.json' in the given directory.

    Parameters:
        json_dir (str): Directory containing the 'centroids.json' file.

    Returns:
        dict: Parsed JSON data.
    """
    json_path = os.path.join(json_dir, "centroids.json")
    with open(json_path, "r") as json_file:
        return json.load(json_file)

def save_centroid_data(centroids, output_dir):
    """
    Save centroid data to a JSON file in the specified directory.

    Parameters:
        centroids (dict): The centroid data to be saved.
        output_dir (str): Directory where 'centroids.json' will be created.
    """
    json_path = os.path.join(output_dir, "centroids.json")
    with open(json_path, "w") as json_file:
        json.dump(centroids, json_file, indent=4)

def save_files(image, label, image_path, label_path):
    """
    Save the image and label using SimpleITK to the specified file paths.

    Parameters:
        image (SimpleITK.Image): The image to save.
        label (SimpleITK.Image): The label (mask) to save.
        image_path (str): File path for saving the image.
        label_path (str): File path for saving the label.
    """
    sitk.WriteImage(image, image_path, useCompression=True)
    sitk.WriteImage(label, label_path, useCompression=True)

def add_centroid_data(image_dir, label_dir, centroid_data):
    """
    Pair images and labels from the given directories and update the centroid data.

    Parameters:
        image_dir (str): Directory containing image files.
        label_dir (str): Directory containing label files.
        centroid_data (dict): Existing centroid data to update with additional entries.

    Returns:
        dict: Updated centroid data with keys as image paths and values as dictionaries containing
              'mask_location' and 'centroid'.
    """
    if os.path.isdir(image_dir) and os.path.isdir(label_dir):
        images = os.listdir(image_dir)
        labels = os.listdir(label_dir)
        for image, label in zip(images, labels):
            image_path = os.path.join(image_dir, image)
            label_path = os.path.join(label_dir, label)
            mask = load_image(label_path)
            # Calculate the centroid in physical space using external module
            center = centroid.calculate_mask_center_physical_space(mask)
            if center:
                centroid_data[image_path] = {
                    "mask_location": label_path,
                    "centroid": center
                }
    return centroid_data

def process_centroids(centroid_dir, image_dir, label_dir):
    """
    Load, update, and save centroid data by combining existing JSON data with new centroids.

    Parameters:
        centroid_dir (str): Directory containing the 'centroids.json' file.
        image_dir (str): Directory containing image files.
        label_dir (str): Directory containing label files.

    Returns:
        dict: Updated centroid data.
    """
    centroids = load_json(centroid_dir)
    centroids = add_centroid_data(image_dir, label_dir, centroids)
    save_centroid_data(centroids, centroid_dir)
    return centroids

def process_single_centroid(image_path, values, size, counts, counts_lock):
    """
    Process a single centroid: load the image and mask, compute the bounding box, and generate unique filenames.

    Parameters:
        image_path (str): Path to the image file.
        values (dict): Dictionary containing 'mask_location' (str) and 'centroid' (list/tuple).
        size (int): Size parameter for the bounding box.
        counts (defaultdict(int)): Dictionary for tracking counts used in unique filename generation.
        counts_lock (Lock): Thread lock to safely update the counts dictionary.

    Returns:
        tuple or None:
            If successful, returns a tuple:
                (new_image_base (str), output_scan (SimpleITK.Image), 
                 new_mask_base (str), output_mask (SimpleITK.Image))
            Otherwise, returns None if naming conventions are not met.
    """
    scan = load_image(image_path)
    mask_path = values["mask_location"]
    mask = load_image(mask_path)
    centroid_val = values["centroid"]
    
    # Compute bounding box using external module
    # Anterior negative is false, because it seems that that is what nrrd needs as opposed to nii.gz
    output_scan, output_mask = box_maker.make_bounding_box(scan, mask, centroid_val, size, anterior_negative=False)
    
    mask_base_name = os.path.basename(mask_path)
    parts = mask_base_name.split("_")
    # Check for expected file naming format
    if len(parts) < 2:
        return None

    # Extract a number from the filename; assumes specific naming convention.
    number = parts[1].split(".")[0][-2:]
    with counts_lock:
        count = counts[number]
        counts[number] += 1
    unique_number = f"{count}{number}"
    new_mask_base = f"{parts[0]}_{unique_number}.nrrd"
    new_image_base = f"{parts[0]}_{unique_number}_0000.nrrd"
    
    return new_image_base, output_scan, new_mask_base, output_mask

def create_bounding_boxes(centroids_json, size):
    """
    Create bounding boxes for each centroid in the provided JSON data using parallel processing.

    Parameters:
        centroids_json (dict): Dictionary with keys as image paths and values as dictionaries containing
                               'mask_location' and 'centroid'.
        size (int): Size parameter for the bounding box.

    Returns:
        tuple: Two dictionaries:
            - output_scans (dict): Maps unique image filenames to processed images (SimpleITK.Image).
            - output_masks (dict): Maps unique mask filenames to processed masks (SimpleITK.Image).
    """
    output_scans = {}
    output_masks = {}
    counts = defaultdict(int)
    counts_lock = Lock()
    
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {
            executor.submit(process_single_centroid, image_path, values, size, counts, counts_lock): image_path 
            for image_path, values in centroids_json.items()
        }
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result is None:
                continue
            image_base_name, output_scan, mask_base_name, output_mask = result
            output_scans[image_base_name] = output_scan
            output_masks[mask_base_name] = output_mask
            
    return output_scans, output_masks

def process_and_save_bounding_boxes(centroids, output_base_dir, box_sizes):
    """
    Process centroids to create bounding boxes for various sizes and save the resulting scans and masks.

    Parameters:
        centroids (dict): Centroid data.
        output_base_dir (str): Base directory to store the output images and labels.
        box_sizes (list of int): List of bounding box sizes to process.
    """
    for size in box_sizes:
        image_output_dir = os.path.join(output_base_dir, str(size), "images")
        label_output_dir = os.path.join(output_base_dir, str(size), "labels")
        os.makedirs(image_output_dir, exist_ok=True)
        os.makedirs(label_output_dir, exist_ok=True)

        scans, masks = create_bounding_boxes(centroids, size)

        for (image_name, image), (label_name, label) in zip(scans.items(), masks.items()):
            image_path = os.path.join(image_output_dir, image_name)
            label_path = os.path.join(label_output_dir, label_name)
            save_files(image, label, image_path, label_path)

def main():
    """
    Main function to process tumor and ablation centroids, create bounding boxes for specified sizes,
    and save the output files.
    """
    # tumor_centroid_dir = input("Path to tumor centroids json created by the duplicate combiner: ")
    # ablation_centroid_dir = input("Path to ablation centroid json created by the duplicate combiner: ")
    # output_tumor_dir = input("Output base dir for all bounding box tumor data: ")
    # output_ablation_dir = input("Output base dir for all bounding box ablation data: ")
    tumor_centroid_dir = "/data/REDACTED/tumor_centroids"
    ablation_centroid_dir = "/data/REDACTED/ablation_centroids"
    output_tumor_dir = "/data/REDACTED/bounding_boxes/tumors"
    output_ablation_dir = "/data/REDACTED/bounding_boxes/ablations"

    tumor_box_sizes = input("Specify a list of bounding box sizes for tumors (or press enter for default): ")
    ablation_box_sizes = input("Specify a list of bounding box sizes for ablations (or press enter for default): ")
    
    if not tumor_box_sizes.strip():
        tumor_box_sizes = [40, 50, 60, 70, 90, 110]
    else:
        tumor_box_sizes = json.loads(tumor_box_sizes)
    
    if not ablation_box_sizes.strip():
        ablation_box_sizes = [50, 60, 70, 80, 100, 120]
    else:
        ablation_box_sizes = json.loads(ablation_box_sizes)

    tumor_centroids = process_centroids(
        centroid_dir=tumor_centroid_dir,
        image_dir="/data/REDACTED/tumors/images",
        label_dir="/data/REDACTED/tumors/labels"
    )

    ablation_centroids = process_centroids(
        centroid_dir=ablation_centroid_dir,
        image_dir="/data/REDACTED/ablations/images",
        label_dir="/data/REDACTED/ablations/labels"
    )

    process_and_save_bounding_boxes(
        centroids=tumor_centroids,
        output_base_dir=output_tumor_dir,
        box_sizes=tumor_box_sizes
    )

    process_and_save_bounding_boxes(
        centroids=ablation_centroids,
        output_base_dir=output_ablation_dir,
        box_sizes=ablation_box_sizes
    )

if __name__ == "__main__":
    main()