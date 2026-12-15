import subprocess

def run_vista_metrics(directories, vista_results_base, output_base):
    for images_ts, labels_ts, postfix in directories:
        dataset_num = images_ts.split('/')[-2].split('_')[0].replace('Dataset', '')  # Extract dataset number
        vista_results_dir = f"{vista_results_base}/{postfix}"
        output_dir = f"{output_base}/{postfix}"
       
        cmd = [
            "bash", "get_vista_metrics.sh",
            "-d", dataset_num,
            "-v", vista_results_dir,
            "-o", output_dir
        ]
       
        print(f"\n\nRunning: {' '.join(cmd)}\n\n")
        subprocess.run(cmd, check=True)

if __name__ == "__main__":
    directories = [
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset595_Tumor40/labelsTs', 'tumor_40mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset605_Tumor50/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset605_Tumor50/labelsTs', 'tumor_50mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset615_Tumor60/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset615_Tumor60/labelsTs', 'tumor_60mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset625_Tumor70/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset625_Tumor70/labelsTs', 'tumor_70mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset645_Tumor90/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset645_Tumor90/labelsTs', 'tumor_90mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset665_Tumor110/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset665_Tumor110/labelsTs', 'tumor_110mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset555_Tumor/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset555_Tumor/labelsTs', 'tumor_0mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset607_Ablation50/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset607_Ablation50/labelsTs', 'ablation_50mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset617_Ablation60/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset617_Ablation60/labelsTs', 'ablation_60mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset627_Ablation70/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset627_Ablation70/labelsTs', 'ablation_70mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset637_Ablation80/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset637_Ablation80/labelsTs', 'ablation_80mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset657_Ablation100/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset657_Ablation100/labelsTs', 'ablation_100mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset677_Ablation120/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset677_Ablation120/labelsTs', 'ablation_120mm'),
        ('/data/REDACTED/nnunet_files/nnUNet_raw/Dataset557_Ablation/imagesTs', '/data/REDACTED/nnunet_files/nnUNet_raw/Dataset557_Ablation/labelsTs', 'ablation_0mm')
    ]
   
    vista_results_base = "/data/REDACTED/VISTA/results/point_click_23" #TODO replacee with the input dir
    output_base = "/data/REDACTED/final_vista_results"
   
    run_vista_metrics(directories, vista_results_base, output_base)
