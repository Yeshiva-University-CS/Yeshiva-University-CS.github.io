import analysis_script as analysis
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import scipy.stats as stats
import json
import sys

def plot_metrics(nnUNet_stats, vista_stats, vista_pc_stats, labels, save_dir="plots"):
    """Generates separate boxplots for each dataset size comparing nnUNet and Vista3D, saving them to a directory."""
    metrics_to_plot = ["Dice", "Precision", "Recall"]
    
    os.makedirs(save_dir, exist_ok=True)
    
    for label in labels:
        for metric in metrics_to_plot:
            plt.figure(figsize=(10, 6))
            
            data_records = []
            for model_name, model_stats in [("nnUNet", nnUNet_stats), ("Vista3D", vista_stats), ("Vista3D PointClick", vista_pc_stats)]:
                if label in model_stats and metric in model_stats[label]:
                    data_records.extend(
                        {"Dataset": label, "Model": model_name, metric: value}
                        for value in model_stats[label][metric]
                    )
            
            data = pd.DataFrame(data_records)

            sns.boxplot(x="Model", y=metric, data=data)
            plt.title(f"{metric} Comparison for {label}")
            plt.ylabel(metric)
            plt.xlabel("Model")
            plt.grid(axis="y")
            save_path = os.path.join(save_dir, f"{metric}_{label}_comparison.png")
            plt.savefig(save_path)
            plt.show()

def load_and_process_data(results):
    """Loads and processes data for different datasets."""
    data = {}
    for key, value in results.items():
        data[key] = analysis.process_data(analysis.load_data(value))
    return data

def main(config_path="config.json"):
    """Main function to load data and generate plots."""
    with open(config_path) as f:
        config = json.load(f)

    nnUNet_data = load_and_process_data(config["nnUNet_results"])
    vista3D_data = load_and_process_data(config["Vista3D_results"])
    vista3D_pointclick_data = load_and_process_data(config["Vista3D_pointclick_results"])
    labels = ["50mm", "100mm", "150mm", "original"]
    plot_metrics(nnUNet_data, vista3D_data, vista3D_pointclick_data, labels, save_dir="plots")

if __name__ == "__main__":
    main("config.json")
