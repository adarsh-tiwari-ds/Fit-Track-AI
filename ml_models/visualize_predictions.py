import os
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


def visualize_predictions():

    print("\n========== FITTRACK AI: ML VISUALIZATION ==========")

    evaluation_path = "data/ml/prediction_evaluation.csv"
    comparison_path = "data/ml/model_comparison.csv"

    evaluation = pd.read_csv(evaluation_path)
    comparison = pd.read_csv(comparison_path)

    os.makedirs("data/ml", exist_ok=True)

    # Chart 1: Actual vs predicted weights
    actual = evaluation["Actual_Weight"].to_numpy(dtype=float)
    records = np.arange(1, len(actual) + 1)

    fig, ax = plt.subplots(figsize=(10, 5))

    width = 0.2

    ax.bar(records - width, actual, width, label="Actual Weight")
    ax.bar(records, evaluation["Linear_Predicted"], width, label="Linear Regression")
    ax.bar(records + width, evaluation["Ridge_Predicted"], width, label="Ridge Regression")

    ax.set_title("Actual vs Predicted Weight")
    ax.set_xlabel("Test Record")
    ax.set_ylabel("Weight (kg)")
    ax.set_xticks(records)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig("data/ml/weight_prediction_comparison.png", dpi=150)
    plt.close()

    # Chart 2: Model performance comparison
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    models = comparison["Model"].tolist()
    x = np.arange(len(models))

    axes[0].bar(x, comparison["MAE"], width=0.6)
    axes[0].set_title("MAE Comparison")
    axes[0].set_ylabel("MAE (kg)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(models, rotation=15, ha="right")
    axes[0].grid(axis="y", alpha=0.3)

    axes[1].bar(x, comparison["RMSE"], width=0.6)
    axes[1].set_title("RMSE Comparison")
    axes[1].set_ylabel("RMSE (kg)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(models, rotation=15, ha="right")
    axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle("FitTrack AI - Machine Learning Model Comparison")
    plt.tight_layout()

    plt.savefig("data/ml/model_comparison_chart.png", dpi=150)
    plt.close()

    print("\nPrediction chart saved:")
    print("data/ml/weight_prediction_comparison.png")

    print("\nModel comparison chart saved:")
    print("data/ml/model_comparison_chart.png")

    print("\nML VISUALIZATION COMPLETED!")


if __name__ == "__main__":
    visualize_predictions()
