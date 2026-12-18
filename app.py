from pathlib import Path
import os
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from flask import Flask, render_template_string, request, redirect, send_file, abort
from database.connection import get_connection
from analysis.clean_data import clean_fitness_data

app = Flask(__name__)


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>FitTrack AI Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f6f9;
            margin: 0;
            padding: 25px;
            color: #222;
        }

        h1 { color: #173b65; }

        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 15px;
            margin: 25px 0;
        }

        .card, .panel {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 2px 8px #00000012;
            margin-bottom: 20px;
        }

        .card h3 { color: #666; }
        .score-row {
            margin: 15px 0;
        }

        .score-label {
            display: flex;
            justify-content: space-between;
            margin-bottom: 7px;
            font-weight: bold;
        }

        .progress-track {
            width: 100%;
            height: 12px;
            background: #e5e7eb;
            border-radius: 10px;
            overflow: hidden;
        }

        .progress-fill {
            height: 100%;
            border-radius: 10px;
            background: #176b87;
        }


        .value {
            font-size: 28px;
            font-weight: bold;
            color: #176b87;
        }

        .charts {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }

        img {
            width: 100%;
            border-radius: 8px;
        }

        input {
            width: 100%;
            padding: 11px;
            margin: 7px 0 15px;
            border: 1px solid #ccc;
            border-radius: 6px;
            box-sizing: border-box;
        }

        button {
            background: #176b87;
            color: white;
            padding: 12px 22px;
            border: none;
            border-radius: 6px;
            cursor: pointer;
        }

        button:hover { background: #124e65; }

        table {
            width: 100%;
            border-collapse: collapse;
            background: white;
        }

        th, td {
            padding: 12px;
            border-bottom: 1px solid #ddd;
            text-align: center;
        }

        th {
            background: #173b65;
            color: white;
        }

        .table-wrap { overflow-x: auto; }

        .message {
            color: #176b45;
            font-weight: bold;
        }

        .error {
            color: #b00020;
            font-weight: bold;
        }

        .latest-card {
            background: white;
            padding: 22px;
            border-radius: 12px;
            box-shadow: 0 2px 8px #00000012;
            margin: 25px 0;
            border-left: 5px solid #176b87;
        }

        .latest-card h2 {
            color: #173b65;
            margin-top: 0;
        }

        .latest-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 15px;
        }

        .latest-item {
            background: #f4f6f9;
            padding: 14px;
            border-radius: 8px;
        }

        .latest-item span {
            display: block;
            color: #666;
            font-size: 13px;
            margin-bottom: 7px;
        }

        .latest-item strong {
            color: #176b87;
            font-size: 19px;
        }

        .section-title {
            color: #173b65;
            margin-top: 35px;
        }
    </style>
</head>

<body>

<h1>FitTrack AI</h1>
<p>Your Personal Fitness Data Science Dashboard</p>

{% if message %}
<p class="message">{{ message }}</p>
{% endif %}

{% if error %}
<p class="error">{{ error }}</p>
{% endif %}

<div class="panel">
    <h2>Add Daily Fitness Record</h2>

    <form action="/add-record" method="POST">

        <label>Date</label>
        <input type="date" name="record_date" required>

        <label>Weight (kg)</label>
        <input type="number" name="weight_kg" step="0.01" min="0.01" required>

        <label>Height (cm)</label>
        <input type="number" name="height_cm" step="0.01" min="0.01" required>

        <label>Workout Minutes</label>
        <input type="number" name="workout_minutes" min="0" required>

        <label>Calories Consumed</label>
        <input type="number" name="calories_consumed" min="0" required>

        <label>Calories Burned</label>
        <input type="number" name="calories_burned" min="0" required>

        <label>Sleep Hours</label>
        <input type="number" name="sleep_hours" step="0.1" min="0" required>

        <label>Daily Steps</label>
        <input type="number" name="steps" min="0" required>

        <button type="submit">Save Fitness Record</button>

    </form>
</div>

<h2 class="section-title">Dashboard Overview</h2>

<div class="cards">

    <div class="card">
        <h3>Total Records</h3>
        <div class="value">{{ total }}</div>
    </div>

    <div class="card">
        <h3>Average Weight</h3>
        <div class="value">{{ avg_weight }} kg</div>
    </div>

    <div class="card">
        <h3>Average Steps</h3>
        <div class="value">{{ avg_steps }}</div>
    </div>

    <div class="card">
        <h3>Average Sleep</h3>
        <div class="value">{{ avg_sleep }} hrs</div>
    </div>

</div>

<div class="latest-card">
    <h2>Latest Fitness Record</h2>

    <div class="latest-grid">

        <div class="latest-item">
            <span>Date</span>
            <strong>{{ latest_record['record_date'] }}</strong>
        </div>

        <div class="latest-item">
            <span>Weight</span>
            <strong>{{ latest_record['weight_kg'] }} kg</strong>
        </div>

        <div class="latest-item">
            <span>Height</span>
            <strong>{{ latest_record['height_cm'] }} cm</strong>
        </div>

        <div class="latest-item">
            <span>Workout</span>
            <strong>{{ latest_record['workout_minutes'] }} min</strong>
        </div>

        <div class="latest-item">
            <span>Calories Consumed</span>
            <strong>{{ latest_record['calories_consumed'] }}</strong>
        </div>

        <div class="latest-item">
            <span>Calories Burned</span>
            <strong>{{ latest_record['calories_burned'] }}</strong>
        </div>

        <div class="latest-item">
            <span>Sleep</span>
            <strong>{{ latest_record['sleep_hours'] }} hrs</strong>
        </div>

        <div class="latest-item">
            <span>Daily Steps</span>
            <strong>{{ latest_record['steps'] }}</strong>
        </div>

    </div>
</div>

<h2 class="section-title">Fitness Progress Analytics</h2>

<div class="cards">

    <div class="card">
        <h3>Weight Change</h3>
        <div class="value">{{ weight_change }} kg</div>
        <p>Latest weight minus first recorded weight</p>
    </div>

    <div class="card">
        <h3>Total Workout</h3>
        <div class="value">{{ total_workout }}</div>
        <p>Total workout minutes</p>
    </div>

    <div class="card">
        <h3>Average Workout</h3>
        <div class="value">{{ avg_workout }}</div>
        <p>Minutes per recorded day</p>
    </div>

    <div class="card">
        <h3>Total Steps</h3>
        <div class="value">{{ total_steps }}</div>
        <p>Steps across all records</p>
    </div>

    <div class="card">
        <h3>Fitness Progress Score</h3>
        <div class="value">{{ fitness_score }}/100</div>
        <p>{{ fitness_level }}</p>
        <small>Illustrative score based on workout, steps and sleep.</small>
    </div>

    <div class="card">
        <h3>Score Breakdown</h3>

        <div class="score-row">
            <div class="score-label">
                <span>Workout</span>
                <span>{{ workout_score }} / 40</span>
            </div>
            <div class="progress-track">
                <div class="progress-fill" style="width: {{ workout_score / 40 * 100 }}%;"></div>
            </div>
        </div>

        <div class="score-row">
            <div class="score-label">
                <span>Steps</span>
                <span>{{ steps_score }} / 35</span>
            </div>
            <div class="progress-track">
                <div class="progress-fill" style="width: {{ steps_score / 35 * 100 }}%;"></div>
            </div>
        </div>

        <div class="score-row">
            <div class="score-label">
                <span>Sleep</span>
                <span>{{ sleep_score }} / 25</span>
            </div>
            <div class="progress-track">
                <div class="progress-fill" style="width: {{ sleep_score / 25 * 100 }}%;"></div>
            </div>
        </div>

        <p><strong>Total Score: {{ fitness_score }} / 100</strong></p>
    </div>

    <div class="card">
        <h3>Latest BMI</h3>
        <div class="value">{{ latest_bmi }}</div>
        <p>{{ bmi_category }}</p>
    </div>

</div>

<h2 class="section-title">Fitness Insights</h2>

<div class="cards">
    <div class="card">
        <h3>Weight Trend</h3>
        <div class="value">{{ weight_trend }}</div>
        <p>{{ weight_insight }}</p>
    </div>

    <div class="card">
        <h3>Workout Analysis</h3>
        <div class="value">{{ workout_level }}</div>
        <p>{{ workout_insight }}</p>
    </div>

    <div class="card">
        <h3>Sleep Analysis</h3>
        <div class="value">{{ sleep_level }}</div>
        <p>{{ sleep_insight }}</p>
    </div>
</div>

<h2 class="section-title">Fitness Visualizations</h2>

<div class="charts">

    <div class="panel">
        <h3>Weight Trend</h3>
        <img src="/static/weight.png">
    </div>

    <div class="panel">
        <h3>Daily Steps</h3>
        <img src="/static/steps.png">
    </div>

    <div class="panel">
        <h3>Calories Comparison</h3>
        <img src="/static/calories.png">
    </div>

    <div class="panel">
        <h3>Fitness Progress Trend</h3>
        <img src="/static/fitness_progress.png">
    </div>

</div>

<div class="panel">
    <h2>Reports & Analytics</h2>

    <h3>Machine Learning Report</h3>
    <p><a href="/reports/ml-evaluation">View ML Evaluation Report</a></p>

    <h3>Machine Learning Model Comparison</h3>
    <img src="/reports/ml-chart/model-comparison" style="max-width:100%;">

    <h3>Weight Prediction Comparison</h3>
    <img src="/reports/ml-chart/prediction-comparison" style="max-width:100%;">

    <h3>Machine Learning Insights</h3>
    <div class="card">
        <h4>Best Current Model</h4>
        <p>Ridge Regression</p>

        <h4>Lowest Mean Absolute Error</h4>
        <p>0.534 kg</p>

        <h4>Training Records</h4>
        <p>6 Records</p>

        <h4>Testing Records</h4>
        <p>2 Records</p>

        <h4>Dataset Limitation</h4>
        <p>Current dataset is very small. Model predictions are experimental and should not be treated as health forecasts.</p>
    </div>

    <h3>Data Quality & Dataset Growth</h3>
    <p><a href="/reports/data-quality">View Data Quality Report</a></p>

    <h3>Fitness Data Export Center</h3>
    <p><a href="/export/csv">Download Fitness Data (CSV)</a></p>
    <p><a href="/export/excel">Download Fitness Data (Excel)</a></p>

    <h3>Weekly Fitness Reports</h3>
    <p><a href="/reports/download/weekly">Download Weekly Report</a></p>
    <p><a href="/reports/download/weekly_csv">Download Weekly CSV</a></p>

    <h3>Monthly Fitness Reports</h3>
    <p><a href="/reports/download/monthly">Download Monthly Report</a></p>
    <p><a href="/reports/download/monthly_csv">Download Monthly CSV</a></p>

    <h3>Weekly Charts</h3>
    <img src="/reports/chart/weekly_weight" style="max-width:100%">
    <img src="/reports/chart/weekly_workout" style="max-width:100%">
    <img src="/reports/chart/weekly_steps" style="max-width:100%">
    <img src="/reports/chart/weekly_calories" style="max-width:100%">

    <h3>Monthly Charts</h3>
    <img src="/reports/chart/monthly_weight" style="max-width:100%">
    <img src="/reports/chart/monthly_workout" style="max-width:100%">
    <img src="/reports/chart/monthly_steps" style="max-width:100%">
    <img src="/reports/chart/monthly_calories" style="max-width:100%">
</div>

<div class="panel">
    <h2>Fitness Records</h2>

    <div class="table-wrap">
        <table>
            <tr>
                <th>Date</th>
                <th>Weight</th>
                <th>Workout</th>
                <th>Calories In</th>
                <th>Calories Out</th>
                <th>Sleep</th>
                <th>Steps</th>
            </tr>

            {% for row in records %}
            <tr>
                <td>{{ row.record_date }}</td>
                <td>{{ row.weight_kg }}</td>
                <td>{{ row.workout_minutes }}</td>
                <td>{{ row.calories_consumed }}</td>
                <td>{{ row.calories_burned }}</td>
                <td>{{ row.sleep_hours }}</td>
                <td>{{ row.steps }}</td>
            </tr>
            {% endfor %}

        </table>
    </div>
</div>

</body>
</html>
"""


def load_dashboard_data():

    db = get_connection()

    if db is None:
        return None

    try:
        df = pd.read_sql(
            "SELECT * FROM fitness_records ORDER BY record_date, id",
            db
        )
        return df

    finally:
        db.close()


def create_dashboard_charts(df):

    os.makedirs("static", exist_ok=True)

    plt.figure(figsize=(8, 4))
    plt.plot(df["record_date"], df["weight_kg"], marker="o")
    plt.title("Weight Trend")
    plt.xlabel("Date")
    plt.ylabel("Weight (kg)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("static/weight.png")
    plt.close()

    plt.figure(figsize=(8, 4))
    plt.bar(df["record_date"].astype(str), df["steps"])
    plt.title("Daily Steps")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("static/steps.png")
    plt.close()

    plt.figure(figsize=(8, 4))
    plt.plot(
        df["record_date"],
        df["calories_consumed"],
        marker="o",
        label="Consumed"
    )

    plt.plot(
        df["record_date"],
        df["calories_burned"],
        marker="o",
        label="Burned"
    )

    plt.title("Calories Comparison")
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("static/calories.png")
    plt.close()


    # Daily Fitness Progress Trend
    daily_progress = (
        df.groupby("record_date")
        [["workout_minutes", "steps", "sleep_hours"]]
        .mean()
        .reset_index()
    )

    daily_progress["fitness_score"] = (
        (daily_progress["workout_minutes"] / 60).clip(0, 1) * 40
        + (daily_progress["steps"] / 10000).clip(0, 1) * 35
        + (daily_progress["sleep_hours"] / 8).clip(0, 1) * 25
    )

    plt.figure(figsize=(8, 4))
    plt.plot(
        daily_progress["record_date"],
        daily_progress["fitness_score"],
        marker="o"
    )
    plt.title("Daily Fitness Progress Score")
    plt.xlabel("Date")
    plt.ylabel("Fitness Score (0-100)")
    plt.ylim(0, 100)
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("static/fitness_progress.png")
    plt.close()


@app.route("/")
def dashboard():

    df = load_dashboard_data()

    if df is None:
        return "Database connection failed. Please check MySQL."

    if df.empty:
        return "No fitness data available."

    create_dashboard_charts(df)

    weight_change = round(
        float(df.iloc[-1]["weight_kg"] - df.iloc[0]["weight_kg"]), 2
    )

    total_workout = int(df["workout_minutes"].sum())

    avg_workout = round(
        float(df["workout_minutes"].mean()), 2
    )

    total_steps = int(df["steps"].sum())

    latest_weight = float(df.iloc[-1]["weight_kg"])
    latest_height = float(df.iloc[-1]["height_cm"]) / 100

    latest_bmi = round(latest_weight / (latest_height ** 2), 2)

    if latest_bmi < 18.5:
        bmi_category = "Underweight"
    elif latest_bmi < 25:
        bmi_category = "Normal range"
    elif latest_bmi < 30:
        bmi_category = "Overweight"
    else:
        bmi_category = "Obesity range"

    weight_difference = round(
        float(df.iloc[-1]["weight_kg"] - df.iloc[0]["weight_kg"]), 2
    )

    if weight_difference > 0.2:
        weight_trend = "Increasing"
    elif weight_difference < -0.2:
        weight_trend = "Decreasing"
    else:
        weight_trend = "Stable"

    weight_insight = (
        f"Weight changed by {weight_difference} kg "
        "from the first to the latest record."
    )

    if avg_workout >= 60:
        workout_level = "High"
    elif avg_workout >= 30:
        workout_level = "Moderate"
    else:
        workout_level = "Low"

    workout_insight = (
        f"Average workout time is {avg_workout} minutes per record."
    )

    avg_sleep = round(float(df["sleep_hours"].mean()), 2)

    # Fitness Progress Score (educational tracking metric)
    workout_score = min(float(avg_workout) / 60, 1) * 40
    steps_score = min(float(df["steps"].mean()) / 10000, 1) * 35
    sleep_score = min(float(avg_sleep) / 8, 1) * 25

    fitness_score = round(
        workout_score + steps_score + sleep_score
    )

    if fitness_score >= 80:
        fitness_level = "Excellent"
    elif fitness_score >= 60:
        fitness_level = "Good"
    elif fitness_score >= 40:
        fitness_level = "Moderate"
    else:
        fitness_level = "Needs Improvement"


    if avg_sleep < 7:
        sleep_level = "Below 7 hours"
        sleep_insight = (
            f"Average sleep is {avg_sleep} hours. "
            "Consider reviewing your sleep routine."
        )
    else:
        sleep_level = "7+ hours"
        sleep_insight = (
            f"Average sleep is {avg_sleep} hours per record."
        )

    return render_template_string(
        HTML,
        total=len(df),
        avg_weight=round(df["weight_kg"].mean(), 2),
        avg_steps=round(df["steps"].mean()),
        avg_sleep=round(df["sleep_hours"].mean(), 2),
        records=df.to_dict(orient="records"),
        latest_record=df.iloc[-1].to_dict(),
        weight_change=weight_change,
        total_workout=total_workout,
        avg_workout=avg_workout,
        total_steps=total_steps,
        latest_bmi=latest_bmi,
        bmi_category=bmi_category,
        weight_trend=weight_trend,
        weight_insight=weight_insight,
        workout_level=workout_level,
        workout_insight=workout_insight,
        workout_score=round(workout_score, 1),
        steps_score=round(steps_score, 1),
        sleep_score=round(sleep_score, 1),
        fitness_score=fitness_score,
        fitness_level=fitness_level,
        sleep_level=sleep_level,
        sleep_insight=sleep_insight,
        message=request.args.get("message"),
        error=request.args.get("error")
    )


@app.route("/add-record", methods=["POST"])
def add_record():

    db = get_connection()

    if db is None:
        return redirect("/?error=Database+connection+failed")

    try:
        record_date = request.form["record_date"]
        weight = float(request.form["weight_kg"])
        height = float(request.form["height_cm"])
        workout = int(request.form["workout_minutes"])
        consumed = int(request.form["calories_consumed"])
        burned = int(request.form["calories_burned"])
        sleep = float(request.form["sleep_hours"])
        steps = int(request.form["steps"])

        if (
            weight <= 0 or height <= 0 or
            workout < 0 or consumed < 0 or
            burned < 0 or sleep < 0 or steps < 0
        ):
            return redirect("/?error=Please+enter+valid+values")

        cursor = db.cursor()

        cursor.execute(
            "SELECT id FROM fitness_records WHERE record_date = %s ORDER BY id DESC LIMIT 1",
            (record_date,)
        )

        existing = cursor.fetchone()

        values = (
            record_date, weight, height, workout,
            consumed, burned, sleep, steps
        )

        if existing:
            cursor.execute("""
                UPDATE fitness_records
                SET record_date=%s, weight_kg=%s, height_cm=%s,
                    workout_minutes=%s, calories_consumed=%s,
                    calories_burned=%s, sleep_hours=%s, steps=%s
                WHERE id=%s
            """, values + (existing[0],))

        else:
            cursor.execute("""
                INSERT INTO fitness_records
                (record_date, weight_kg, height_cm, workout_minutes,
                 calories_consumed, calories_burned, sleep_hours, steps)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, values)

        db.commit()
        cursor.close()

        return redirect("/?message=Fitness+record+saved+successfully")

    except (ValueError, KeyError):
        db.rollback()
        return redirect("/?error=Invalid+input")

    except Exception as error:
        db.rollback()
        print("Record Save Error:", error)
        return redirect("/?error=Could+not+save+record")

    finally:
        db.close()


