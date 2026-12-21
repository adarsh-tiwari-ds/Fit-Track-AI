from pathlib import Path
import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from flask import Flask, render_template_string, request, redirect, send_file, abort, session, url_for
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from database.connection import get_connection
from analysis.clean_data import clean_fitness_data

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("RENDER") == "true"




def create_dashboard_charts(df, user_id):
    chart_dir = Path("static") / "user_charts" / str(user_id)
    chart_dir.mkdir(parents=True, exist_ok=True)

    import matplotlib.patheffects as pe
    import numpy as np

    BG = "#080d1b"
    PANEL = "#111a30"
    TEXT = "#eaf0ff"
    MUTED = "#9aaaca"
    PURPLE = "#9b70ff"
    BLUE = "#35c5ff"
    CYAN = "#45e6d0"

    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": "#344568",
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": TEXT,
        "font.family": "DejaVu Sans",
    })

    dates = df["record_date"].astype(str).tolist()
    x = np.arange(len(df))

    def finish(fig, filename):
        fig.savefig(
            chart_dir / filename,
            dpi=220,
            facecolor=BG,
            edgecolor=BG,
            bbox_inches="tight",
            pad_inches=0.25
        )
        plt.close(fig)

    def style_axis(ax, title, ylabel=None):
        ax.set_title(title, color=TEXT, fontsize=16, fontweight="bold", pad=18)
        if ylabel:
            ax.set_ylabel(ylabel, color=MUTED, labelpad=10)
        ax.grid(True, color="#53678f", alpha=0.17, linestyle="--")
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color("#344568")
        ax.tick_params(colors=MUTED, labelsize=9)

    # 1. PREMIUM WEIGHT TREND
    fig, ax = plt.subplots(figsize=(10, 5))
    values = df["weight_kg"].astype(float).to_numpy()

    ax.plot(x, values, color=PURPLE, linewidth=9, alpha=0.10)
    ax.plot(x, values, color=BLUE, linewidth=5, alpha=0.18)
    line, = ax.plot(
        x, values, color="#9d8aff", linewidth=2.8,
        marker="o", markersize=8,
        markerfacecolor=BLUE,
        markeredgecolor="white",
        markeredgewidth=1.4
    )
    line.set_path_effects([
        pe.Stroke(linewidth=5, foreground=PURPLE, alpha=0.35),
        pe.Normal()
    ])

    ax.fill_between(x, values, min(values) - 1, color=PURPLE, alpha=0.10)
    ax.set_xticks(x)
    ax.set_xticklabels(dates, rotation=35, ha="right")
    style_axis(ax, "WEIGHT TREND", "Weight (kg)")
    ax.margins(x=0.08, y=0.22)
    finish(fig, "weight.png")

    # 2. ACTUAL 3D DAILY STEPS
    fig = plt.figure(figsize=(10, 5.5), facecolor=BG)
    ax = fig.add_subplot(111, projection="3d")
    steps = df["steps"].astype(float).to_numpy()

    colors = [PURPLE if i % 2 == 0 else BLUE for i in range(len(x))]
    ax.bar3d(
        x, np.zeros(len(x)), np.zeros(len(x)),
        0.62, 0.55, steps,
        color=colors, alpha=0.92,
        shade=True, edgecolor="#a9caff",
        linewidth=0.45
    )

    ax.set_title("DAILY STEPS", color=TEXT, fontsize=16, fontweight="bold", pad=20)
    ax.set_zlabel("Steps", color=MUTED, labelpad=8)
    ax.set_xticks(x + 0.3)
    ax.set_xticklabels(dates, rotation=30, ha="right", fontsize=8, color=MUTED)
    ax.set_yticks([])
    ax.tick_params(axis="z", colors=MUTED, labelsize=8)
    ax.set_facecolor(PANEL)
    ax.xaxis.set_pane_color((0.06, 0.10, 0.18, 1))
    ax.yaxis.set_pane_color((0.06, 0.10, 0.18, 1))
    ax.zaxis.set_pane_color((0.04, 0.07, 0.13, 1))
    ax.view_init(elev=25, azim=-58)
    ax.grid(True, alpha=0.15)
    finish(fig, "steps.png")

    # 3. PREMIUM CALORIES COMPARISON
    fig, ax = plt.subplots(figsize=(10, 5))
    consumed = df["calories_consumed"].astype(float).to_numpy()
    burned = df["calories_burned"].astype(float).to_numpy()
    width = 0.34

    bars1 = ax.bar(
        x - width / 2, consumed, width,
        color=PURPLE, edgecolor="#c4adff",
        linewidth=0.8, alpha=0.92, label="Consumed"
    )
    bars2 = ax.bar(
        x + width / 2, burned, width,
        color=BLUE, edgecolor="#a7eaff",
        linewidth=0.8, alpha=0.92, label="Burned"
    )

    for bars in (bars1, bars2):
        for bar in bars:
            bar.set_path_effects([
                pe.SimplePatchShadow(offset=(2, -2), alpha=0.35),
                pe.Normal()
            ])

    ax.set_xticks(x)
    ax.set_xticklabels(dates, rotation=35, ha="right")
    ax.legend(
        facecolor="#1b2945", edgecolor="#465b83",
        labelcolor=TEXT, framealpha=0.95
    )
    style_axis(ax, "CALORIES COMPARISON", "Calories")
    ax.margins(x=0.08, y=0.18)
    finish(fig, "calories.png")

    # 4. FITNESS PROGRESS
    daily_progress = (
        df.groupby("record_date")[["workout_minutes", "steps", "sleep_hours"]]
        .mean()
        .reset_index()
    )

    daily_progress["fitness_score"] = (
        (daily_progress["workout_minutes"] / 60).clip(0, 1) * 40
        + (daily_progress["steps"] / 10000).clip(0, 1) * 35
        + (daily_progress["sleep_hours"] / 8).clip(0, 1) * 25
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    progress_x = np.arange(len(daily_progress))
    scores = daily_progress["fitness_score"].to_numpy()

    ax.axhspan(0, 50, color="#ff647c", alpha=0.035)
    ax.axhspan(50, 75, color="#ffc76b", alpha=0.035)
    ax.axhspan(75, 100, color=CYAN, alpha=0.035)

    ax.plot(progress_x, scores, color=BLUE, linewidth=10, alpha=0.10)
    ax.plot(progress_x, scores, color=PURPLE, linewidth=5, alpha=0.25)
    line, = ax.plot(
        progress_x, scores, color=CYAN, linewidth=3,
        marker="o", markersize=8,
        markerfacecolor=PURPLE,
        markeredgecolor="white",
        markeredgewidth=1.3
    )
    line.set_path_effects([
        pe.Stroke(linewidth=5, foreground=BLUE, alpha=0.35),
        pe.Normal()
    ])

    ax.fill_between(progress_x, scores, 0, color=BLUE, alpha=0.10)
    ax.set_xticks(progress_x)
    ax.set_xticklabels(
        daily_progress["record_date"].astype(str),
        rotation=35, ha="right"
    )
    ax.set_ylim(0, 100)
    style_axis(ax, "FITNESS PROGRESS SCORE", "Score (0-100)")
    finish(fig, "fitness_progress.png")


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>FitTrack AI Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">


<style>
    * {
        box-sizing: border-box;
    }

    body {
        font-family: 'Segoe UI', Arial, sans-serif;
        background:
            radial-gradient(ellipse at 10% 0%, #302052 0%, transparent 38%),
            radial-gradient(ellipse at 90% 10%, #102b50 0%, transparent 35%),
            linear-gradient(135deg, #080d1b, #111a30 55%, #0b1020);
        margin: 0;
        padding: 30px;
        color: #edf2ff;
        min-height: 100vh;
    }

    h1 {
        color: #ffffff;
        font-size: 34px;
        letter-spacing: 1px;
        text-shadow: 0 0 22px #648cff70;
    }

    h2, .section-title {
        color: #c9d7ff;
        margin-top: 35px;
    }

    p {
        color: #aab8d4;
    }

    .cards {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 20px;
        margin: 25px 0;
    }

    .card, .panel {
        background: linear-gradient(145deg, #202c47, #111a30);
        padding: 23px;
        border-radius: 18px;
        border: 1px solid #829cff30;
        box-shadow:
            0 12px 30px #00000055,
            inset 0 1px 1px #ffffff18;
        margin-bottom: 20px;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }

    .card:hover, .panel:hover {
        transform: translateY(-5px);
        box-shadow: 0 18px 38px #536dff35;
    }

    .card h3 {
        color: #aebde0;
    }

    .value {
        font-size: 30px;
        font-weight: 800;
        color: #72c7ff;
        text-shadow: 0 0 16px #399dff55;
    }

    .score-row {
        margin: 15px 0;
    }

    .score-label {
        display: flex;
        justify-content: space-between;
        margin-bottom: 7px;
        font-weight: bold;
        color: #dbe5ff;
    }

    .progress-track {
        width: 100%;
        height: 12px;
        background: #303c59;
        border-radius: 10px;
        overflow: hidden;
    }

    .progress-fill {
        height: 100%;
        border-radius: 10px;
        background: linear-gradient(90deg, #7657ff, #35c5ff);
        box-shadow: 0 0 12px #548cff;
    }

    .charts {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 20px;
    }

    img {
        max-width: 100%;
        border-radius: 12px;
    }

    input {
        width: 100%;
        padding: 12px;
        margin: 7px 0 15px;
        border: 1px solid #46577d;
        border-radius: 9px;
        background: #111b31;
        color: white;
        outline: none;
    }

    input:focus {
        border-color: #6b8cff;
        box-shadow: 0 0 12px #557bff55;
    }

    button {
        background: linear-gradient(135deg, #7255ff, #278eea);
        color: white;
        padding: 12px 22px;
        border: 0;
        border-radius: 9px;
        cursor: pointer;
        font-weight: bold;
        box-shadow: 0 5px 16px #536dff40;
        transition: transform 0.2s, box-shadow 0.2s;
    }

    button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 22px #648cff70;
    }

    table {
        width: 100%;
        border-collapse: collapse;
        background: #131e34;
        color: #e5edff;
    }

    th, td {
        padding: 13px;
        border-bottom: 1px solid #34415e;
        text-align: center;
    }

    th {
        background: linear-gradient(135deg, #493a83, #174c79);
        color: white;
    }

    tr:hover td {
        background: #263653;
    }

    .table-wrap {
        overflow-x: auto;
        border-radius: 12px;
    }

    .message {
        color: #64e6b0;
        font-weight: bold;
        background: #123b35;
        padding: 12px;
        border-radius: 9px;
    }

    .error {
        color: #ff8c9b;
        font-weight: bold;
    }

    .latest-card {
        background: linear-gradient(145deg, #202c47, #111a30);
        padding: 24px;
        border-radius: 18px;
        border: 1px solid #829cff40;
        box-shadow: 0 14px 35px #00000055;
        margin: 25px 0;
        border-left: 5px solid #8b6cff;
    }

    .latest-card h2 {
        color: #d5dcff;
        margin-top: 0;
    }

    .latest-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 15px;
    }

    .latest-item {
        background: linear-gradient(145deg, #263653, #17233a);
        padding: 16px;
        border-radius: 12px;
        border: 1px solid #718bca30;
    }

    .latest-item span {
        display: block;
        color: #aab8d4;
        font-size: 13px;
        margin-bottom: 7px;
    }

    .latest-item strong {
        color: #79caff;
        font-size: 19px;
    }

    a {
        color: #8bcaff;
    }

    @media (max-width: 600px) {
        body {
            padding: 15px;
        }

        h1 {
            font-size: 27px;
        }

        .charts {
            grid-template-columns: 1fr;
        }

        .card, .panel, .latest-card {
            padding: 16px;
        }
    }

    /* PREMIUM 3D LUXURY DASHBOARD UPGRADE */

    body {
        background:
            radial-gradient(ellipse at 5% 5%, #392064 0%, transparent 35%),
            radial-gradient(ellipse at 95% 15%, #123d68 0%, transparent 35%),
            linear-gradient(135deg, #060914, #0c1428 55%, #080d1b);
        background-attachment: fixed;
    }

    h1 {
        font-size: clamp(32px, 5vw, 48px);
        font-weight: 900;
        letter-spacing: 1.5px;
        background: linear-gradient(90deg, #ffffff, #a88aff, #53d5ff);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 15px #7862ff55);
    }

    .cards {
        gap: 24px;
        perspective: 1000px;
    }

    .card, .panel, .latest-card {
        position: relative;
        overflow: hidden;
        background:
            linear-gradient(145deg, #202c49ee, #111a30f5 65%, #17213b);
        border: 1px solid #8b9fff40;
        border-radius: 22px;
        box-shadow:
            0 18px 35px #00000070,
            0 5px 15px #596eff18,
            inset 0 1px 1px #ffffff30,
            inset 0 -1px 1px #00000070;
        transition: transform 0.3s ease, box-shadow 0.3s ease,
                    border-color 0.3s ease;
    }

    .card::before, .panel::before, .latest-card::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 2px;
        background: linear-gradient(90deg, transparent, #a77aff, #42d7ff, transparent);
        opacity: 0.8;
    }

    .card::after {
        content: "";
        position: absolute;
        width: 130px;
        height: 130px;
        right: -65px;
        top: -65px;
        border-radius: 50%;
        background: #7555ff;
        filter: blur(65px);
        opacity: 0.22;
        pointer-events: none;
    }

    .card:hover, .panel:hover, .latest-card:hover {
        transform: translateY(-7px) rotateX(1deg);
        border-color: #9b8cff90;
        box-shadow:
            0 25px 45px #00000085,
            0 0 25px #745bff30,
            inset 0 1px 2px #ffffff35;
    }

    .card h3 {
        color: #bdcaff;
        font-size: 14px;
        letter-spacing: 1px;
        text-transform: uppercase;
    }

    .value {
        font-size: clamp(27px, 3vw, 36px);
        font-weight: 900;
        background: linear-gradient(100deg, #ffffff, #8bcaff, #b69aff);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 0 10px #479dff55);
    }

    .latest-card {
        border-left: 4px solid #9672ff;
        box-shadow:
            0 20px 45px #00000075,
            0 0 25px #7255ff20,
            inset 0 1px 2px #ffffff25;
    }

    .latest-item {
        background: linear-gradient(145deg, #2b3b60, #17243d);
        border: 1px solid #819cff38;
        border-radius: 15px;
        box-shadow:
            0 9px 18px #00000045,
            inset 0 1px 1px #ffffff20;
        transition: transform 0.25s ease, border-color 0.25s ease;
    }

    .latest-item:hover {
        transform: translateY(-4px);
        border-color: #65caff;
    }

    .latest-item strong {
        color: #83d4ff;
        text-shadow: 0 0 12px #39aaff55;
    }

    .charts {
        gap: 25px;
    }

    .charts img, .panel img {
        display: block;
        width: 100%;
        border: 1px solid #657fc455;
        border-radius: 16px;
        box-shadow:
            0 12px 30px #00000065,
            0 0 18px #655cff20,
            inset 0 1px 1px #ffffff20;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .charts img:hover, .panel img:hover {
        transform: scale(1.015);
        box-shadow: 0 15px 35px #536dff40;
    }

    .progress-track {
        height: 14px;
        background: #080f20;
        border: 1px solid #52658b55;
        box-shadow: inset 0 3px 7px #00000080;
    }

    .progress-fill {
        background: linear-gradient(90deg, #7657ff, #438eff, #35d6ff);
        box-shadow: 0 0 14px #548cff, inset 0 1px 2px #ffffff65;
    }

    input {
        border: 1px solid #52658b;
        border-radius: 11px;
        background: linear-gradient(145deg, #0d172b, #17243d);
        box-shadow: inset 0 3px 8px #00000055;
        transition: border-color 0.2s, box-shadow 0.2s;
    }

    input:focus {
        border-color: #8c79ff;
        box-shadow: 0 0 16px #7255ff55, inset 0 2px 5px #00000055;
    }

    button {
        background: linear-gradient(120deg, #7855ff, #386de8, #22a9e9);
        border: 1px solid #a6baff55;
        border-radius: 11px;
        box-shadow:
            0 7px 18px #4b65ff45,
            inset 0 1px 1px #ffffff55;
        transition: all 0.25s ease;
    }

    button:hover {
        transform: translateY(-3px) scale(1.02);
        box-shadow: 0 12px 25px #547bff70, 0 0 15px #7255ff45;
    }

    .table-wrap {
        border: 1px solid #6378a844;
        box-shadow: 0 15px 30px #00000055;
    }

    table {
        background: #111b30;
    }

    th {
        background: linear-gradient(120deg, #493a83, #174c79);
    }

    @media (max-width: 600px) {
        .card:hover, .panel:hover, .latest-card:hover {
            transform: translateY(-3px);
        }

        .charts img:hover {
            transform: none;
        }
    }


    /* LUXURY ANIMATED HEADER UPGRADE */

    body > div:first-of-type {
        padding: 12px 16px;
        background: linear-gradient(110deg, #151d35, #242044, #132b48);
        border: 1px solid #8b7cff45;
        border-radius: 16px;
        box-shadow: 0 10px 30px #00000055,
                    inset 0 1px 1px #ffffff18;
    }

    body > div:first-of-type a {
        border-radius: 10px !important;
        transition: all .3s ease;
        box-shadow: 0 5px 18px #ff405b35;
    }

    body > div:first-of-type a:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 24px #ff405b70;
    }

    body > h1 {
        font-size: clamp(34px, 5vw, 52px);
        font-weight: 900;
        letter-spacing: 1.5px;
        background: linear-gradient(100deg, #ffffff, #9b8cff, #52d7ff);
        background-size: 200% auto;
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: luxuryTitle 5s ease infinite;
        filter: drop-shadow(0 0 18px #7766ff55);
    }

    @keyframes luxuryTitle {
        0%, 100% { background-position: 0% center; }
        50% { background-position: 100% center; }
    }

    .section-title {
        color: #dce5ff;
        font-size: 25px;
        font-weight: 800;
        letter-spacing: .5px;
        padding-bottom: 12px;
        border-bottom: 1px solid #8b7cff45;
        text-shadow: 0 0 16px #7568ff45;
    }

    .panel h2, .latest-card h2 {
        color: #e3e8ff;
        font-weight: 800;
        letter-spacing: .4px;
    }

    @media (max-width: 600px) {
        body > h1 {
            font-size: 34px;
        }

        body > div:first-of-type {
            padding: 9px;
        }

        .section-title {
            font-size: 21px;
        }
    }


    /* FITTRACK PREMIUM STICKY NAVIGATION */

    html {
        scroll-behavior: smooth;
        scroll-padding-top: 100px;
    }

    .premium-nav {
        position: sticky;
        top: 10px;
        z-index: 999;
        display: flex;
        flex-wrap: nowrap;
        gap: 10px;
        align-items: center;
        overflow-x: auto;
        padding: 13px;
        margin: 22px 0 28px;
        border: 1px solid #9182ff55;
        border-radius: 16px;
        background: linear-gradient(120deg, #151d35ee, #29204eee, #102c45ee);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        box-shadow: 0 12px 30px #00000055,
                    inset 0 1px 1px #ffffff20;
        scrollbar-width: thin;
        scrollbar-color: #806cff #18213a;
    }

    .premium-nav a {
        flex: 0 0 auto;
        padding: 10px 17px;
        border: 1px solid #8d83ff45;
        border-radius: 10px;
        background: linear-gradient(135deg, #34305d, #173b59);
        color: #e7edff;
        text-decoration: none;
        font-size: 13px;
        font-weight: 750;
        letter-spacing: .3px;
        transition: all .25s ease;
    }

    .premium-nav a:hover {
        color: white;
        border-color: #65d5ff;
        background: linear-gradient(135deg, #7657ff, #168fc5);
        transform: translateY(-3px);
        box-shadow: 0 7px 20px #5d8dff65;
    }

    #add-record, #overview, #progress, #insights,
    #visualizations, #reports, #records {
        scroll-margin-top: 100px;
    }

    @media (max-width: 600px) {
        .premium-nav {
            gap: 8px;
            padding: 10px;
        }

        .premium-nav a {
            padding: 9px 13px;
            font-size: 12px;
        }
    }

</style>

</head>

<body>

<div style="display:flex; justify-content:flex-end; margin-bottom:15px;">
    <a href="/logout"
       style="background:#dc3545; color:white; padding:10px 18px;
              border-radius:6px; text-decoration:none; font-weight:bold;">
        Logout
    </a>
</div>

<h1>FitTrack AI</h1>
<p>Your Personal Fitness Data Science Dashboard</p>

<nav class="premium-nav">
    <a href="#overview">Overview</a>
    <a href="#add-record">Add Record</a>
    <a href="#progress">Progress</a>
    <a href="#insights">Insights</a>
    <a href="#visualizations">Charts</a>
    <a href="#reports">Reports</a>
    <a href="#records">Records</a>
</nav>

{% if message %}
<p class="message">{{ message }}</p>
{% endif %}

{% if error %}
<p class="error">{{ error }}</p>
{% endif %}

<div class="panel" id="add-record">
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

<h2 class="section-title" id="overview">Dashboard Overview</h2>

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

<h2 class="section-title" id="progress">Fitness Progress Analytics</h2>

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

<h2 class="section-title" id="insights">Fitness Insights</h2>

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

<h2 class="section-title" id="visualizations">Fitness Visualizations</h2>

<div class="charts">

    <div class="panel">
        <h3>Weight Trend</h3>
        <img src="/user-chart/weight.png">
    </div>

    <div class="panel">
        <h3>Daily Steps</h3>
        <img src="/user-chart/steps.png">
    </div>

    <div class="panel">
        <h3>Calories Comparison</h3>
        <img src="/user-chart/calories.png">
    </div>

    <div class="panel">
        <h3>Fitness Progress Trend</h3>
        <img src="/user-chart/fitness_progress.png">
    </div>

</div>

<div class="panel" id="reports">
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

<div class="panel" id="records">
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
                <th>Actions</th>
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
                <td>
                    <a href="/edit-record/{{ row.id }}">Edit</a>

                    <form action="/delete-record/{{ row.id }}"
                          method="POST"
                          style="display:inline;"
                          onsubmit="return confirm('Are you sure you want to delete this fitness record?');">
                        <button type="submit">Delete</button>
                    </form>
                </td>
            </tr>
            {% endfor %}

        </table>
    </div>
</div>

</body>
</html>
"""




def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return decorated_function


@app.route("/user-chart/<chart_name>")
@login_required
def user_dashboard_chart(chart_name):
    allowed = {"weight.png", "steps.png", "calories.png", "fitness_progress.png"}
    if chart_name not in allowed:
        abort(404)

    file_path = Path("static") / "user_charts" / str(session["user_id"]) / chart_name
    if not file_path.is_file():
        abort(404)

    return send_file(file_path.resolve(), mimetype="image/png")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            return "Enter valid details. Password must be at least 8 characters."

        db = get_connection()
        if db is None:
            return "Database connection failed.", 500

        try:
            cursor = db.cursor()
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                return "This email is already registered."

            password_hash = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (name, email, password_hash)
            )
            db.commit()
            return redirect(url_for("login"))
        except Exception:
            db.rollback()
            return "Account creation failed. Please try again.", 500
        finally:
            db.close()

    return render_template_string("""
    <h1>FitTrack AI - Create Account</h1>
    <form method="POST">
        <input name="name" placeholder="Your name" required><br><br>
        <input name="email" type="email" placeholder="Email" required><br><br>
        <input name="password" type="password" minlength="8" placeholder="Password (8+ characters)" required><br><br>
        <button type="submit">Sign Up</button>
    </form>
    <p>Already registered? <a href="/login">Login</a></p>
    """)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_connection()
        if db is None:
            return "Database connection failed.", 500

        try:
            cursor = db.cursor()
            cursor.execute(
                "SELECT id, name, password_hash FROM users WHERE email = %s",
                (email,)
            )
            user = cursor.fetchone()

            if user and check_password_hash(user[2], password):
                session.clear()
                session["user_id"] = user[0]
                session["user_name"] = user[1]
                return redirect(url_for("dashboard"))

            return "Invalid email or password."
        finally:
            db.close()

    return render_template_string("""
    <h1>FitTrack AI - Login</h1>
    <form method="POST">
        <input name="email" type="email" placeholder="Email" required><br><br>
        <input name="password" type="password" placeholder="Password" required><br><br>
        <button type="submit">Login</button>
    </form>
    <p><a href="/forgot-password">Forgot Password?</a></p>
    <p>New user? <a href="/signup">Create Account</a></p>
    """)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        generic_message = "If an account exists, a password reset link has been sent. Check your inbox."

        db = get_connection()
        if db is None:
            return "Database connection failed.", 500

        try:
            cursor = db.cursor()
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
        finally:
            db.close()

        if user:
            serializer = URLSafeTimedSerializer(app.secret_key)
            token = serializer.dumps(user[0], salt="fittrack-password-reset")
            reset_url = url_for("reset_password", token=token, _external=True)

            message = EmailMessage()
            message["Subject"] = "FitTrack AI - Password Reset"
            message["From"] = os.environ["MAIL_USERNAME"]
            message["To"] = email
            message.set_content(
                "You requested a password reset for FitTrack AI.\n\n"
                f"Open this link within 15 minutes:\n{reset_url}\n\n"
                "If you did not request this, ignore this email."
            )

            try:
                with smtplib.SMTP(
                    os.environ.get("MAIL_SERVER", "smtp.gmail.com"),
                    int(os.environ.get("MAIL_PORT", "587")),
                    timeout=20
                ) as smtp:
                    if os.environ.get("MAIL_USE_TLS", "True").lower() == "true":
                        smtp.starttls()
                    smtp.login(os.environ["MAIL_USERNAME"], os.environ["MAIL_PASSWORD"])
                    smtp.send_message(message)
            except Exception:
                app.logger.exception("Password reset email could not be sent")

        return generic_message

    return render_template_string("""
    <h1>Forgot Password - FitTrack AI</h1>
    <form method="POST">
        <input name="email" type="email" placeholder="Registered email" required><br><br>
        <button type="submit">Send Reset Link</button>
    </form>
    <p><a href="/login">Back to Login</a></p>
    """)


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    serializer = URLSafeTimedSerializer(app.secret_key)

    try:
        user_id = serializer.loads(
            token,
            salt="fittrack-password-reset",
            max_age=900
        )
    except (SignatureExpired, BadSignature):
        return "This reset link is invalid or expired. Request a new one.", 400

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if len(password) < 8:
            return "Password must be at least 8 characters.", 400
        if password != confirm:
            return "Passwords do not match.", 400

        db = get_connection()
        if db is None:
            return "Database connection failed.", 500

        try:
            cursor = db.cursor()
            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (generate_password_hash(password), user_id)
            )
            db.commit()
        except Exception:
            db.rollback()
            return "Password reset failed. Please try again.", 500
        finally:
            db.close()

        return redirect(url_for("login"))

    return render_template_string("""
    <h1>Reset Password - FitTrack AI</h1>
    <form method="POST">
        <input name="password" type="password" minlength="8" placeholder="New password" required><br><br>
        <input name="confirm_password" type="password" minlength="8" placeholder="Confirm new password" required><br><br>
        <button type="submit">Update Password</button>
    </form>
    """)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def load_dashboard_data(user_id):
    db = get_connection()

    if db is None:
        return None

    try:
        df = pd.read_sql(
            "SELECT * FROM fitness_records WHERE user_id = %s ORDER BY record_date, id",
            db,
            params=(user_id,)
        )
        return df
    finally:
        db.close()


@app.route("/")
@login_required
def dashboard():

    df = load_dashboard_data(session["user_id"])

    if df is None:
        return "Database connection failed. Please check MySQL."

    if df.empty:
        message_html = ""

        if request.args.get("message") == "Fitness record deleted successfully":
            message_html = """
                <p style="color: green; font-weight: bold; text-align: center;">
                    Fitness record deleted successfully!
                </p>
            """

        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Welcome to FitTrack AI</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: #f4f6f9;
                    margin: 0;
                    padding: 30px;
                }
                .container {
                    max-width: 600px;
                    margin: 30px auto;
                    background: white;
                    padding: 30px;
                    border-radius: 12px;
                }
                input {
                    width: 100%;
                    padding: 10px;
                    margin: 7px 0 15px;
                    box-sizing: border-box;
                }
                button {
                    background: #2563eb;
                    color: white;
                    padding: 12px 20px;
                    border: none;
                    border-radius: 6px;
                    cursor: pointer;
                }
                .logout {
                    float: right;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <a class="logout" href="/logout">Logout</a>
                <h1>Welcome to FitTrack AI!</h1>

                <!-- DELETE_MESSAGE -->

                <p>Your fitness journey starts here. Save your first fitness record to see your BMI, Fitness Score, charts and progress.</p>

                <h2>Add Your First Fitness Record</h2>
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

                    <button type="submit">Save My First Record</button>
                </form>
            </div>
        </body>
        </html>
        """.replace("<!-- DELETE_MESSAGE -->", message_html)


    create_dashboard_charts(df, session["user_id"])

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
@login_required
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

        user_id = session["user_id"]

        cursor.execute(
            "SELECT id FROM fitness_records WHERE record_date = %s AND user_id = %s ORDER BY id DESC LIMIT 1",
            (record_date, user_id)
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
                WHERE id=%s AND user_id=%s
            """, values + (existing[0], user_id))

        else:
            cursor.execute("""
                INSERT INTO fitness_records
                (record_date, weight_kg, height_cm, workout_minutes,
                 calories_consumed, calories_burned, sleep_hours, steps, user_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, values + (user_id,))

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


@app.route("/edit-record/<int:record_id>", methods=["GET", "POST"])
@login_required
def edit_record(record_id):

    db = get_connection()
    if db is None:
        abort(503)

    try:
        cursor = db.cursor()
        user_id = session["user_id"]

        cursor.execute("""
            SELECT id, record_date, weight_kg, height_cm,
                   workout_minutes, calories_consumed,
                   calories_burned, sleep_hours, steps
            FROM fitness_records
            WHERE id=%s AND user_id=%s
        """, (record_id, user_id))

        record = cursor.fetchone()

        if record is None:
            abort(404)

        if request.method == "POST":
            record_date = request.form["record_date"]
            weight = float(request.form["weight_kg"])
            height = float(request.form["height_cm"])
            workout = int(request.form["workout_minutes"])
            consumed = int(request.form["calories_consumed"])
            burned = int(request.form["calories_burned"])
            sleep = float(request.form["sleep_hours"])
            steps = int(request.form["steps"])

            if (weight <= 0 or height <= 0 or workout < 0 or
                consumed < 0 or burned < 0 or sleep < 0 or steps < 0):
                return "Please enter valid values.", 400

            cursor.execute("""
                UPDATE fitness_records
                SET record_date=%s, weight_kg=%s, height_cm=%s,
                    workout_minutes=%s, calories_consumed=%s,
                    calories_burned=%s, sleep_hours=%s, steps=%s
                WHERE id=%s AND user_id=%s
            """, (
                record_date, weight, height, workout,
                consumed, burned, sleep, steps,
                record_id, user_id
            ))

            db.commit()
            return redirect("/?message=Fitness+record+updated+successfully")

        date_value = record[1].strftime("%Y-%m-%d") if hasattr(record[1], "strftime") else str(record[1])[:10]

        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Edit Fitness Record</title>
            <style>
                body { font-family: Arial; background: #f4f6f9; padding: 25px; }
                .container { max-width: 550px; margin: auto; background: white; padding: 25px; border-radius: 12px; }
                input { width: 100%; padding: 10px; margin: 7px 0 15px; box-sizing: border-box; }
                button { background: #2563eb; color: white; padding: 12px 20px; border: 0; border-radius: 6px; cursor: pointer; }
            </style>
        </head>
        <body>
            <div class="container">
                <h2>Edit Fitness Record</h2>
                <form method="POST">
                    <label>Date</label>
                    <input type="date" name="record_date" value="{{ date_value }}" required>
                    <label>Weight (kg)</label>
                    <input type="number" name="weight_kg" step="0.01" min="0.01" value="{{ record[2] }}" required>
                    <label>Height (cm)</label>
                    <input type="number" name="height_cm" step="0.01" min="0.01" value="{{ record[3] }}" required>
                    <label>Workout Minutes</label>
                    <input type="number" name="workout_minutes" min="0" value="{{ record[4] }}" required>
                    <label>Calories Consumed</label>
                    <input type="number" name="calories_consumed" min="0" value="{{ record[5] }}" required>
                    <label>Calories Burned</label>
                    <input type="number" name="calories_burned" min="0" value="{{ record[6] }}" required>
                    <label>Sleep Hours</label>
                    <input type="number" name="sleep_hours" step="0.1" min="0" value="{{ record[7] }}" required>
                    <label>Daily Steps</label>
                    <input type="number" name="steps" min="0" value="{{ record[8] }}" required>
                    <button type="submit">Update Fitness Record</button>
                </form>
                <p><a href="/">Back to Dashboard</a></p>
            </div>
        </body>
        </html>
        """, record=record, date_value=date_value)

    except (ValueError, KeyError):
        db.rollback()
        return "Invalid input.", 400

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


@app.route("/delete-record/<int:record_id>", methods=["POST"])
@login_required
def delete_record(record_id):

    db = get_connection()
    if db is None:
        abort(503)

    try:
        cursor = db.cursor()
        cursor.execute(
            "DELETE FROM fitness_records WHERE id=%s AND user_id=%s",
            (record_id, session["user_id"])
        )
        db.commit()

        if cursor.rowcount == 0:
            abort(404)

        return redirect("/?message=Fitness+record+deleted+successfully")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ==============================
# FITTRACK AI REPORT ROUTES
# ==============================


@app.route("/reports/download/<report_type>")
@login_required
def download_report(report_type):
    abort(503, description="User-specific reports are being updated.")


@app.route("/reports/chart/<chart_name>")
@login_required
def show_report_chart(chart_name):

    allowed = {
        "weekly_weight": ("weekly", "weight"),
        "weekly_workout": ("weekly", "workout"),
        "weekly_steps": ("weekly", "steps"),
        "weekly_calories": ("weekly", "calories"),
        "monthly_weight": ("monthly", "weight"),
        "monthly_workout": ("monthly", "workout"),
        "monthly_steps": ("monthly", "steps"),
        "monthly_calories": ("monthly", "calories"),
    }

    if chart_name not in allowed:
        abort(404)

    df = load_dashboard_data(session["user_id"])

    if df is None:
        abort(503, description="Database connection failed.")

    if df.empty:
        abort(404, description="No fitness records available.")

    df["record_date"] = pd.to_datetime(df["record_date"])
    period, metric = allowed[chart_name]
    latest_date = df["record_date"].max()

    if period == "weekly":
        start_date = latest_date - pd.Timedelta(days=6)
        df = df[
            (df["record_date"] >= start_date) &
            (df["record_date"] <= latest_date)
        ].copy()
    else:
        df = df[
            (df["record_date"].dt.year == latest_date.year) &
            (df["record_date"].dt.month == latest_date.month)
        ].copy()

    if df.empty:
        abort(404, description="No records available for this period.")

    daily = df.groupby("record_date").agg({
        "weight_kg": "mean",
        "workout_minutes": "sum",
        "steps": "mean",
        "calories_consumed": "sum",
        "calories_burned": "sum"
    }).sort_index()

    chart_dir = (
        Path("static") / "user_charts" /
        str(session["user_id"]) / "reports"
    )
    chart_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("#080d1b")
    ax.set_facecolor("#111a30")

    if metric == "weight":
        ax.plot(daily.index, daily["weight_kg"],
                marker="o", linewidth=3, color="#9b70ff")
        ax.set_ylabel("Weight (kg)")

    elif metric == "workout":
        ax.bar(daily.index, daily["workout_minutes"],
               color="#9b70ff", width=0.6)
        ax.set_ylabel("Workout Minutes")

    elif metric == "steps":
        ax.bar(daily.index, daily["steps"],
               color="#35c5ff", width=0.6)
        ax.set_ylabel("Steps")

    elif metric == "calories":
        ax.plot(daily.index, daily["calories_consumed"],
                marker="o", linewidth=2.5,
                color="#9b70ff", label="Consumed")
        ax.plot(daily.index, daily["calories_burned"],
                marker="o", linewidth=2.5,
                color="#35c5ff", label="Burned")
        ax.set_ylabel("Calories")
        ax.legend(facecolor="#18243d", labelcolor="white")

    ax.set_title(
        f"{period.title()} {metric.title()} Analysis",
        color="white", fontsize=15, fontweight="bold"
    )
    ax.tick_params(colors="#b8c5e0")
    ax.grid(alpha=0.18, color="#9aaaca")
    fig.autofmt_xdate()
    fig.tight_layout()

    file_path = chart_dir / f"{chart_name}.png"
    fig.savefig(file_path, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    return send_file(file_path.resolve(), mimetype="image/png")


@app.route("/reports/ml-evaluation")
@login_required
def ml_evaluation_report():
    from flask import Response

    df = clean_fitness_data(session["user_id"])

    if df is None or df.empty:
        return "No fitness data available.", 404

    features = [
        "height_cm", "workout_minutes", "calories_consumed",
        "calories_burned", "sleep_hours", "steps"
    ]

    model_df = (
        df[features + ["weight_kg", "record_date"]]
        .dropna()
        .sort_values("record_date")
        .reset_index(drop=True)
    )

    if len(model_df) < 5:
        return "At least 5 complete records are required for ML evaluation.", 400

    X = model_df[features].astype(float).to_numpy()
    y = model_df["weight_kg"].astype(float).to_numpy()

    split = int(len(model_df) * 0.75)
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    mean = X_train.mean(axis=0)
    std = X_train.std(axis=0)
    std[std == 0] = 1

    X_train = (X_train - mean) / std
    X_test = (X_test - mean) / std

    train_design = np.column_stack([np.ones(len(X_train)), X_train])
    test_design = np.column_stack([np.ones(len(X_test)), X_test])

    linear_coef = np.linalg.lstsq(train_design, y_train, rcond=None)[0]
    linear_pred = test_design @ linear_coef

    penalty = np.eye(train_design.shape[1]) * np.sqrt(10)
    penalty[0, 0] = 0
    ridge_matrix = np.vstack([train_design, penalty])
    ridge_target = np.concatenate([y_train, np.zeros(train_design.shape[1])])
    ridge_coef = np.linalg.lstsq(ridge_matrix, ridge_target, rcond=None)[0]
    ridge_pred = test_design @ ridge_coef

    baseline_pred = np.full(len(y_test), y_train.mean())

    predictions = {
        "Linear Regression": linear_pred,
        "Ridge Regression": ridge_pred,
        "Mean Baseline": baseline_pred
    }

    results = {}
    for name, predicted in predictions.items():
        errors = y_test - predicted
        mae = float(np.mean(np.abs(errors)))
        rmse = float(np.sqrt(np.mean(errors ** 2)))
        ss_total = float(np.sum((y_test - np.mean(y_test)) ** 2))
        ss_residual = float(np.sum(errors ** 2))
        r2 = 1 - ss_residual / ss_total if ss_total != 0 else None
        results[name] = (mae, rmse, r2)

    best_model = min(results, key=lambda name: results[name][0])

    lines = [
        "=" * 60,
        "FITTRACK AI - ML EVALUATION REPORT",
        "=" * 60,
        "",
        "Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "User-specific evaluation",
        "",
        "MODEL INFORMATION",
        "-" * 60,
        "Target: Weight (kg)",
        "Algorithms: Linear Regression, Ridge Regression, Mean Baseline",
        f"Training Records: {len(y_train)}",
        f"Testing Records: {len(y_test)}",
        "",
        "MODEL PERFORMANCE COMPARISON",
        "-" * 60
    ]

    for name, (mae, rmse, r2) in results.items():
        lines.extend([
            "",
            name,
            f"MAE: {mae:.3f} kg",
            f"RMSE: {rmse:.3f} kg",
            f"R2 Score: {r2:.3f}" if r2 is not None else "R2 Score: Undefined"
        ])

    lines.extend([
        "",
        "CURRENT LOWEST MAE MODEL",
        "-" * 60,
        best_model,
        "Selection is based on this user's current test set only.",
        "",
        "PREDICTION COMPARISON",
        "-" * 60
    ])

    for i, actual in enumerate(y_test):
        lines.extend([
            "",
            f"Test Record {i + 1}",
            f"Actual Weight: {actual:.2f} kg"
        ])
        for name, predicted in predictions.items():
            lines.append(f"{name}: {predicted[i]:.2f} kg")

    lines.extend([
        "",
        "DATASET LIMITATIONS",
        "-" * 60,
        "The dataset may contain very few records.",
        "Only a small number of records are used for testing.",
        "R2 scores may be negative or unstable on a small test set.",
        "The model is experimental and not a health forecast.",
        "Collect more real-world records before drawing conclusions.",
        "",
        "=" * 60,
        "END OF REPORT"
    ])

    return Response("\n".join(lines), mimetype="text/plain")


@app.route("/reports/ml-chart/<chart_name>")
@login_required
def show_ml_chart(chart_name):
    if chart_name not in ["model-comparison", "prediction-comparison"]:
        abort(404)

    df = clean_fitness_data(session["user_id"])

    if df is None or df.empty:
        return "No fitness data available.", 404

    features = [
        "height_cm", "workout_minutes", "calories_consumed",
        "calories_burned", "sleep_hours", "steps"
    ]

    model_df = (
        df[features + ["weight_kg", "record_date"]]
        .dropna()
        .sort_values("record_date")
        .reset_index(drop=True)
    )

    if len(model_df) < 5:
        return "At least 5 complete records are required for ML charts.", 400

    X = model_df[features].astype(float).to_numpy()
    y = model_df["weight_kg"].astype(float).to_numpy()

    split = int(len(model_df) * 0.75)
    if split < 2 or len(model_df) - split < 1:
        return "Not enough records for model evaluation.", 400

    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]

    mean = X_train.mean(axis=0)
    std = X_train.std(axis=0)
    std[std == 0] = 1

    X_train = (X_train - mean) / std
    X_test = (X_test - mean) / std

    train_design = np.column_stack([np.ones(len(X_train)), X_train])
    test_design = np.column_stack([np.ones(len(X_test)), X_test])

    # Linear Regression
    linear_coef = np.linalg.lstsq(train_design, y_train, rcond=None)[0]
    linear_pred = test_design @ linear_coef

    # Ridge Regression (intercept is not penalized)
    penalty = np.eye(train_design.shape[1]) * np.sqrt(10)
    penalty[0, 0] = 0

    ridge_matrix = np.vstack([train_design, penalty])
    ridge_target = np.concatenate([y_train, np.zeros(train_design.shape[1])])
    ridge_coef = np.linalg.lstsq(ridge_matrix, ridge_target, rcond=None)[0]
    ridge_pred = test_design @ ridge_coef

    baseline_pred = np.full(len(y_test), y_train.mean())

    predictions = {
        "Linear Regression": linear_pred,
        "Ridge Regression": ridge_pred,
        "Mean Baseline": baseline_pred
    }

    chart_dir = Path("static") / "user_charts" / str(session["user_id"]) / "ml"
    chart_dir.mkdir(parents=True, exist_ok=True)

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("#101827")
    ax.set_facecolor("#172338")

    if chart_name == "model-comparison":
        names = list(predictions.keys())
        maes = [
            float(np.mean(np.abs(y_test - predictions[name])))
            for name in names
        ]

        bars = ax.bar(
            names,
            maes,
            color=["#8b5cf6", "#06b6d4", "#f59e0b"],
            width=0.55
        )

        ax.bar_label(bars, fmt="%.3f", padding=5, color="white")
        ax.set_title(
            "ML Model Comparison - Mean Absolute Error",
            color="white", fontsize=15, fontweight="bold"
        )
        ax.set_ylabel("MAE (kg)", color="#b8c5e0")
        ax.tick_params(axis="x", rotation=10, colors="#b8c5e0")
        ax.tick_params(axis="y", colors="#b8c5e0")
        ax.grid(axis="y", alpha=0.18)
        filename = "model-comparison.png"

    else:
        x_axis = np.arange(len(y_test))

        ax.plot(x_axis, y_test, marker="o", linewidth=3,
                color="#ffffff", label="Actual Weight")
        ax.plot(x_axis, linear_pred, marker="o", linewidth=2,
                color="#a78bfa", label="Linear Regression")
        ax.plot(x_axis, ridge_pred, marker="o", linewidth=2,
                color="#22d3ee", label="Ridge Regression")
        ax.plot(x_axis, baseline_pred, marker="o", linewidth=2,
                color="#fbbf24", label="Mean Baseline")

        ax.set_title(
            "Actual vs Predicted Weight",
            color="white", fontsize=15, fontweight="bold"
        )
        ax.set_xlabel("Test Record", color="#b8c5e0")
        ax.set_ylabel("Weight (kg)", color="#b8c5e0")
        ax.tick_params(colors="#b8c5e0")
        ax.legend(facecolor="#172338", edgecolor="#334155")
        ax.grid(alpha=0.18)
        filename = "prediction-comparison.png"

    for spine in ax.spines.values():
        spine.set_color("#334155")

    fig.tight_layout()
    file_path = chart_dir / filename
    fig.savefig(
        file_path,
        dpi=180,
        facecolor=fig.get_facecolor(),
        bbox_inches="tight"
    )
    plt.close(fig)

    return send_file(file_path.resolve(), mimetype="image/png")


@app.route("/reports/data-quality")
@login_required
def data_quality_dashboard():
    df = clean_fitness_data(session["user_id"])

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
@login_required
def download_fitness_csv():
    df = load_dashboard_data(session["user_id"])

    if df is None or df.empty:
        return "No fitness data available."

    from io import BytesIO
    output = BytesIO()
    output.write(df.to_csv(index=False).encode("utf-8-sig"))
    output.seek(0)

    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name="FitTrack_AI_Data.csv"
    )


@app.route("/export/excel")
@login_required
def download_fitness_excel():
    df = load_dashboard_data(session["user_id"])

    if df is None or df.empty:
        return "No fitness data available."

    from io import BytesIO
    output = BytesIO()
    df.to_excel(output, index=False, engine="openpyxl")
    output.seek(0)

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="FitTrack_AI_Data.xlsx"
    )


if __name__ == "__main__":
    app.run(debug=False)
