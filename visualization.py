"""
visualization.py — Exploratory Correlation Analysis & Model/Trend Visualizations

Purpose:
    Generates matplotlib visualizations for both pre-modeling data exploration
    and post-modeling evaluation:
      1. Pre-modeling Pearson correlation heatmap & feature-to-FPS correlation rankings.
      2. Model evaluation dashboard (Actual vs. Predicted FPS, RMSE/R² comparison,
         and Random Forest feature importances loaded from model_artifacts.joblib).
      3. Historical growth of minimum/recommended GPU and RAM requirements over time.

Usage:
    Run `python visualization.py` (automatically uses saved artifacts from model.py
    if present, or trains and saves them if missing).
"""

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from database import (
    DEFAULT_SCHEMA,
    FEATURE_COLS,
    TARGET_COL,
    fetch_games_and_fps,
    fetch_requirements_by_year,
    login_and_connect,
)
from model import ARTIFACTS_FILE, save_best_model, train_and_compare_models


def compute_correlation_summary(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute full feature correlation matrix and sorted feature-to-FPS correlations."""
    cols = [c for c in FEATURE_COLS if df[c].nunique(dropna=True) > 1] + [TARGET_COL]
    corr_matrix = df[cols].corr(method="pearson")

    pearson_target = df[cols[:-1]].corrwith(df[TARGET_COL], method="pearson")
    spearman_target = df[cols[:-1]].corrwith(df[TARGET_COL], method="spearman")

    target_corr_df = (
        pd.DataFrame(
            {
                "Feature": pearson_target.index,
                "Pearson_r": pearson_target.values,
                "Spearman_rho": spearman_target.values,
                "Abs_Pearson": pearson_target.abs().values,
            }
        )
        .sort_values("Abs_Pearson", ascending=False)
        .drop(columns=["Abs_Pearson"])
        .reset_index(drop=True)
    )
    return corr_matrix, target_corr_df


def plot_correlation_heatmap(df: pd.DataFrame):
    """Plot pre-modeling Pearson correlation matrix heatmap and feature-to-FPS correlation bars."""
    corr_matrix, target_corr_df = compute_correlation_summary(df)

    print("\nPre-Modeling Feature Correlations with Target (fps):")
    print(target_corr_df.to_string(index=False))

    fig, axes = plt.subplots(1, 2, figsize=(17, 7), gridspec_kw={"width_ratios": [1.35, 1]})

    # 1. Correlation Matrix Heatmap
    im = axes[0].imshow(corr_matrix.values, cmap="coolwarm", vmin=-1.0, vmax=1.0)
    labels = corr_matrix.columns.tolist()
    axes[0].set_xticks(np.arange(len(labels)))
    axes[0].set_yticks(np.arange(len(labels)))
    axes[0].set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
    axes[0].set_yticklabels(labels, fontsize=9)

    for i in range(len(labels)):
        for j in range(len(labels)):
            val = corr_matrix.values[i, j]
            text_color = "white" if abs(val) > 0.55 else "black"
            axes[0].text(
                j,
                i,
                f"{val:.2f}",
                ha="center",
                va="center",
                color=text_color,
                fontsize=7.5,
            )

    fig.colorbar(im, ax=axes[0], fraction=0.046, pad=0.04, label="Pearson r")
    axes[0].set_title("Pre-Modeling Feature Correlation Heatmap")

    # 2. Sorted Feature Correlation with FPS (Pearson vs Spearman)
    sorted_df = target_corr_df.iloc[::-1]
    y_pos = np.arange(len(sorted_df))
    height = 0.38

    axes[1].barh(y_pos - height / 2, sorted_df["Pearson_r"], height=height, label="Pearson r (Linear)")
    axes[1].barh(
        y_pos + height / 2, sorted_df["Spearman_rho"], height=height, label="Spearman rho (Rank)"
    )
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_yticks(y_pos)
    axes[1].set_yticklabels(sorted_df["Feature"], fontsize=9)
    axes[1].set_xlabel("Correlation with Actual FPS")
    axes[1].set_title("Feature Correlation with FPS Before Modeling")
    axes[1].legend()

    plt.tight_layout()
    plt.show()


def plot_model_findings(artifacts: dict):
    """Visualize Actual vs. Predicted FPS, Model Metrics, and Random Forest Feature Importances."""
    y_test = artifacts["y_test"]
    predictions = artifacts["predictions"]
    metrics_df = artifacts["metrics_df"]
    models = artifacts["models"]
    feature_cols = artifacts["feature_cols"]

    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))

    # 1. Actual vs Predicted Scatter
    for model_name, preds in predictions.items():
        axes[0].scatter(y_test, preds, alpha=0.25, s=12, label=model_name)
    max_fps = max(float(y_test.max()), 144.0)
    axes[0].plot([0, max_fps], [0, max_fps], "--", color="black", label="Ideal (y = x)")
    axes[0].set_title("Actual vs. Predicted FPS (1080p High)")
    axes[0].set_xlabel("Actual FPS")
    axes[0].set_ylabel("Predicted FPS")
    axes[0].legend()

    # 2. RMSE & R2 Comparison
    x_pos = np.arange(len(metrics_df))
    axes[1].bar(x_pos, metrics_df["RMSE (FPS)"], color=["#2b7bba", "#dd8452"])
    axes[1].set_xticks(x_pos)
    axes[1].set_xticklabels(metrics_df["Model"], rotation=12)
    axes[1].set_ylabel("RMSE (FPS) — Lower is Better")
    axes[1].set_title("Model Error & R² Comparison")

    for idx, row in metrics_df.iterrows():
        axes[1].text(
            idx,
            row["RMSE (FPS)"] + 0.8,
            f"RMSE: {row['RMSE (FPS)']:.1f}\nR²: {row['R2']:.3f}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )
    axes[1].set_ylim(0, metrics_df["RMSE (FPS)"].max() * 1.22)

    # 3. Random Forest Feature Importances
    if "Random Forest Regressor" in models:
        rf_estimator = models["Random Forest Regressor"].named_steps["model"]
        importances = pd.Series(rf_estimator.feature_importances_, index=feature_cols).sort_values()
        axes[2].barh(importances.index, importances.values, color="#4c9f70")
        axes[2].set_title("Random Forest Feature Importances")
        axes[2].set_xlabel("Importance Score")

    plt.tight_layout()
    plt.show()


def plot_requirements_over_years(req_df: pd.DataFrame):
    """Plot yearly average GPU G3DMark and RAM requirements."""
    fig, ax1 = plt.subplots(figsize=(10, 5))

    ax1.plot(
        req_df["release_year"],
        req_df["avg_min_gpu_g3d"],
        marker="o",
        label="Avg Min GPU G3DMark",
    )
    ax1.plot(
        req_df["release_year"],
        req_df["avg_rec_gpu_g3d"],
        marker="s",
        label="Avg Rec GPU G3DMark",
    )
    ax1.set_xlabel("Release Year")
    ax1.set_ylabel("PassMark G3DMark Score")
    ax1.legend(loc="upper left")

    ax2 = ax1.twinx()
    ax2.plot(
        req_df["release_year"],
        req_df["avg_rec_ram_gb"],
        color="green",
        linestyle="--",
        marker="^",
        label="Avg Rec RAM (GB)",
    )
    ax2.set_ylabel("Recommended RAM (GB)")
    ax2.legend(loc="upper right")

    plt.title("PC Game System Requirements Over Time")
    plt.tight_layout()
    plt.show()


def main():
    conn = login_and_connect(DEFAULT_SCHEMA)
    try:
        df = fetch_games_and_fps(conn, min_year=2005, max_year=2026)

        # 1. Pre-modeling exploratory correlation heatmap & rankings
        plot_correlation_heatmap(df)

        # 2. Load saved model evaluation results (or train & save if not yet generated)
        if ARTIFACTS_FILE.exists():
            print(f"\nLoading saved model evaluation results from {ARTIFACTS_FILE}...")
            artifacts = joblib.load(ARTIFACTS_FILE)
        else:
            print("\nNo saved artifacts found. Training and saving models first...")
            artifacts = train_and_compare_models(df)
            save_best_model(artifacts)

        plot_model_findings(artifacts)

        # 3. Historical system requirements trend
        req_df = fetch_requirements_by_year(conn, 2005, 2026)
        plot_requirements_over_years(req_df)
    finally:
        conn.close()
        print("Database connection closed.")


if __name__ == "__main__":
    main()