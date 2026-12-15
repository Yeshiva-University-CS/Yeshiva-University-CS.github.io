import sys
import os
import numpy as np
import SimpleITK as sitk
from PIL import Image
from fpdf import FPDF
import centroid
import box_maker as box

def process_image_and_mask_fixed_box(image, mask, box_size):
    """
    Process the image and mask using a fixed bounding box size.
    Returns the cropped image and mask.
    """
    world_point = centroid.calculate_mask_center_physical_space(mask)
    output_image, output_mask = box.make_bounding_box(image, mask, world_point, box_size)
    return output_image, output_mask

def extract_middle_slice(image):
    """
    Extracts the middle slice from a 3D image along all three axes.
    Returns three separate 2D slices.
    """
    size = image.GetSize()

    slice_x = sitk.GetArrayFromImage(image[size[0] // 2, :, :])  # Sagittal (X-axis)
    slice_y = sitk.GetArrayFromImage(image[:, size[1] // 2, :])  # Coronal (Y-axis)
    slice_z = sitk.GetArrayFromImage(image[:, :, size[2] // 2])  # Axial (Z-axis)

    return slice_x, slice_y, slice_z  # Return as separate arrays

def save_images_to_pdf(image_slices, mask_slices, output_pdf_path):
    """
    Saves extracted 2D middle slices of images and masks into a single PDF.
    Each page contains three image-mask pairs (one for each axis: X, Y, Z).
    """
    pdf = FPDF()
    
    slice_labels = ["Sagittal (X-Axis)", "Coronal (Y-Axis)", "Axial (Z-Axis)"]

    for img_slices, mask_slices in zip(image_slices, mask_slices):  
        pdf.add_page()
        pdf.set_font("Arial", size=12)

        # Define fixed positions
        x_start_img = 20  # Left margin for images
        x_start_mask = 120  # Left margin for masks
        y_start = 20  # Top margin
        img_width = 80  # Fixed width for images
        img_height = 80  # Fixed height for images
        spacing = 90  # Spacing between rows

        for i, (img_slice, mask_slice) in enumerate(zip(img_slices, mask_slices)):
            if img_slice is None or mask_slice is None:
                continue  

            # Normalize image and mask for display
            normalized_img_slice = ((img_slice - np.min(img_slice)) / (np.max(img_slice) - np.min(img_slice)) * 255).astype(np.uint8)
            normalized_mask_slice = ((mask_slice - np.min(mask_slice)) / (np.max(mask_slice) - np.min(mask_slice)) * 255).astype(np.uint8)

            img_pil = Image.fromarray(normalized_img_slice)  
            mask_pil = Image.fromarray(normalized_mask_slice)  

            img_filename = f"temp_image_{i}.jpg"
            mask_filename = f"temp_mask_{i}.jpg"

            img_pil.save(img_filename)
            mask_pil.save(mask_filename)

            # Compute correct y-position for each row
            y_pos = y_start + (i * spacing)

            # Add labels above each image
            pdf.set_xy(x_start_img, y_pos - 10)  
            pdf.cell(img_width, 10, f"Image - {slice_labels[i]}", align="C")

            pdf.set_xy(x_start_mask, y_pos - 10)
            pdf.cell(img_width, 10, f"Mask - {slice_labels[i]}", align="C")
            
            pdf.image(img_filename, x=x_start_img, y=y_pos, w=img_width, h=img_height)
            pdf.image(mask_filename, x=x_start_mask, y=y_pos, w=img_width, h=img_height)
            
            os.remove(img_filename)
            os.remove(mask_filename)

    pdf.output(output_pdf_path)
    print(f"PDF saved at {output_pdf_path}")

def generate_pdf_pipeline(image_dir, mask_dir, box_size, output_pdf_path):
    """
    Pipeline to generate a fixed-size bounding box, extract middle slices, and save them to a PDF.
    """
    image_filenames = sorted(os.listdir(image_dir))
    mask_filenames = sorted(os.listdir(mask_dir))

    image_slices = []
    mask_slices = []

    for img_filename, mask_filename in zip(image_filenames, mask_filenames):
        img_path = os.path.join(image_dir, img_filename)
        mask_path = os.path.join(mask_dir, mask_filename)

        if not os.path.isfile(img_path) or not os.path.isfile(mask_path):
            print(f"Skipping {img_filename} or {mask_filename} (File missing).")
            continue

        image = sitk.ReadImage(img_path)
        mask = sitk.ReadImage(mask_path)

        if image is None or mask is None:
            print(f"Skipping {img_filename} or {mask_filename} (Could not load).")
            continue

        processed_image, processed_mask = process_image_and_mask_fixed_box(image, mask, box_size)

        image_slices.append(extract_middle_slice(processed_image))
        mask_slices.append(extract_middle_slice(processed_mask))

    save_images_to_pdf(image_slices, mask_slices, output_pdf_path)


def main():
    """
    Main function for running the pipeline to generate a PDF.
    """
    input_image_dir = sys.argv[1] if len(sys.argv) > 1 else "images"
    input_mask_dir = sys.argv[2] if len(sys.argv) > 2 else "masks"
    output_pdf_path = "bounding_box_slices.pdf"
    box_size = 50  

    print(f"Generating bounding boxes and extracting middle slices (box size: {box_size})...")
    generate_pdf_pipeline(input_image_dir, input_mask_dir, box_size, output_pdf_path)
    print("PDF generation complete!")


if __name__ == "__main__":
    main()
