# CSCI 403 Final Project — PC Game System Requirements & GPU FPS Prediction

**Group 5:** Michael Tetreault, Bryan Martinez Vazquez, Franklin Rambo, Le Vo

## Overview
This project analyzes over 17,000 PC games and 1,380+ GPUs stored in PostgreSQL (`csci403`, schema `group5` on `ada.mines.edu`) to explore hardware requirement trends, recommend compatible GPUs, save user hardware configurations, and predict estimated 1080p High frame rates (FPS) for any game-GPU pair using machine learning.

### Project Components
- **Historical System Requirements Analysis:** Tracks how minimum and recommended GPU (PassMark G3DMark) and RAM requirements have scaled from 2005 to 2026.
- **Interactive GPU & Game Advisor (`gpu_rec_handler.py`):** SQL-backed CLI tool to find GPUs that can run specific games, list games runnable on a given GPU, save/view/delete user GPU configurations in `user_configs`, and predict 1080p High FPS on demand.
- **Machine Learning FPS Predictor (`model.py`):** Compares **Linear Regression** ($R^2 = 0.720$) and **Random Forest Regressor** ($R^2 = 0.823$) trained across 180,720 game-GPU benchmark pairs using SQL injection-safe parameterized queries (`%s`).

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `csv_data_loader.py` | Creates the `games` and `gpus` tables in schema `group5` and bulk-loads records from `games.csv` and `gpus.csv`. |
| `database_accessor.py` | Handles interactive PostgreSQL login (`ada.mines.edu`, schema `group5`), executes parameterized queries (`%s`), unpivots the 12 benchmark FPS columns, computes hardware ratio/gap features, and provides single game/GPU lookups. |
| `gpu_rec_handler.py` | Main interactive CLI application combining SQL hardware filtering, `user_configs` profile management, and real-time ML FPS prediction (Option 4). |
| `model.py` | Splits data by unique `steam_app_id` (preventing data leakage), trains and evaluates Linear Regression vs. Random Forest, saves `best_fps_model.joblib` and `model_results.joblib`, and exposes `predict_fps()`. |
| `visualization.py` | Generates post-prediction evaluation charts (Actual vs. Predicted FPS, Model $R^2$ comparison, Random Forest feature importances) and historical GPU/RAM requirement trend plots. |
| `requirements.py` | Required Python packages (`numpy`, `pandas`, `psycopg2-binary`, `scikit-learn`, `matplotlib`, `joblib`). |

---

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install numpy pandas psycopg2-binary scikit-learn matplotlib joblib
   Train, evaluate, and save the ML model:

   ```bash
   python model.py
   Enter your ada.mines.edu PostgreSQL username and password when prompted. This generates best_fps_model.joblib and model_results.joblib locally.

2. **Launch the interactive GPU & FPS Advisor CLI:**

   ```bash
   python gpu_rec_handler.py
   Use Options 0–4 to query compatible GPUs, check runnable games, manage saved configurations, or predict 1080p High FPS for any game and GPU pair.

3. **Generate post-prediction model & historical trend visualizations:**

   ```bash
   python visualization.py
   Dataset Attribution
4. **This project uses data licensed under Creative Commons Attribution from Zenodo:**

PCGameBenchmarks. (2026). PC Game System Requirements & Estimated FPS by GPU (Versions 2026-11-01) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.23850645
