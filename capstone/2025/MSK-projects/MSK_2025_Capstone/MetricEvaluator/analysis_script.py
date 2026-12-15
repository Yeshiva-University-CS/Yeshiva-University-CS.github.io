import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import scipy.stats as stats
import json


def load_data(file_path):
    """Reads and parses the data file."""
    with open(file_path, "r") as file:
        data_content = json.load(file)

    return data_content


def process_data(data):
    """Extracts relevant data and converts it into a Pandas DataFrame."""
    metric_per_case = data["metric_per_case"]
    records = []
    for entry in metric_per_case:
        predicted_image = entry['prediction_file']
        reference_image = entry['reference_file']
        metrics = entry['metrics']
        for label in metrics:
            data = metrics[label]
            TP = data["TP"]
            TN = data["TN"]
            FP= data["FP"]
            FN = data["FN"]
            dice = data["Dice"]
            jaccard = data["IoU"]
            accuracy = (TP + TN)/(FP+FN + TP + TN) if (FP+FN + TP + TN) != 0 else 0
            precision = TP/(TP+FP) if (FP + TP) != 0 else 0
            recall = TP/(TP+FN) if (TP + FN) != 0 else 0
            # f1 = 2*(precision*recall)/(precision+recall)
            record = {
                "Predicted Image": predicted_image,
                "Reference Image": reference_image,
                "Label": label,
                "Dice": dice,
                "Jaccard": jaccard,
                "Accuracy": accuracy,
                "Precision": precision,
                "Recall": recall
            }
            records.append(record)
    return pd.DataFrame(records)


def compute_statistics(df):
    """Computes descriptive statistics and confidence intervals."""
    summary_stats = df.describe()

    # Compute 95% confidence intervals
    confidence_intervals = {}
    columns = ["Dice", "Jaccard", "Accuracy", "Precision", "Recall"]
    for col in columns:
        mean = df[col].mean()
        sem = stats.sem(df[col].dropna())  # Standard error of the mean
        ci = stats.t.interval(0.95, len(df[col].dropna()) - 1, loc=mean, scale=sem)
        confidence_intervals[col] = ci

    ci_df = pd.DataFrame(confidence_intervals, index=["Lower 95% CI", "Upper 95% CI"])
    
    return summary_stats, ci_df


def save_results(df, summary_stats, ci_df):
    """Saves the processed data and statistics to CSV files."""
    df.to_csv("nnUNetMetrics.csv", index=False)
    summary_stats.to_csv("nnUNet_summary_stats.csv")
    ci_df.to_csv("nnUNet_confidence_intervals.csv")


def plot_metrics(df):
    """Generates a boxplot for key segmentation metrics."""
    metrics_to_plot = ["Dice", "Jaccard", "Accuracy", "Precision", "Recall"]
    df_filtered = df[metrics_to_plot].dropna()

    plt.figure(figsize=(10, 6))
    sns.boxplot(data=df_filtered)
    plt.xticks(rotation=45)
    plt.title("Segmentation Metrics Distribution")
    plt.ylabel("Metric Value")
    plt.grid(axis="y")

    plt.savefig("nnUNet_metrics_boxplot.png")
    plt.show()


def main(file_path):
    """Main function to run the analysis."""
    data = load_data(file_path)
    df = process_data(data)
    summary_stats, ci_df = compute_statistics(df)
    save_results(df, summary_stats, ci_df)
    plot_metrics(df)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze nnU-Net segmentation metrics.")
    parser.add_argument("file_path", type=str, help="Path to the nnUNetMetrics.txt file.")
    
    args = parser.parse_args()
    main(args.file_path)