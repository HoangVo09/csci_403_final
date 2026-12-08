# CSCI 403 Final Project — PC Game System Requirements & GPU FPS Prediction

**Group 5:** Michael Tetreault, Bryan Martinez Vazquez, Franklin Rambo, Le Vo

## Overview
This project analyzes over 17,000 PC games and 1,380+ GPUs stored in PostgreSQL (`csci403`, schema `group5` on `ada.mines.edu`) to explore hardware requirement trends, recommend GPUs, and predict estimated 1080p High frame rates (FPS) for any game-GPU pair using machine learning.

### Project Components
- **Historical System Requirements Analysis:** Tracks how minimum and recommended GPU (PassMark G3DMark) and RAM requirements have scaled from 2005 to 2026.
- **GPU Recommendation & Query Optimization:** SQL-backed GPU matching and database indexing for fast lookups.
- **Machine Learning FPS Predictor:** Compares **Linear Regression** ($R^2 = 0.753$) and **Random Forest Regressor** ($R^2 = 0.831$) trained across 180,720 game-GPU benchmark pairs using parameterized SQL queries (`%s`).

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `database.py` | Handles interactive PostgreSQL login (`ada.mines.edu`), configures `search_path` to `group5`, executes SQL injection-safe parameterized queries (`%s`), unpivots benchmark FPS columns, and engineers hardware ratio/gap features. |
| `model.py` | Splits data by unique `steam_app_id` (preventing data leakage), trains and evaluates Linear Regression vs. Random Forest Regressor, saves the winning pipeline (`best_fps_model.joblib`) and evaluation artifacts (`model_artifacts.joblib`), and provides an interactive CLI predictor. |
| `visualization.py` | Generates pre-modeling Pearson/Spearman correlation heatmaps, model comparison plots (Actual vs. Predicted FPS, RMSE/$R^2$, feature importances), and historical GPU/RAM requirement trend charts. |
| `requirements.py` | Required Python packages (`numpy`, `pandas`, `psycopg2-binary`, `scikit-learn`, `matplotlib`, `joblib`). |

---

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install numpy pandas psycopg2-binary scikit-learn matplotlib joblib
2. **Train, evaluate, and save the best ML model (plus run CLI FPS predictions):**
   ```bash
   python model.py
Enter your ada.mines.edu PostgreSQL username and password when prompted. This generates best_fps_model.joblib and model_artifacts.joblib locally.

3. **Generate correlation heatmaps and model/trend visualizations:**
   ```bash
   python visualization.py
## This project uses data licensed under Creative Commons Attribution from Zenodo:

PCGameBenchmarks. (2026). PC Game System Requirements & Estimated FPS by GPU (Versions 2026-11-01) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.23850645
