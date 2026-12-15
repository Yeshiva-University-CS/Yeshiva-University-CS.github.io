import os
import subprocess
import SimpleITK as sitk
import numpy as np

def calculate_mask_center_physical_space(img):
    label_stats = sitk.LabelShapeStatisticsImageFilter()
    label_stats.Execute(img)
    label = 1  # Assuming the tumor is labeled as 1
    return label_stats.GetCentroid(label)  # Returns (x, y, z)

def calculate_mask_center_voxel_space(img):
    mask_np = sitk.GetArrayFromImage(img)
    tumor_voxels = np.argwhere(mask_np == 1)
    if tumor_voxels.size == 0:
        return None  # No tumor found in the mask
    centroid = tumor_voxels.mean(axis=0)
    centroid = centroid[::-1]  # Reverse the order to match x, y, z
    return tuple(centroid)  # Returns (x, y, z)

def world_to_voxel(image, world_coords):
    
    origin = np.array(image.GetOrigin())     
    spacing = np.array(image.GetSpacing())    
    direction = np.array(image.GetDirection()).reshape(3, 3)  

    voxel_coords = np.dot(np.linalg.inv(direction), (world_coords - origin) / spacing)
    return tuple(voxel_coords)


def generate_infer_yaml(output_dir):
    yaml_content = f"""
    amp: true
    input_channels: 1
    patch_size: [128, 128, 128]
    bundle_root: './models'
    fold: 0
    infer: {{ckpt_name: $@bundle_root + '/model.pt',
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

def process_directory(image_dir, label_dir, output_dir):
    print(f'Starting processing for {image_dir} and {label_dir}')
    generate_infer_yaml(output_dir)
    
    for image_file in os.listdir(image_dir):
        if image_file.endswith('.nii.gz'):
            base_name = '_'.join(image_file.split('_')[:2])
            image_path = os.path.join(image_dir, image_file)
            label_path = os.path.join(label_dir, f"{base_name}.nii.gz")
            
            print(f'Processing file: {image_path}')
            print(f'Label file: {label_path}')
            
            if not os.path.exists(label_path):
                print(f"Warning: No corresponding label file for {image_file}")
                continue
            
            label_img = sitk.ReadImage(label_path)
           
            center = calculate_mask_center_physical_space(label_img)

            # MUST USE VOXEL SPACE
            center = world_to_voxel(label_img, center)
            center = np.array(center, dtype=np.int64).tolist()
            
            print(f'Center for {image_file}: {center}')
           
           
            command = f"export CUDA_VISIBLE_DEVICES=1; python -m scripts.infer --config_file 'configs/infer.yaml' - infer --image_file '{image_path}' --point '{[center]}' --point_label '[1]' --label_prompt '[23]' --save_mask true"
            # print('\n\n\n\n', command, '\n\n\n\n')
            
            subprocess.run(command, shell=True, check=True)
            
# Define directory pairs with their corresponding output paths
# tuple containing the path for scan, label, and output dir for the results in this order
directories = [
     ('/grp/msk/nnunet_files/nnUNet_raw/Dataset816_LungAlt150/imagesTs', '/grp/msk/nnunet_files/nnUNet_raw/Dataset816_LungAlt150/labelsTs', '150mm'),
     ('/grp/msk/nnunet_files/nnUNet_raw/Dataset766_LungAlt100/imagesTs', '/grp/msk/nnunet_files/nnUNet_raw/Dataset766_LungAlt100/labelsTs', '100mm'),
     ('/grp/msk/nnunet_files/nnUNet_raw/Dataset716_LungAlt50/imagesTs', '/grp/msk/nnunet_files/nnUNet_raw/Dataset716_LungAlt50/labelsTs', '50mm'),
    ('/grp/msk/nnunet_files/nnUNet_raw/Dataset666_LungAlt/imagesTs', '/grp/msk/nnunet_files/nnUNet_raw/Dataset666_LungAlt/labelsTs', '0mm')
]

# Process each directory pair
for image_dir, label_dir, output_dir in directories:
    process_directory(image_dir, label_dir, output_dir)
