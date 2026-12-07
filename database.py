"""
database.py — PostgreSQL Connection, Parameterized Queries & Feature Engineering

Purpose:
    Handles secure interactive login to the CSCI 403 PostgreSQL database on
    ada.mines.edu (schema: group5) and retrieves game/GPU data using SQL
    injection-safe parameterized queries (%s).

Key Functions:
    - login_and_connect(): Prompts for DB credentials and sets search_path to group5.
    - fetch_games_and_fps(): Joins game requirements with GPU G3DMark scores,
      unpivots the 12 benchmark FPS columns, and builds engineered ML features.
    - fetch_requirements_by_year(): Aggregates average GPU and RAM requirements by year.
    - lookup_game() / lookup_gpu_g3d(): Parameterized single-record lookups for CLI predictions.
"""

import getpass
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning, module="pandas.io.sql")

# Set USE_PG8000 = False and PSYCOPG_VERSION = 2 (matches psycopg2)
# or 3 if using psycopg v3.
USE_PG8000 = False
PSYCOPG_VERSION = 2

DB_HOST = "ada.mines.edu"
DB_NAME = "csci403"
DEFAULT_SCHEMA = "group5"

if USE_PG8000:
    import pg8000 as connector

    DB_PARAM_KEY = "database"
elif PSYCOPG_VERSION == 3:
    import psycopg as connector

    DB_PARAM_KEY = "dbname"
elif PSYCOPG_VERSION == 2:
    import psycopg2 as connector

    DB_PARAM_KEY = "dbname"
else:
    raise ValueError("Invalid database connector configuration.")

FPS_COL_TO_GPU_NAME = {
    "fps_1080p_high_iris_xe": "Iris Xe",
    "fps_1080p_high_radeon_780m": "Radeon 780M",
    "fps_1080p_high_gtx_1650": "GTX 1650",
    "fps_1080p_high_gtx_1660_super": "GTX 1660 Super",
    "fps_1080p_high_rtx_3060": "RTX 3060",
    "fps_1080p_high_rx_7600": "RX 7600",
    "fps_1080p_high_rtx_4060": "RTX 4060",
    "fps_1080p_high_rtx_5060": "RTX 5060",
    "fps_1080p_high_rtx_4070": "RTX 4070",
    "fps_1080p_high_rx_7800_xt": "RX 7800 XT",
    "fps_1080p_high_rtx_5070": "RTX 5070",
    "fps_1080p_high_rtx_4090": "RTX 4090",
}

FEATURE_COLS = [
    "release_year",
    "min_ram_gb",
    "rec_ram_gb",
    "min_gpu_g3d",
    "rec_gpu_g3d",
    "engine_fps_cap",
    "target_gpu_g3d",
    "gpu_to_rec_ratio",
    "gpu_to_min_ratio",
    "g3d_gap_from_rec",
    "g3d_gap_from_min",
    "log_target_gpu_g3d",
    "log_rec_gpu_g3d",
    "ram_to_rec_ratio",
    "rec_cpu_tier",
]
TARGET_COL = "fps"


def set_search_path(cursor, schema: str = DEFAULT_SCHEMA):
    """Safely configure PostgreSQL search_path using a parameterized query."""
    cursor.execute("SELECT set_config('search_path', %s, false)", [schema])


def login_and_connect(default_schema: str = DEFAULT_SCHEMA):
    """Prompt for PostgreSQL credentials and return an active connection."""
    print("Enter your PostgreSQL login credentials:")
    while True:
        db_user = input("Username: ").strip()
        secret = getpass.getpass("Password: ")

        credentials = {
            "user": db_user,
            "password": secret,
            DB_PARAM_KEY: DB_NAME,
            "host": DB_HOST,
        }

        try:
            conn = connector.connect(**credentials)
            conn.autocommit = True
            with conn.cursor() as cur:
                set_search_path(cur, default_schema)
            del secret, credentials
            print(f"Connected to {DB_NAME} on {DB_HOST} (schema: {default_schema}).")
            return conn
        except Exception as e:
            secret = None
            credentials.clear()
            print(f"Login failed: {e}\nPlease try again.\n")


