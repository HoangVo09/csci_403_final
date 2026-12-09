import joblib
import matplotlib.pyplot as plt
import pandas as pd

from database_accessor import FEATURES, fetch_credentials, get_training_data, get_yearly_requirements
from model import RESULTS_PATH, train_and_save


def plot_model_results(results):
    y_test = results["y_test"]
    preds = results["preds"]
    metrics = results["metrics"]
    rf_model = results["rf"].named_steps["randomforestregressor"]

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    # 1. Actual vs Predicted FPS
    for name, y_pred in preds.items():
        axes[0].scatter(y_test, y_pred, alpha=0.2, s=10, label=name)
    axes[0].plot([0, 360], [0, 360], "--", color="black", label="Ideal (y = x)")
    axes[0].set_title("Actual vs. Predicted FPS")
    axes[0].set_xlabel("Actual FPS")
    axes[0].set_ylabel("Predicted FPS")
    axes[0].legend()

    # 2. R^2 Comparison
    axes[1].bar(metrics["Model"], metrics["R2"], color=["#2b7bba", "#dd8452"])
    axes[1].set_ylim(0, 1.0)
    axes[1].set_title("Model R² Score (Higher is Better)")
    axes[1].set_ylabel("R²")
    for i, r2 in enumerate(metrics["R2"]):
        axes[1].text(i, r2 + 0.02, f"{r2:.3f}", ha="center", fontweight="bold")

    # 3. Feature Importances
    imp = pd.Series(rf_model.feature_importances_, index=FEATURES).sort_values()
    axes[2].barh(imp.index, imp.values, color="#4c9f70")
    axes[2].set_title("Random Forest Feature Importances")
    axes[2].set_xlabel("Importance")

    plt.tight_layout()
    plt.show()


def plot_yearly_trends(req_df):
    fig, ax1 = plt.subplots(figsize=(10, 5))

    ax1.plot(req_df["release_year"], req_df["avg_min_gpu"], marker="o", label="Avg Min GPU G3DMark")
    ax1.plot(req_df["release_year"], req_df["avg_rec_gpu"], marker="s", label="Avg Rec GPU G3DMark")
    ax1.set_xlabel("Release Year")
    ax1.set_ylabel("G3DMark Score")
    ax1.legend(loc="upper left")

    ax2 = ax1.twinx()
    ax2.plot(req_df["release_year"], req_df["avg_rec_ram"], "g--^", label="Avg Rec RAM (GB)")
    ax2.set_ylabel("Recommended RAM (GB)")
    ax2.legend(loc="upper right")

    plt.title("PC Game System Requirements Over Time")
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    db, cursor = fetch_credentials()
    try:
        try:
            results = joblib.load(RESULTS_PATH)
        except FileNotFoundError:
            df = get_training_data(db)
            train_and_save(df)
            results = joblib.load(RESULTS_PATH)

        plot_model_results(results)

        req_df = get_yearly_requirements(db)
        plot_yearly_trends(req_df)
    finally:
        cursor.close()
        db.close()