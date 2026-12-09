# CSCI 403 Final Project — PC Game System Requirements & GPU FPS Prediction

**Group 5:** Michael Tetreault, Bryan Martinez Vazquez, Franklin Rambo, Le Vo

## Overview
This project analyzes over 17,000 PC games and 1,380+ GPUs stored in PostgreSQL (`csci403`, schema `group5` on `ada.mines.edu`) to explore hardware requirement trends, recommend compatible GPUs, evaluate analytical SQL queries and indexing optimizations, save user hardware configurations, and predict estimated 1080p High frame rates (FPS) for any game-GPU pair using machine learning.

### Project Components
- **Historical System Requirements Analysis:** Tracks how minimum and recommended GPU (PassMark G3DMark) and RAM requirements have scaled from 2005 to 2026 (reaching **9.6×** the 2005 baseline by 2026).
- **Complex SQL Analytics & Indexing (`queries.sql`):** Uses CTEs, window functions (`LAG`, `FIRST_VALUE`, `RANK`, `ROW_NUMBER`, `NTILE`), and partial covering indexes to evaluate hardware growth, benchmark rule accuracy, and game library coverage across GPU tiers.
- **Interactive GPU & Game Advisor (`gpu_rec_handler.py`):** SQL-backed CLI tool to find GPUs that can run specific games, list games runnable on a given GPU, save/view/delete user GPU configurations in `user_configs`, and predict 1080p High FPS on demand.
- **Machine Learning FPS Predictor (`model.py`):** Compares **Linear Regression** ($R^2 = 0.720$) and **Random Forest Regressor** ($R^2 = 0.823$) trained across 180,720 game-GPU benchmark pairs using SQL injection-safe parameterized queries (`%s`).

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `csv_data_loader.py` | Creates the `games` and `gpus` tables in schema `group5` and bulk-loads records from `games.csv` and `gpus.csv`. |
| `database_accessor.py` | Handles interactive PostgreSQL login (`ada.mines.edu`, schema `group5`), executes parameterized queries (`%s`), unpivots the 12 benchmark FPS columns, computes hardware ratio/gap features, and provides single game/GPU lookups. |
| `queries.sql` | Contains 4 complex analytical SQL queries (CTEs, window functions, non-equi joins, correlated subqueries) and `EXPLAIN ANALYZE` index optimization benchmarks (`idx_games_year_rec`). |
| `gpu_rec_handler.py` | Main interactive CLI application combining SQL hardware filtering, `user_configs` profile management, and real-time ML FPS prediction (Option 4). |
| `model.py` | Splits data by unique `steam_app_id` (preventing data leakage), trains and evaluates Linear Regression vs. Random Forest, saves `best_fps_model.joblib` and `model_results.joblib`, and exposes `predict_fps()`. |
| `visualization.py` | Generates post-prediction evaluation charts (Actual vs. Predicted FPS, Model $R^2$ comparison, Random Forest feature importances) and historical GPU/RAM requirement trend plots. |
| `requirements.py` | Required Python packages (`numpy`, `pandas`, `psycopg2-binary`, `scikit-learn`, `matplotlib`, `joblib`). |

---

## Complex Queries & Performance Tuning (`queries.sql`)

1. **Historical GPU Requirements (2005–2026):** Uses a `yearly` CTE with window functions (`AVG() OVER`, `LAG()`, `FIRST_VALUE()`) to compute 3-year moving averages, year-over-year percentage changes, and growth multiples—showing minimum GPU requirements stayed flat through 2014 before climbing **9.6×** by 2026.
2. **Recommended-Spec Rule vs. Measured 60 FPS:** Unpivots 73,524 game-GPU benchmark pairs via `UNION ALL` and evaluates the binary rule (`g3dmark >= rec_gpu_g3d`). While overall accuracy is 94.5%, it drops to **77.7%** on Intel Iris Xe (18.1% false positives) and **89.1%** on GTX 1650 (9.4% false negatives), motivating continuous FPS prediction via Random Forest.
3. **Closest-Fit Desktop & Mobile GPU Recommendation:** Uses `COALESCE(rec_gpu_g3d, min_gpu_g3d)` and `ROW_NUMBER() OVER (PARTITION BY type ORDER BY g3dmark ASC)` to return the top 3 closest-fit Desktop and Mobile GPUs with headroom percentages for any target game.
4. **Modern Game Library Coverage by GPU Tier:** Uses `NTILE(5)` to bucket 433 Desktop GPUs into performance quintiles and measures coverage across 2020–2026 titles (jumping from **34.1%** floor coverage in Tier 4 to **89.3%** in Tier 5).

### Index Optimization Results (`EXPLAIN ANALYZE`)
| Query | Optimization Tested | Before (ms) | After (ms) | Outcome |
| :--- | :--- | :---: | :---: | :--- |
| **Query 4** | Partial covering index `idx_games_year_rec ON games (release_year, rec_gpu_g3d) WHERE rec_gpu_g3d IS NOT NULL` | `9.6 ms` | `4.7 ms` | **Kept** (~2× speedup via Index Only Scan) |
| **Query 3** | Composite index `idx_gpus_type_g3d ON gpus (type, g3dmark)` | `9.4 ms` | `9.7 ms` | **Dropped** (no gain on 1,381-row `gpus` table) |

---

## Setup & Usage

1. **Install dependencies:**
   ```bash
   pip install numpy pandas psycopg2-binary scikit-learn matplotlib joblib
2. **Train, evaluate, and save the ML model:**

   ```bash
   python model.py
Enter your ada.mines.edu PostgreSQL username and password when prompted. This generates best_fps_model.joblib and model_results.joblib locally.

3. **Launch the interactive GPU & FPS Advisor CLI:**

   ```bash
   python gpu_rec_handler.py
Use Options 0–4 to query compatible GPUs, check runnable games, manage saved configurations, or predict 1080p High FPS for any game and GPU pair.

4. **Generate post-prediction model & historical trend visualizations:**

   ```bash
   python visualization.py
   Dataset Attribution
## This project uses data licensed under Creative Commons Attribution from Zenodo:

PCGameBenchmarks. (2026). PC Game System Requirements & Estimated FPS by GPU (Versions 2026-11-01) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.23850645
