import os
import numpy as np
import pandas as pd
from datetime import datetime


def calculate_metrics(actual, predicted):
    errors = actual - predicted
    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    ss_total = np.sum((actual - np.mean(actual)) ** 2)
    ss_residual = np.sum(errors ** 2)

    r2 = 1 - ss_residual / ss_total if ss_total != 0 else float("nan")

    return mae, rmse, r2


def generate_ml_evaluation_report():

    print("\n========== FITTRACK AI: ML EVALUATION REPORT ==========")

    evaluation_path = "data/ml/prediction_evaluation.csv"
    comparison_path = "data/ml/model_comparison.csv"
    train_path = "data/ml/y_train.csv"

    for path in [evaluation_path, comparison_path, train_path]:
        if not os.path.exists(path):
            print("Required file missing:", path)
            return

    df = pd.read_csv(evaluation_path)
    comparison_df = pd.read_csv(comparison_path)
    train_df = pd.read_csv(train_path)

    actual = df["Actual_Weight"].to_numpy(dtype=float)
    training_weights = train_df["weight_kg"].to_numpy(dtype=float)

    model_columns = {
        "Linear Regression": "Linear_Predicted",
        "Ridge Regression": "Ridge_Predicted",
        "Mean Baseline": "Baseline_Predicted"
    }

    results = {}

    for model, column in model_columns.items():
        predictions = df[column].to_numpy(dtype=float)
        results[model] = calculate_metrics(actual, predictions)

    best_model = comparison_df.loc[
        comparison_df["MAE"].idxmin(), "Model"
    ]

    os.makedirs("reports", exist_ok=True)
    report_path = "reports/ml_evaluation_report.txt"

    with open(report_path, "w", encoding="utf-8") as file:

        file.write("=" * 60 + "\n")
        file.write("FITTRACK AI - ML EVALUATION REPORT\n")
        file.write("=" * 60 + "\n\n")

        file.write("Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M:%S") + "\n\n")

        file.write("MODEL INFORMATION\n")
        file.write("-" * 60 + "\n")
        file.write("Target: Weight (kg)\n")
        file.write("Algorithms: Linear Regression, Ridge Regression\n")
        file.write(f"Training Records: {len(training_weights)}\n")
        file.write(f"Testing Records: {len(actual)}\n\n")

        file.write("MODEL PERFORMANCE COMPARISON\n")
        file.write("-" * 60 + "\n")

        for model, (mae, rmse, r2) in results.items():
            file.write(f"\n{model}\n")
            file.write(f"MAE: {mae:.3f} kg\n")
            file.write(f"RMSE: {rmse:.3f} kg\n")
            file.write(
                f"R2 Score: {r2:.3f}\n"
                if np.isfinite(r2) else "R2 Score: Undefined\n"
            )

        file.write("\nCURRENT LOWEST MAE MODEL\n")
        file.write("-" * 60 + "\n")
        file.write(f"{best_model}\n")
        file.write("Selection is based on the current small test set only.\n")

        file.write("\nPREDICTION COMPARISON\n")
        file.write("-" * 60 + "\n")

        for i in range(len(actual)):
            file.write(f"\nRecord {i + 1}\n")
            file.write(f"Actual Weight: {actual[i]:.2f} kg\n")

            for model, column in model_columns.items():
                value = df[column].iloc[i]
                file.write(f"{model}: {value:.2f} kg\n")

        file.write("\nDATASET LIMITATIONS\n")
        file.write("-" * 60 + "\n")
        file.write("The dataset currently contains very few records.\n")
        file.write("Only a small number of records are used for testing.\n")
        file.write("R2 scores may be negative or unstable on this test set.\n")
        file.write("The model is experimental and not a health forecast.\n")
        file.write("Collect more real-world records before drawing conclusions.\n")

        file.write("\n" + "=" * 60 + "\n")
        file.write("END OF REPORT\n")

    print("\nMODEL COMPARISON")
    for model, (mae, rmse, r2) in results.items():
        print(model, "| MAE:", round(mae, 3), "| RMSE:", round(rmse, 3))

    print("\nLowest current MAE:", best_model)
    print("Report saved:", report_path)


if __name__ == "__main__":
    generate_ml_evaluation_report()
