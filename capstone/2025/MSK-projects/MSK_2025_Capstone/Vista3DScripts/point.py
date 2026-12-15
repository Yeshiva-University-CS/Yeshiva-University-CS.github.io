import os
import subprocess
import SimpleITK as sitk
import numpy as np

# User note: This script does inference on VISTA-3D
# This script is intended to be run from the VISTA/vista3d directory
# Running this script requires modifying directories with the correct inference image
# If running it with a fine-tuned model, you must replace the model.pt at the bottom with the .pth file of the fine-tuned model
# Results are stored in VISTA/vista3d/models/prediction
# To do inference on these results, first run mv.py to convert them to nnU-Net format, and then the NnunetScripts/get_vista_results.py for metrics

def calculate_mask_centers_physical_space(img):
    # Apply connected component labeling to distinguish multiple tumors
    labeled_img = sitk.ConnectedComponent(img)
    
    # Initialize the label shape statistics filter
    label_stats = sitk.LabelShapeStatisticsImageFilter()
    # Execute the filter on the labeled image to compute statistics
    label_stats.Execute(labeled_img)
    
    # Get all labels and exclude the background (label 0)
    labels = [label for label in label_stats.GetLabels() if label != 0]
    
    # Compute centroids in physical (world) coordinates for each tumor
    centroids_physical = [label_stats.GetCentroid(label) for label in labels]
    print(centroids_physical, "physical cntroids")
    # Transform each centroid from physical to voxel coordinates
    voxel_centers = [world_to_voxel(labeled_img, center) for center in centroids_physical]
    
    # Return the list of centroids in voxel space
    return voxel_centers


def world_to_voxel(image, world_coords):
    
    origin = np.array(image.GetOrigin())     
    spacing = np.array(image.GetSpacing())    
    direction = np.array(image.GetDirection()).reshape(3, 3)  

    voxel_coords = np.dot(np.linalg.inv(direction), (world_coords - origin) / spacing)
    return tuple(voxel_coords)


def generate_infer_yaml(output_dir, checkpoint):
    yaml_content = f"""
    amp: true
    input_channels: 1
    patch_size: [128, 128, 128]
    bundle_root: './models'
    fold: 0
    infer: {{ckpt_name: '{checkpoint}',
            output_path: $@bundle_root + '/prediction/{output_dir}',
            log_output_file: $@bundle_root + '/inference.log'}}
    resample_to_spacing: [1.5, 1.5, 1.5]
    model: "vista3d_segresnet_d"
    image_key: "image"
    transforms_infer:
      _target_: Compose
      transforms:
      - _target_: LoadImaged
        keys: "@image_key"
        image_only: True
      - _target_: EnsureChannelFirstd
        keys: "@image_key"
      - _target_: ScaleIntensityRanged
        a_max: 1053.678477684517
        a_min: -963.8247715525971
        b_max: 1.0
        b_min: 0.0
        clip: true
        keys: '@image_key'
      - _target_: Orientationd
        keys: "@image_key"
        axcodes: RAS
      - _target_: Spacingd
        keys: ["@image_key"]
        pixdim: "@resample_to_spacing"
        mode: [bilinear]
        align_corners: [true]
      - _target_: CastToTyped
        keys: "@image_key"
        dtype: "$torch.float32"
    """
    with open("configs/infer.yaml", "w") as f:
        f.write(yaml_content)

def process_directory(image_dir, label_dir, output_dir, checkpoint, point_click = False):
    print(f'Starting processing for {image_dir} and {label_dir}')
    generate_infer_yaml(output_dir, checkpoint)
    
    for image_file in os.listdir(image_dir):
        if image_file.endswith('.nrrd'):
            base_name = '_'.join(image_file.split('_')[:2])
            image_path = os.path.join(image_dir, image_file)
            label_path = os.path.join(label_dir, f"{base_name}.nrrd")
            
            print(f'Processing file: {image_path}')
            print(f'Label file: {label_path}')
            
            if not os.path.exists(label_path):
                print(f"Warning: No corresponding label file for {image_file}")
                continue
            
            label_img = sitk.ReadImage(label_path)
           
            center = calculate_mask_centers_physical_space(label_img)

            # MUST USE VOXEL SPACE
            center = np.array(center, dtype=np.int64).tolist()
            point_label = [1]*len(center)
            print(f'Center for {image_file}: {center} with point_label: {point_label}')
            print("Running with Point Click Enabled: ", point_click)
            if point_click:
              command = f"export CUDA_VISIBLE_DEVICES=1; python -m scripts.infer --config_file 'configs/infer.yaml' - infer --image_file '{image_path}' --point '{center}' --point_label '{point_label}' --label_prompt '[23]' --save_mask true"
            else:
              command = f"export CUDA_VISIBLE_DEVICES=1; python -m scripts.infer --config_file 'configs/infer.yaml' - infer --image_file '{image_path}' --label_prompt '[23]' --save_mask true"
            print('\n\n', command, '\n')
            
            subprocess.run(command, shell=True, check=True)
            
# Define directory pairs with their corresponding output paths
# tuple containing the path for scan, label, and output dir for the results in this order
directories = [
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset555_Tumor/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset555_Tumor/labelsTs', 'tumor_0mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/labelsTs', 'tumor_40mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset605_Tumor50/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset605_Tumor50/labelsTs', 'tumor_50mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset615_Tumor60/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset615_Tumor60/labelsTs', 'tumor_60mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset625_Tumor70/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset625_Tumor70/labelsTs', 'tumor_70mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset645_Tumor90/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset645_Tumor90/labelsTs', 'tumor_90mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset665_Tumor110/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset665_Tumor110/labelsTs', 'tumor_110mm'),


      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset607_Ablation50/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset607_Ablation50/labelsTs', 'ablation_50mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset617_Ablation60/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset617_Ablation60/labelsTs', 'ablation_60mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset627_Ablation70/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset627_Ablation70/labelsTs', 'ablation_70mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset637_Ablation80/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset637_Ablation80/labelsTs', 'ablation_80mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset657_Ablation100/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset657_Ablation100/labelsTs', 'ablation_100mm'),
      # ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset677_Ablation120/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset677_Ablation120/labelsTs', 'ablation_120mm'),
      #  ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset557_Ablation/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset557_Ablation/labelsTs', 'ablation_0mm'),
    ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset776_LungAlt110/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset776_LungAlt110/labelsTs', 'decathlon_110mm')

    

]

# Process each directory pair
for image_dir, label_dir, output_dir in directories:
    process_directory(image_dir, label_dir, output_dir, 'models/model.pt', point_click = True)