# ==============================
# FITTRACK AI REPORT ROUTES
# ==============================

@app.route("/reports/download/<report_type>")
def download_report(report_type):

    report_files = {
        "weekly": "reports/weekly_report.txt",
        "weekly_csv": "reports/weekly_data.csv",
        "monthly": "reports/monthly_report.txt",
        "monthly_csv": "reports/monthly_data.csv"
    }

    if report_type not in report_files:
        abort(404)

    file_path = Path(report_files[report_type])

    if not file_path.is_file():
        abort(404)

    return send_file(file_path.resolve(), as_attachment=True)


@app.route("/reports/chart/<chart_name>")
def show_report_chart(chart_name):

    chart_files = {
        "weekly_weight": "reports/charts/weekly_weight.png",
        "weekly_workout": "reports/charts/weekly_workout.png",
        "weekly_steps": "reports/charts/weekly_steps.png",
        "weekly_calories": "reports/charts/weekly_calories.png",
        "monthly_weight": "reports/charts/monthly_weight.png",
        "monthly_workout": "reports/charts/monthly_workout.png",
        "monthly_steps": "reports/charts/monthly_steps.png",
        "monthly_calories": "reports/charts/monthly_calories.png"
    }

    if chart_name not in chart_files:
        abort(404)

    file_path = Path(chart_files[chart_name])

    if not file_path.is_file():
        abort(404)

    return send_file(file_path.resolve(), mimetype="image/png")




