import numpy as np


def predict_new_weight():

    print("\n========== FITTRACK AI: NEW WEIGHT PREDICTION ==========")

    # Load trained model
    model = np.load("models/weight_prediction_model.npz")

    coefficients = model["coefficients"]
    mean = model["mean"]
    std = model["std"]

    print("\nEnter Your Fitness Details:")

    height = float(input("Height (cm): "))
    workout = float(input("Workout minutes: "))
    calories_consumed = float(input("Calories consumed: "))
    calories_burned = float(input("Calories burned: "))
    sleep = float(input("Sleep hours: "))
    steps = float(input("Daily steps: "))

    # Validate input
    if (
        height <= 0 or workout < 0 or
        calories_consumed < 0 or calories_burned < 0 or
        sleep < 0 or steps < 0
    ):
        print("\nInvalid input! Please enter valid values.")
        return

    # Prepare input features in training order
    user_data = np.array([[
        height,
        workout,
        calories_consumed,
        calories_burned,
        sleep,
        steps
    ]], dtype=float)

    # Standardize input
    user_scaled = (user_data - mean) / std

    # Add intercept
    user_final = np.column_stack([
        np.ones(len(user_scaled)),
        user_scaled
    ])

    # Predict weight
    predicted_weight = user_final @ coefficients

    print("\n===================================")
    print("Estimated Weight:", round(float(predicted_weight[0]), 2), "kg")
    print("===================================")

    print("\nNote: This is an experimental prediction.")
    print("The model needs more real-world data for reliability.")


if __name__ == "__main__":
    predict_new_weight()