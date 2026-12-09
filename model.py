import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from database_accessor import (
    FEATURES,
    build_features,
    fetch_credentials,
    find_game,
    find_gpu,
    get_training_data,
)

MODEL_PATH = "best_fps_model.joblib"
RESULTS_PATH = "model_results.joblib"


def train_and_save(df):
    # Split by game ID so test games are completely unseen
    game_ids = df["steam_app_id"].dropna().unique()
    train_ids, test_ids = train_test_split(game_ids, test_size=0.2, random_state=42)

    train_df = df[df["steam_app_id"].isin(train_ids)]
    test_df = df[df["steam_app_id"].isin(test_ids)]

    X_train, y_train = train_df[FEATURES], train_df["fps"]
    X_test, y_test = test_df[FEATURES], test_df["fps"]

    models = {
        "Linear Regression": make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LinearRegression(),
        ),
        "Random Forest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestRegressor(n_estimators=200, max_depth=24, n_jobs=-1, random_state=42),
        ),
    }

    summary = []
    preds_dict = {}

    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = np.clip(model.predict(X_test), 0, None)
        preds_dict[name] = preds

        summary.append({
            "Model": name,
            "MAE": mean_absolute_error(y_test, preds),
            "RMSE": np.sqrt(mean_squared_error(y_test, preds)),
            "R2": r2_score(y_test, preds),
        })

    metrics_df = pd.DataFrame(summary).sort_values("R2", ascending=False)
    best_name = metrics_df.iloc[0]["Model"]
    best_model = models[best_name]

    joblib.dump(best_model, MODEL_PATH)
    joblib.dump(
        {"metrics": metrics_df, "y_test": y_test, "preds": preds_dict, "rf": models["Random Forest"]},
        RESULTS_PATH,
    )
    print(f"\nSaved best model ({best_name}) to {MODEL_PATH}")
    return metrics_df, best_model


def predict_fps(conn, game_name, gpu_name, model=None):
    if model is None:
        try:
            model = joblib.load(MODEL_PATH)
        except FileNotFoundError:
            print("No saved model found. Training model first...")
            df = get_training_data(conn)
            _, model = train_and_save(df)

    game = find_game(conn, game_name)
    gpu = find_gpu(conn, gpu_name)

    if game is None:
        print(f"Could not find game matching '{game_name}'.")
        return None
    if gpu is None:
        print(f"Could not find GPU matching '{gpu_name}'.")
        return None

    row = pd.DataFrame([{
        "release_year": game["release_year"],
        "min_ram_gb": game["min_ram_gb"],
        "rec_ram_gb": game["rec_ram_gb"],
        "min_gpu_g3d": game["min_gpu_g3d"],
        "rec_gpu_g3d": game["rec_gpu_g3d"],
        "engine_fps_cap": game["engine_fps_cap"],
        "target_gpu_g3d": float(gpu["g3dmark"]),
    }])
    row = build_features(row)[FEATURES]
    fps = float(np.clip(model.predict(row)[0], 0, None))
    return game["name"], gpu["card"], gpu["g3dmark"], fps


if __name__ == "__main__":
    db, cursor = fetch_credentials()
    try:
        data = get_training_data(db)
        metrics, _ = train_and_save(data)
        print("\nModel Comparison:")
        print(metrics.to_string(index=False))
    finally:
        cursor.close()
        db.close()