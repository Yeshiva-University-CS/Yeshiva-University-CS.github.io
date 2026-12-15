import os
import sys
import SimpleITK as sitk
import centroid
import box_maker as box


def process_image_and_mask(image, mask, box_size):
    """
    Process the image and its corresponding mask with the given box size.
    """
    world_point = centroid.calculate_mask_center_physical_space(mask)

    output_image, output_mask = box.make_bounding_box(image, mask, world_point, box_size)

    return output_image, output_mask


def process_images_and_masks(image_dir, mask_dir, output_image_dir, output_mask_dir, box_size):
    """
    Processes all images and their corresponding masks for a given bounding box size.
    """
    if not os.path.exists(output_image_dir):
        os.makedirs(output_image_dir)
    if not os.path.exists(output_mask_dir):
        os.makedirs(output_mask_dir)

    image_filenames = sorted(os.listdir(image_dir))  
    mask_filenames = sorted(os.listdir(mask_dir)) 

    for img_filename, mask_filename in zip(image_filenames, mask_filenames):
        img_path = os.path.join(image_dir, img_filename)
        mask_path = os.path.join(mask_dir, mask_filename)

        image = sitk.ReadImage(img_path)
        mask = sitk.ReadImage(mask_path)

        if os.path.isfile(img_path) and os.path.isfile(mask_path):

            if image is None or mask is None:
                print(f"Skipping {img_filename} or {mask_filename} (could not load).")
                continue

            processed_image, processed_mask = process_image_and_mask(image, mask, box_size)

            output_img_path = os.path.join(output_image_dir, img_filename)
            sitk.WriteImage(processed_image, output_img_path)
            
            output_mask_path = os.path.join(output_mask_dir, mask_filename)
            sitk.WriteImage(processed_mask, output_mask_path)

            print(f"Processed and saved: {img_filename} and {mask_filename} with box size {box_size}")


def main():
    """
    Main function to handle user input for bounding box sizes and processing logic.
    """
    input_image_dir = sys.argv[1] if len(sys.argv) > 1 else input("Enter image directory: ")
    input_mask_dir = sys.argv[2] if len(sys.argv) > 2 else input("Enter label mask directory: ")
    output_directory = sys.argv[3] if len(sys.argv) > 3 else input("Enter output directory: ")

    box_sizes = sys.argv[4] if len(sys.argv) > 4 else \
        input("Enter bounding box size(s) (comma-separated for multiple sizes): ")

    box_sizes = [int(size.strip()) for size in box_sizes.split(",")]

    for box_size in box_sizes:
        output_image_dir = f"{output_directory}/box_images_{box_size}"
        output_mask_dir = f"{output_directory}/box_masks_{box_size}"

        print(f"Processing images with bounding box size {box_size}...")
        process_images_and_masks(input_image_dir, input_mask_dir, output_image_dir, output_mask_dir, box_size)

    print("Processing complete!")


if __name__ == "__main__":
    main()
