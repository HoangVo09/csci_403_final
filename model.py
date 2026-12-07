"""
model.py — Machine Learning Training, Model Comparison, Persistence & FPS Prediction

Purpose:
    Splits the dataset by unique game ID (preventing data leakage across GPUs),
    trains and compares Linear Regression vs. Random Forest Regressor on 1080p High
    FPS prediction, saves the best model with joblib, and runs an interactive CLI.

Outputs Generated:
    - best_fps_model.joblib: Saved winning model pipeline for fast inference.
    - model_artifacts.joblib: Saved test predictions, metrics, and models for visualization.

Usage:
    Run `python model.py` first to train, evaluate, save the model, and test predictions.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from database import (
    DEFAULT_SCHEMA,
    FEATURE_COLS,
    TARGET_COL,
    add_engineered_features,
    fetch_games_and_fps,
    login_and_connect,
    lookup_game,
    lookup_gpu_g3d,
)

MODEL_FILE = Path("best_fps_model.joblib")
ARTIFACTS_FILE = Path("model_artifacts.joblib")


def train_and_compare_models(df: pd.DataFrame):
    """Split by unique game ID, compare Linear Regression vs. Random Forest, and return results."""
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    unique_games = df["steam_app_id"].dropna().unique()
    train_ids, test_ids = train_test_split(unique_games, test_size=0.2, random_state=42)

    train_mask = df["steam_app_id"].isin(train_ids)
    test_mask = df["steam_app_id"].isin(test_ids)

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    numeric_preprocess = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[("num", numeric_preprocess, FEATURE_COLS)]
    )

    models = {
        "Linear Regression": Pipeline(
            steps=[("prep", preprocessor), ("model", LinearRegression())]
        ),
        "Random Forest Regressor": Pipeline(
            steps=[
                ("prep", preprocessor),
                (
                    "model",
                    RandomForestRegressor(
                        n_estimators=300,
                        max_depth=26,
                        min_samples_split=4,
                        min_samples_leaf=2,
                        max_features=0.75,
                        n_jobs=-1,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    results = []
    predictions = {}

    for name, pipe in models.items():
        pipe.fit(X_train, y_train)
        preds = np.clip(pipe.predict(X_test), 0, None)
        predictions[name] = preds

        results.append(
            {
                "Model": name,
                "MAE (FPS)": mean_absolute_error(y_test, preds),
                "RMSE (FPS)": np.sqrt(mean_squared_error(y_test, preds)),
                "R2": r2_score(y_test, preds),
            }
        )

    metrics_df = pd.DataFrame(results).sort_values("R2", ascending=False).reset_index(drop=True)
    best_model_name = metrics_df.iloc[0]["Model"]
    best_pipeline = models[best_model_name]

    return {
        "metrics_df": metrics_df,
        "best_model_name": best_model_name,
        "best_model": best_pipeline,
        "models": models,
        "X_test": X_test,
        "y_test": y_test,
        "predictions": predictions,
    }


def save_best_model(training_output: dict, model_path: Path = MODEL_FILE, artifacts_path: Path = ARTIFACTS_FILE):
    """Persist the best ML pipeline and evaluation artifacts using joblib."""
    model_bundle = {
        "model_name": training_output["best_model_name"],
        "pipeline": training_output["best_model"],
        "feature_cols": FEATURE_COLS,
    }
    joblib.dump(model_bundle, model_path)

    eval_artifacts = {
        "metrics_df": training_output["metrics_df"],
        "best_model_name": training_output["best_model_name"],
        "models": training_output["models"],
        "y_test": training_output["y_test"],
        "predictions": training_output["predictions"],
        "feature_cols": FEATURE_COLS,
    }
    joblib.dump(eval_artifacts, artifacts_path)
    print(f"\nSaved best model ('{training_output['best_model_name']}') to: {model_path.resolve()}")
    print(f"Saved evaluation artifacts to: {artifacts_path.resolve()}")


def load_saved_model(model_path: Path = MODEL_FILE) -> dict:
    """Load the saved joblib model bundle."""
    if not model_path.exists():
        raise FileNotFoundError(f"Saved model not found at {model_path}. Run model.py first.")
    return joblib.load(model_path)


def predict_game_fps(conn, model_bundle: dict, game_name: str, user_gpu_name: str):
    """Predict FPS for a specific game and user GPU using the saved model."""
    game = lookup_game(conn, game_name)
    gpu = lookup_gpu_g3d(conn, user_gpu_name)

    if game is None:
        raise ValueError(f"No game found matching '{game_name}'.")
    if gpu is None or pd.isna(gpu["g3dmark"]):
        raise ValueError(f"No GPU with g3dmark found matching '{user_gpu_name}'.")

    raw_row = pd.DataFrame(
        [
            {
                "steam_app_id": game["steam_app_id"],
                "name": game["name"],
                "release_year": game["release_year"],
                "rec_cpu": game["rec_cpu"],
                "min_ram_gb": game["min_ram_gb"],
                "rec_ram_gb": game["rec_ram_gb"],
                "min_gpu_g3d": game["min_gpu_g3d"],
                "rec_gpu_g3d": game["rec_gpu_g3d"],
                "engine_fps_cap": game["engine_fps_cap"],
                "target_gpu_g3d": float(gpu["g3dmark"]),
            }
        ]
    )
    feature_cols = model_bundle["feature_cols"]
    row = add_engineered_features(raw_row)[feature_cols]
    pred_fps = float(np.clip(model_bundle["pipeline"].predict(row)[0], 0, None))
    return game, gpu, pred_fps


def _playability_label(fps_val: float) -> str:
    if fps_val >= 120:
        return "High-refresh (120+ FPS)"
    if fps_val >= 60:
        return "Smooth (60+ FPS)"
    if fps_val >= 30:
        return "Playable (30+ FPS)"
    return "Below 30 FPS"


def interactive_fps_cli(conn, model_bundle: dict):
    print(f"\n--- FPS Predictor using {model_bundle['model_name']} (Type 'quit' to exit) ---")
    while True:
        game_query = input("\nEnter game name: ").strip()
        if game_query.lower() in {"quit", "exit", "q"}:
            break
        gpu_query = input("Enter GPU name: ").strip()
        if gpu_query.lower() in {"quit", "exit", "q"}:
            break

        try:
            game, gpu, pred_fps = predict_game_fps(conn, model_bundle, game_query, gpu_query)
            print(f"\nMatched Game: {game['name']} ({game['release_year']})")
            print(f"Matched GPU:  {gpu['names']} (G3DMark: {gpu['g3dmark']})")
            print(f"  Predicted FPS: {pred_fps:.1f} FPS — {_playability_label(pred_fps)}")
        except Exception as e:
            print(f"Prediction error: {e}")


def main():
    conn = login_and_connect(DEFAULT_SCHEMA)
    try:
        print("Fetching and preparing dataset from PostgreSQL...")
        train_df = fetch_games_and_fps(conn, min_year=2005, max_year=2026)
        print(f"Loaded {len(train_df):,} game-GPU benchmark rows.")

        training_output = train_and_compare_models(train_df)
        print("\nModel Comparison:")
        print(training_output["metrics_df"].to_string(index=False))

        save_best_model(training_output)

        loaded_bundle = load_saved_model()
        interactive_fps_cli(conn, loaded_bundle)
    finally:
        conn.close()
        print("Database connection closed.")


if __name__ == "__main__":
    main()