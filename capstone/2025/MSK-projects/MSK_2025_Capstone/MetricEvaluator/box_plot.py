import json
import matplotlib.pyplot as plt

def load_config(config_path):
    with open(config_path, 'r') as f:
        config = json.load(f)

    summary_paths = config.get("summaries", [])
    labels = config.get("labels", [])

    if len(summary_paths) != len(labels):
        raise ValueError("Number of summary files and labels must match.")

    return summary_paths, labels

def load_dice_scores(summary_paths):
    dice_data = []
    for path in summary_paths:
        with open(path, 'r') as f:
            data = json.load(f)
            per_case = data.get("metric_per_case")
            if not per_case:
                raise ValueError(f"'metric_per_case' key not found in {path}")
            scores = []
            for case in per_case:
                # Assuming you want Dice score for label "1"
                dice = case["metrics"].get("1", {}).get("Dice")
                if dice is not None:
                    scores.append(dice)
            if not scores:
                raise ValueError(f"No Dice scores found in {path}")
            dice_data.append(scores)
    return dice_data

def plot_dice_boxplot(summary_paths, labels):
    dice_scores = load_dice_scores(summary_paths)

    plt.figure(figsize=(10, 8))
    plt.boxplot(dice_scores, labels=labels, patch_artist=True)
    plt.ylabel("Dice Score", fontsize = 16)
    plt.xlabel("Model", fontsize = 16)
    plt.xticks(fontsize = 12)
    plt.yticks(fontsize = 14)
    plt.title("Dice Score Comparison for Institutional Data",fontsize = 18)
    plt.grid(True)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    config_path = "MetricEvaluator/input_config.json"
    summary_paths, labels = load_config(config_path)
    plot_dice_boxplot(summary_paths, labels)
