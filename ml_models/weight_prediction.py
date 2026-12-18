import os
import numpy as np
import pandas as pd


def calculate_metrics(actual, predicted):
    errors = actual - predicted
    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    ss_total = np.sum((actual - np.mean(actual)) ** 2)
    ss_residual = np.sum(errors ** 2)

    r2 = (
        1 - ss_residual / ss_total
        if ss_total != 0 else float("nan")
    )

    return mae, rmse, r2


def train_weight_prediction_model():

    print("\n========== FITTRACK AI: IMPROVED ML MODEL ==========")

    X_train = pd.read_csv("data/ml/X_train.csv").to_numpy(dtype=float)
    X_test = pd.read_csv("data/ml/X_test.csv").to_numpy(dtype=float)

    y_train = pd.read_csv("data/ml/y_train.csv").to_numpy(dtype=float).ravel()
    y_test = pd.read_csv("data/ml/y_test.csv").to_numpy(dtype=float).ravel()

    if len(X_train) < 2 or len(X_test) < 1:
        print("Not enough training/testing records.")
        return

    # Standardization
    mean = X_train.mean(axis=0)
    std = X_train.std(axis=0)
    std[std == 0] = 1

    X_train_scaled = (X_train - mean) / std
    X_test_scaled = (X_test - mean) / std

    X_train_final = np.column_stack([np.ones(len(X_train)), X_train_scaled])
    X_test_final = np.column_stack([np.ones(len(X_test)), X_test_scaled])

    # Linear Regression
    linear_coefficients = np.linalg.lstsq(
        X_train_final, y_train, rcond=None
    )[0]

    linear_predictions = X_test_final @ linear_coefficients

    # Ridge Regression
    alpha = 10.0
    identity = np.eye(X_train_final.shape[1])
    identity[0, 0] = 0

    ridge_coefficients = np.linalg.solve(
        X_train_final.T @ X_train_final + alpha * identity,
        X_train_final.T @ y_train
    )

    ridge_predictions = X_test_final @ ridge_coefficients

    # Mean Baseline
    baseline_predictions = np.full(len(y_test), np.mean(y_train))

    models = {
        "Linear Regression": linear_predictions,
        "Ridge Regression": ridge_predictions,
        "Mean Baseline": baseline_predictions
    }

    print("\n========== MODEL COMPARISON ==========")

    results = []

    for name, predictions in models.items():
        mae, rmse, r2 = calculate_metrics(y_test, predictions)

        print("\n", name)
        print("MAE:", round(mae, 3), "kg")
        print("RMSE:", round(rmse, 3), "kg")
        print("R2:", round(r2, 3) if np.isfinite(r2) else "Undefined")

        results.append({
            "Model": name,
            "MAE": mae,
            "RMSE": rmse,
            "R2": r2
        })

    # Save best model based on training-only validation is not
    # possible with this tiny dataset, so preserve both models.
    os.makedirs("models", exist_ok=True)

    np.savez(
        "models/weight_prediction_model.npz",
        coefficients=linear_coefficients,
        ridge_coefficients=ridge_coefficients,
        mean=mean,
        std=std,
        alpha=alpha
    )

    comparison = pd.DataFrame({
        "Actual_Weight": y_test,
        "Linear_Predicted": linear_predictions,
        "Ridge_Predicted": ridge_predictions,
        "Baseline_Predicted": baseline_predictions
    })

    os.makedirs("data/ml", exist_ok=True)
    comparison.to_csv("data/ml/prediction_evaluation.csv", index=False)

    pd.DataFrame(results).to_csv(
        "data/ml/model_comparison.csv", index=False
    )

    print("\nSaved:")
    print("data/ml/prediction_evaluation.csv")
    print("data/ml/model_comparison.csv")
    print("models/weight_prediction_model.npz")
    print("\nMODEL TRAINING COMPLETED!")


if __name__ == "__main__":
    train_weight_prediction_model()