@app.route("/reports/ml-evaluation")
def ml_evaluation_report():
    report_path = Path("reports/ml_evaluation_report.txt")
    if not report_path.is_file():
        abort(404)
    return send_file(report_path.resolve(), mimetype="text/plain")

@app.route("/reports/ml-chart/<chart_name>")
def show_ml_chart(chart_name):
    chart_files = {
        "model-comparison": "data/ml/model_comparison_chart.png",
        "prediction-comparison": "data/ml/weight_prediction_comparison.png"
    }

    if chart_name not in chart_files:
        abort(404)

    file_path = Path(chart_files[chart_name])

    if not file_path.is_file():
        abort(404)

    return send_file(file_path.resolve(), mimetype="image/png")

@app.route("/reports/data-quality")
def data_quality_dashboard():
    df = clean_fitness_data()

    if df is None or df.empty:
        return "No fitness data available."

    checks = {
        "weight_kg": df["weight_kg"] <= 0,
        "height_cm": df["height_cm"] <= 0,
        "workout_minutes": df["workout_minutes"] < 0,
        "calories_consumed": df["calories_consumed"] < 0,
        "calories_burned": df["calories_burned"] < 0,
        "sleep_hours": df["sleep_hours"] < 0,
        "steps": df["steps"] < 0
    }

    missing = df.isnull().sum().to_dict()
    invalid = {column: int(condition.sum()) for column, condition in checks.items()}

    return render_template_string("""
    <html>
    <head>
        <title>FitTrack AI - Data Quality</title>
        <style>
            body { font-family: Arial; background: #f4f6f9; padding: 25px; }
            .panel { background: white; padding: 20px; margin: 15px 0; border-radius: 10px; }
            h1, h2 { color: #26364a; }
        </style>
    </head>
    <body>
        <h1>FitTrack AI - Data Quality Report</h1>
        <div class="panel">
            <h2>Dataset Information</h2>
            <p>Total Records: {{ total }}</p>
            <p>Total Columns: {{ columns }}</p>
            <p>Duplicate Records: {{ duplicates }}</p>
        </div>
        <div class="panel">
            <h2>Missing Values</h2>
            {% for name, count in missing.items() %}
                <p>{{ name }}: {{ count }}</p>
            {% endfor %}
        </div>
        <div class="panel">
            <h2>Invalid Fitness Values</h2>
            {% for name, count in invalid.items() %}
                <p>{{ name }}: {{ count }}</p>
            {% endfor %}
        </div>
        <div class="panel">
            <h2>Dataset Growth Analysis</h2>
            <p>Current Records: {{ total }}</p>
            <p>Target Records: 100</p>
            <p>Records Needed: {{ needed }}</p>
            <p>Dataset Status: {{ status }}</p>
        </div>
        <p><a href="/">Back to Dashboard</a></p>
    </body>
    </html>
    """, total=len(df), columns=len(df.columns),
        duplicates=int(df.duplicated().sum()),
        missing=missing, invalid=invalid,
        needed=max(0, 100 - len(df)),
        status="Very Small" if len(df) < 30 else ("Growing" if len(df) < 100 else "Good Starting Size"))


@app.route("/export/csv")
def download_fitness_csv():
    file_path = Path("data/processed/fittrack_cleaned_data.csv")
    if not file_path.is_file():
        abort(404)
    return send_file(file_path.resolve(), as_attachment=True,
                     download_name="FitTrack_AI_Data.csv")


@app.route("/export/excel")
def download_fitness_excel():
    file_path = Path("data/processed/fittrack_cleaned_data.xlsx")
    if not file_path.is_file():
        abort(404)
    return send_file(file_path.resolve(), as_attachment=True,
                     download_name="FitTrack_AI_Data.xlsx")
if __name__ == "__main__":
    app.run(debug=False)