def _extract_cpu_tier(series: pd.Series) -> pd.Series:
    """Map CPU model strings into numeric tiers (0=unknown, 1=entry, 2=mid, 3=high, 4=enthusiast)."""
    s = series.fillna("").str.lower()
    tier = np.zeros(len(s), dtype=float)
    tier = np.where(
        s.str.contains(r"\b(?:i3|ryzen\s*3|pentium|celeron|athlon)\b", regex=True),
        1.0,
        tier,
    )
    tier = np.where(
        s.str.contains(r"\b(?:i5|ryzen\s*5)\b", regex=True),
        2.0,
        tier,
    )
    tier = np.where(
        s.str.contains(r"\b(?:i7|ryzen\s*7)\b", regex=True),
        3.0,
        tier,
    )
    tier = np.where(
        s.str.contains(r"\b(?:i9|ryzen\s*9|threadripper|xeon)\b", regex=True),
        4.0,
        tier,
    )
    return pd.Series(tier, index=series.index)


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute hardware ratio, G3D gap, log-scaled, and CPU tier features."""
    out = df.copy()

    if "engine_fps_cap" in out.columns:
        out["engine_fps_cap"] = pd.to_numeric(out["engine_fps_cap"], errors="coerce")
        out.loc[out["engine_fps_cap"] <= 0, "engine_fps_cap"] = np.nan

    rec_g3d_safe = out["rec_gpu_g3d"].replace(0, np.nan)
    min_g3d_safe = out["min_gpu_g3d"].replace(0, np.nan)
    rec_ram_safe = out["rec_ram_gb"].replace(0, np.nan)
    target_g3d_safe = out["target_gpu_g3d"].clip(lower=1)

    out["gpu_to_rec_ratio"] = out["target_gpu_g3d"] / rec_g3d_safe
    out["gpu_to_min_ratio"] = out["target_gpu_g3d"] / min_g3d_safe
    out["g3d_gap_from_rec"] = out["target_gpu_g3d"] - out["rec_gpu_g3d"]
    out["g3d_gap_from_min"] = out["target_gpu_g3d"] - out["min_gpu_g3d"]
    out["log_target_gpu_g3d"] = np.log1p(target_g3d_safe)
    out["log_rec_gpu_g3d"] = np.log1p(rec_g3d_safe.clip(lower=1))
    out["ram_to_rec_ratio"] = out["min_ram_gb"] / rec_ram_safe

    if "rec_cpu" in out.columns:
        out["rec_cpu_tier"] = _extract_cpu_tier(out["rec_cpu"])
    elif "rec_cpu_tier" not in out.columns:
        out["rec_cpu_tier"] = 0.0

    out[FEATURE_COLS] = out[FEATURE_COLS].replace([np.inf, -np.inf], np.nan)
    return out


def fetch_games_and_fps(conn, min_year: int = 2005, max_year: int = 2026) -> pd.DataFrame:
    """Fetch game requirements + benchmark FPS columns and unpivot into ML-ready rows."""
    fps_cols = list(FPS_COL_TO_GPU_NAME.keys())
    select_fps = ",\n           ".join(fps_cols)

    query = f"""
        SELECT
            steam_app_id,
            name,
            release_year,
            rec_cpu,
            min_ram_gb,
            rec_ram_gb,
            min_gpu_g3d,
            rec_gpu_g3d,
            engine_fps_cap,
            {select_fps}
        FROM games
        WHERE release_year BETWEEN %s AND %s
    """
    games_df = pd.read_sql_query(query, conn, params=(min_year, max_year))

    # --- UPDATED SECTION: Match all 12 benchmark GPUs via parameterized ILIKE ---
    g3d_lookup = {}
    gpu_lookup_query = """
        SELECT names, g3dmark
        FROM gpus
        WHERE names ILIKE %s
          AND g3dmark IS NOT NULL
        ORDER BY LENGTH(names) ASC, g3dmark DESC
        LIMIT 1
    """
    for col_name, short_gpu in FPS_COL_TO_GPU_NAME.items():
        match_df = pd.read_sql_query(gpu_lookup_query, conn, params=(f"%{short_gpu}%",))
        if not match_df.empty:
            g3d_lookup[short_gpu.strip().lower()] = float(match_df.iloc[0]["g3dmark"])
            print(
                f"  Matched {col_name} -> {match_df.iloc[0]['names']} "
                f"(G3DMark: {match_df.iloc[0]['g3dmark']})"
            )
        else:
            print(f"  WARNING: No G3DMark match found for {short_gpu}")
    # --- END UPDATED SECTION ---

    id_vars = [
        "steam_app_id",
        "name",
        "release_year",
        "rec_cpu",
        "min_ram_gb",
        "rec_ram_gb",
        "min_gpu_g3d",
        "rec_gpu_g3d",
        "engine_fps_cap",
    ]
    long_df = games_df.melt(
        id_vars=id_vars,
        value_vars=fps_cols,
        var_name="fps_col",
        value_name="fps",
    )
    long_df["benchmark_gpu_name"] = long_df["fps_col"].map(FPS_COL_TO_GPU_NAME)
    long_df["target_gpu_g3d"] = (
        long_df["benchmark_gpu_name"].str.strip().str.lower().map(g3d_lookup)
    )

    long_df["fps"] = pd.to_numeric(long_df["fps"], errors="coerce")
    long_df = long_df.dropna(subset=["fps", "target_gpu_g3d"])
    long_df = long_df[long_df["fps"] > 0].copy()
    return add_engineered_features(long_df)


def fetch_requirements_by_year(
    conn, start_year: int = 2005, end_year: int = 2026
) -> pd.DataFrame:
    """Aggregate yearly minimum and recommended GPU/RAM requirements."""
    query = """
        SELECT
            release_year,
            COUNT(*) AS game_count,
            ROUND(AVG(min_gpu_g3d)::numeric, 1) AS avg_min_gpu_g3d,
            ROUND(AVG(rec_gpu_g3d)::numeric, 1) AS avg_rec_gpu_g3d,
            ROUND(AVG(min_ram_gb)::numeric, 1) AS avg_min_ram_gb,
            ROUND(AVG(rec_ram_gb)::numeric, 1) AS avg_rec_ram_gb
        FROM games
        WHERE release_year BETWEEN %s AND %s
          AND (rec_ram_gb IS NULL OR rec_ram_gb <= 128)
        GROUP BY release_year
        ORDER BY release_year
    """
    return pd.read_sql_query(query, conn, params=(start_year, end_year))


def lookup_gpu_g3d(conn, user_gpu_name: str):
    """Look up a user-supplied GPU's G3DMark score using a parameterized ILIKE query."""
    query = """
        SELECT names, type, g3dmark
        FROM gpus
        WHERE names ILIKE %s
        ORDER BY g3dmark DESC NULLS LAST
        LIMIT 1
    """
    df = pd.read_sql_query(query, conn, params=(f"%{user_gpu_name.strip()}%",))
    return None if df.empty else df.iloc[0].to_dict()


def lookup_game(conn, game_name: str):
    """Look up a game's hardware requirements using a parameterized ILIKE query."""
    query = """
        SELECT
            steam_app_id,
            name,
            release_year,
            rec_cpu,
            min_ram_gb,
            rec_ram_gb,
            min_gpu_g3d,
            rec_gpu_g3d,
            engine_fps_cap
        FROM games
        WHERE name ILIKE %s
        LIMIT 1
    """
    df = pd.read_sql_query(query, conn, params=(f"%{game_name.strip()}%",))
    return None if df.empty else df.iloc[0].to_dict()