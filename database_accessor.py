import getpass
import numpy as np
import pandas as pd
import warnings

warnings.filterwarnings("ignore", category=UserWarning, module="pandas.io.sql")

def fetch_credentials():    
    # Change USE_PG8000 to False and set the pyscopg version if you want to use
    # pyscopg 2 or 3.
    USE_PG8000 = True
    PSYCOPG_VERSION = 3

    # pg8000 is a "pure Python" database connector for PostgreSQL
    # Install pg8000: pip install pg8000
    # (May need to use pip3 instead of pip on some systems)
    # (May have to install some other way on some systems, e.g. apt on Ubuntu)
    # pg8000 is not installed (at the root level) on isengard.

    # psycopg and psycopg2 are database connectors that include binary components
    # written in another language, accessing PostgreSQL libraries.  These are both
    # installed on isengard.
    dbkey = 'dbname'
    if USE_PG8000:
        dbkey = 'database'
        import pg8000 as connector
    elif PSYCOPG_VERSION == 3:
        import psycopg as connector
    elif PSYCOPG_VERSION == 2:
        import psycopg2 as connector

    login = input('Login username: ')
    secret = getpass.getpass()

    credentials = {'user'    : login,
                'password': secret, 
                dbkey     : 'csci403',
                'host'    : 'ada.mines.edu'}

    db = connector.connect(**credentials)
    db.autocommit = True
    cursor = db.cursor()

    #Assigns the role for the system to publish data
    cursor.execute("SET search_path TO group5;")
    cursor.execute("SET ROLE group5;")
    return db, cursor

FPS_COLS = {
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

FEATURES = [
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
]

def build_features(df):
    df = df.copy()
    df["gpu_to_rec_ratio"] = df["target_gpu_g3d"] / df["rec_gpu_g3d"].replace(0, np.nan)
    df["gpu_to_min_ratio"] = df["target_gpu_g3d"] / df["min_gpu_g3d"].replace(0, np.nan)
    df["g3d_gap_from_rec"] = df["target_gpu_g3d"] - df["rec_gpu_g3d"]
    df["g3d_gap_from_min"] = df["target_gpu_g3d"] - df["min_gpu_g3d"]
    return df


def get_training_data(conn):
    fps_select = ", ".join(FPS_COLS.keys())
    query = f"""
        SELECT steam_app_id, name, release_year, min_ram_gb, rec_ram_gb,
               min_gpu_g3d, rec_gpu_g3d, engine_fps_cap, {fps_select}
        FROM games
        WHERE release_year BETWEEN %s AND %s
    """
    games_df = pd.read_sql_query(query, conn, params=(2005, 2026))

    # Look up G3DMark score for each of the 12 benchmark GPUs
    g3d_map = {}
    gpu_query = """
        SELECT card, g3dmark FROM gpus
        WHERE card ILIKE %s AND g3dmark IS NOT NULL
        ORDER BY LENGTH(card) ASC LIMIT 1
    """
    for col, short_name in FPS_COLS.items():
        res = pd.read_sql_query(gpu_query, conn, params=(f"%{short_name}%",))
        if not res.empty:
            g3d_map[short_name] = float(res.iloc[0]["g3dmark"])

    id_cols = [
        "steam_app_id", "name", "release_year", "min_ram_gb",
        "rec_ram_gb", "min_gpu_g3d", "rec_gpu_g3d", "engine_fps_cap",
    ]
    long_df = games_df.melt(
        id_vars=id_cols, value_vars=list(FPS_COLS.keys()),
        var_name="fps_col", value_name="fps"
    )
    long_df["gpu_name"] = long_df["fps_col"].map(FPS_COLS)
    long_df["target_gpu_g3d"] = long_df["gpu_name"].map(g3d_map)

    long_df = long_df.dropna(subset=["fps", "target_gpu_g3d"])
    long_df = long_df[long_df["fps"] > 0]
    return build_features(long_df)


def get_yearly_requirements(conn):
    query = """
        SELECT release_year,
               AVG(min_gpu_g3d) AS avg_min_gpu,
               AVG(rec_gpu_g3d) AS avg_rec_gpu,
               AVG(rec_ram_gb) AS avg_rec_ram
        FROM games
        WHERE release_year BETWEEN %s AND %s
          AND (rec_ram_gb IS NULL OR rec_ram_gb <= 128)
        GROUP BY release_year
        ORDER BY release_year
    """
    return pd.read_sql_query(query, conn, params=(2005, 2026))


def find_game(conn, game_name):
    query = """
        SELECT name, release_year, min_ram_gb, rec_ram_gb,
               min_gpu_g3d, rec_gpu_g3d, engine_fps_cap
        FROM games
        WHERE name ILIKE %s
        ORDER BY LENGTH(name) ASC LIMIT 1
    """
    df = pd.read_sql_query(query, conn, params=(f"%{game_name.strip()}%",))
    return None if df.empty else df.iloc[0].to_dict()


def find_gpu(conn, gpu_name):
    query = """
        SELECT card, g3dmark FROM gpus
        WHERE card ILIKE %s AND g3dmark IS NOT NULL
        ORDER BY g3dmark DESC LIMIT 1
    """
    df = pd.read_sql_query(query, conn, params=(f"%{gpu_name.strip()}%",))
    return None if df.empty else df.iloc[0].to_dict()

if __name__ == "__main__":
    db, cursor = fetch_credentials()
    cursor.close()
    db.close()