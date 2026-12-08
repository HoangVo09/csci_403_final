-- Franklin Rambo
-- CSCI 403
-- Final project: interesting/complex queries


-- Query 1: Historical GPU requirements
WITH yearly AS (
    SELECT
        release_year,
        COUNT(*)                AS game_count,
        COUNT(rec_gpu_g3d)      AS rec_sample_size,
        AVG(min_gpu_g3d)        AS avg_min_gpu,
        AVG(rec_gpu_g3d)        AS avg_rec_gpu
    FROM games
    WHERE release_year BETWEEN %s AND %s
    GROUP BY release_year
)
SELECT
    release_year,
    game_count,
    rec_sample_size,
    ROUND(CAST(avg_min_gpu AS NUMERIC), 0) AS avg_min_gpu,
    ROUND(CAST(AVG(avg_min_gpu) OVER (
        ORDER BY release_year
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS NUMERIC), 0) AS min_gpu_3yr_avg,
    ROUND(CAST(100.0 * (avg_min_gpu - LAG(avg_min_gpu) OVER w)
        / LAG(avg_min_gpu) OVER w AS NUMERIC), 1) AS min_gpu_yoy_pct,
    ROUND(CAST(avg_min_gpu / FIRST_VALUE(avg_min_gpu) OVER w AS NUMERIC), 1) AS min_gpu_x_vs_2005,
    ROUND(CAST(avg_rec_gpu AS NUMERIC), 0) AS avg_rec_gpu
FROM yearly
WINDOW w AS (ORDER BY release_year)
ORDER BY release_year;

-- Purpose: produces the data behind the historical requirements chart.
-- Different from fetch_requirements_by_year(), which only returns yearly averages.
-- This query smooths the year-to-year averages, measures the speed of
-- requirement growth, and shows each year relative to 2005 (baseline).

-- Design: A CTE (yearly) collapses more than 16,000 rows into one row per
-- release year using GROUP BY. The outer query then applies AVG() OVER() to give
-- a 3-year moving average. LAG() gives year-over-year percentage change.
-- FIRST_VALUE() gives the growth multiple vs the first year. COUNT(rec_gpu_g3d)
-- reports how many games have a recommended spec (about 38%), since early-year
-- recommended averages rest on few games.

-- RESULT (select years, parameters 2005 and 2026):
-- Year | Games | avg min G3D | 3-yr avg | YoY%  | x vs 2005 | avg rec G3D
-- 2005 | 149   | 650         | 650      | n/a   | 1.0       | 641
-- 2010 | 283   | 551         | 583      | -12.3 | 0.8       | 1931
-- 2015 | 1192  | 891         | 726      | 33.0  | 1.4       | 3285
-- 2016 | 1499  | 1480        | 1014     | 66.0  | 2.3       | 3912
-- 2020 | 859   | 2201        | 2020     | 2.5   | 3.4       | 6760
-- 2023 | 733   | 3679        | 3231     | 11.1  | 5.7       | 9458
-- 2026 | 481   | 6243        | 5211     | 22.4  | 9.6       | 13765

-- Takeaway: minimum requirements were flat from 2005 to 2014 (0.8x to 1.2x of
-- the 2005 level), took off in 2016, and reached 9.6x the 2005 level by 2026.




-- Query 2: Recommended-spec rule vs measured FPS
WITH fps_long AS (
    SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'Intel Iris Xe' AS gpu_name, fps_1080p_high_iris_xe AS fps FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'Radeon 780M',             fps_1080p_high_radeon_780m    FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce GTX 1650',       fps_1080p_high_gtx_1650       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce GTX 1660 SUPER', fps_1080p_high_gtx_1660_super FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 3060',       fps_1080p_high_rtx_3060       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'Radeon RX 7600',         fps_1080p_high_rx_7600        FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 4060',       fps_1080p_high_rtx_4060       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 5060',       fps_1080p_high_rtx_5060       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 4070',       fps_1080p_high_rtx_4070       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'Radeon RX 7800 XT',      fps_1080p_high_rx_7800_xt     FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 5070',       fps_1080p_high_rtx_5070       FROM games
    UNION ALL SELECT steam_app_id, name, release_year, rec_gpu_g3d, 'GeForce RTX 4090',       fps_1080p_high_rtx_4090       FROM games
),
scored AS (
    SELECT
        f.gpu_name,
        g.g3dmark AS gpu_g3d,
        CASE WHEN g.g3dmark >= f.rec_gpu_g3d THEN 1 ELSE 0 END AS rule_says_ok,
        CASE WHEN f.fps >= 60 THEN 1 ELSE 0 END                AS actually_60fps
    FROM fps_long f
    JOIN gpus g ON g.names = f.gpu_name
    WHERE f.rec_gpu_g3d IS NOT NULL
      AND f.release_year BETWEEN 2005 AND 2026
      AND f.fps > 0
),
per_gpu AS (
    SELECT
        gpu_name,
        gpu_g3d,
        COUNT(*) AS n_games,
        SUM(CASE WHEN rule_says_ok = 1 AND actually_60fps = 0 THEN 1 ELSE 0 END) AS false_pos,
        SUM(CASE WHEN rule_says_ok = 0 AND actually_60fps = 1 THEN 1 ELSE 0 END) AS false_neg,
        SUM(CASE WHEN rule_says_ok = actually_60fps THEN 1 ELSE 0 END)           AS correct
    FROM scored
    GROUP BY gpu_name, gpu_g3d
)
SELECT
    gpu_name,
    gpu_g3d,
    n_games,
    ROUND(CAST(100.0 * correct   / n_games AS NUMERIC), 1) AS rule_accuracy_pct,
    ROUND(CAST(100.0 * false_pos / n_games AS NUMERIC), 1) AS false_pos_pct,
    ROUND(CAST(100.0 * false_neg / n_games AS NUMERIC), 1) AS false_neg_pct,
    RANK() OVER (ORDER BY 1.0 * correct / n_games ASC)     AS worst_rank,
    ROUND(CAST(100.0 * SUM(correct) OVER () / SUM(n_games) OVER () AS NUMERIC), 1) AS overall_accuracy_pct
FROM per_gpu
ORDER BY gpu_g3d;

-- Purpose: baseline for the ML model. Tests the simple rule "a GPU can run a
-- game if its G3DMark >= the game's recommended G3DMark" against measured FPS,
-- treating 60 FPS at 1080p High as playable, as anything less approaches console
-- gaming (suboptimal). Shows where the rule fails and why predicting an
-- FPS value (Random Forest) adds value over a yes/no rule.

-- Design: CTE fps_long changes the 12 FPS columns into one row per game and GPU
-- with UNION ALL (SQL version of the pandas melt in database.py). CTE scored joins
-- gpus on exact name (reason for so may joins) to get each G3DMark, and CASE builds
-- two 0/1 flags: rule says OK, and actually >= 60 FPS. CTE per_gpu uses conditional
-- aggregation (SUM(CASE)) to count false positives, false negatives, and correct
-- calls. The final SELECT converts to percentages, RANK() orders GPUs by worst
-- accuracy, and SUM() OVER () attaches overall accuracy to every row.

-- RESULT (6,127 games per GPU, 73,524 game-GPU pairs, overall accuracy 94.5%):
-- GPU                    | G3D   | Acc % | False pos % | False neg %
-- Intel Iris Xe          | 2610  | 77.7  | 18.1        | 4.1
-- Radeon 780M            | 6866  | 91.7  | 2.1         | 6.2
-- GeForce GTX 1650       | 7873  | 89.1  | 1.5         | 9.4
-- GeForce GTX 1660 SUPER | 12683 | 93.3  | 3.9         | 2.7
-- Radeon RX 7600         | 16548 | 92.6  | 6.8         | 0.6
-- GeForce RTX 3060       | 17008 | 94.0  | 5.7         | 0.3
-- GeForce RTX 4060       | 19530 | 98.1  | 1.3         | 0.6
-- GeForce RTX 5060       | 20836 | 98.5  | 0.7         | 0.9
-- Radeon RX 7800 XT      | 24322 | 99.4  | 0.1         | 0.5
-- GeForce RTX 4070       | 26918 | 99.9  | 0.0         | 0.1
-- GeForce RTX 5070       | 28771 | 99.9  | 0.0         | 0.0
-- GeForce RTX 4090       | 38081 | 100.0 | 0.0         | 0.0

-- Takeaway: overall accuracy is inflated by high-end GPUs where almost every game
-- clears 60 FPS. The rule is weakest on low-end cards: on Iris Xe it over-promises
-- (18.1% false positives), on the GTX 1650 it under-promises (9.4% false
-- negatives). One threshold errs in opposite directions and cannot predict FPS.




-- Query 3: GPU recommendation for a specific game
WITH target AS (
    SELECT
        name,
        COALESCE(rec_gpu_g3d, min_gpu_g3d) AS required_g3d,
        CASE WHEN rec_gpu_g3d IS NULL THEN 'minimum' ELSE 'recommended' END AS spec_used
    FROM games
    WHERE name ILIKE %s -- user input game name
    ORDER BY LENGTH(name), release_year DESC
    LIMIT 1
),
candidates AS (
    SELECT
        t.name           AS game,
        t.spec_used,
        t.required_g3d,
        g.names          AS gpu,
        g.type,
        g.g3dmark,
        ROUND(CAST(100.0 * (g.g3dmark - t.required_g3d) / t.required_g3d AS NUMERIC), 1) AS headroom_pct,
        ROW_NUMBER() OVER (PARTITION BY g.type ORDER BY g.g3dmark ASC, g.names) AS pick_rank
    FROM gpus g
    JOIN target t ON g.g3dmark >= t.required_g3d
    WHERE g.type IN ('Desktop', 'Mobile')
)
SELECT game, spec_used, required_g3d, type, pick_rank, gpu, g3dmark, headroom_pct
FROM candidates
WHERE pick_rank <= 3
ORDER BY type, pick_rank;

-- Purpose: backs the GPU recommendation feature ("which GPUs can run this game?").
-- Given a game name from the user, returns the closest-fit GPUs that meet the
-- game's requirement, rather than the most expensive cards on the list.

-- Design: CTE target finds the game with a parameterized ILIKE (partial,
-- case-insensitive match) and keeps the best match. COALESCE falls back to the
-- minimum spec for games with no recommended spec (about 62%), and CASE reports
-- which spec was used. CTE candidates joins gpus with a non-equi join
-- (g3dmark >= required_g3d) and ROW_NUMBER() OVER (PARTITION BY type) ranks
-- qualifying GPUs weakest-first separately for Desktop and Mobile. A plain
-- LIMIT 3 would return only the three weakest overall and hide one type.
-- headroom_pct shows how far each card exceeds the requirement. GPUs with type
-- Unknown are excluded.

-- RESULT (parameter '%cyberpunk 2077%', recommended G3DMark 13352):
-- Type    | Rank | GPU                                      | G3D   | Headroom %
-- Desktop | 1    | Intel Arc A770                           | 13352 | 0.0
-- Desktop | 2    | Radeon RX 5600 XT                        | 13415 | 0.5
-- Desktop | 3    | GeForce GTX 1070                         | 13507 | 1.2
-- Mobile  | 1    | GeForce RTX 2070 Super with Max-Q Design | 13427 | 0.6
-- Mobile  | 2    | GeForce RTX 2080 Super with Max-Q Design | 13522 | 1.3
-- Mobile  | 3    | Radeon RX 6700M                          | 13617 | 2.0

-- Note: a game with only a minimum spec (for example '%portal 2%') returns
-- spec_used = 'minimum' and very old cards. No matching game returns zero rows.




-- Query 4: Game library coverage by GPU tier
WITH desktop_tiers AS (
    SELECT
        names,
        g3dmark,
        NTILE(5) OVER (ORDER BY g3dmark) AS tier
    FROM gpus
    WHERE type = 'Desktop'
      AND g3dmark IS NOT NULL
),
tier_bounds AS (
    SELECT
        tier,
        COUNT(*)     AS gpu_count,
        MIN(g3dmark) AS tier_floor,
        MAX(g3dmark) AS tier_ceiling
    FROM desktop_tiers
    GROUP BY tier
),
modern_games AS (
    SELECT rec_gpu_g3d
    FROM games
    WHERE release_year BETWEEN 2020 AND 2026
      AND rec_gpu_g3d IS NOT NULL
),
coverage AS (
    SELECT
        tb.tier,
        tb.gpu_count,
        tb.tier_floor,
        tb.tier_ceiling,
        (SELECT COUNT(*) FROM modern_games mg
          WHERE mg.rec_gpu_g3d <= tb.tier_floor)   AS games_floor_ok,
        (SELECT COUNT(*) FROM modern_games mg
          WHERE mg.rec_gpu_g3d <= tb.tier_ceiling) AS games_ceiling_ok,
        (SELECT COUNT(*) FROM modern_games)        AS games_total
    FROM tier_bounds tb
)
SELECT
    tier,
    gpu_count,
    tier_floor,
    tier_ceiling,
    ROUND(CAST(100.0 * games_floor_ok   / games_total AS NUMERIC), 1) AS pct_rec_met_by_weakest,
    ROUND(CAST(100.0 * games_ceiling_ok / games_total AS NUMERIC), 1) AS pct_rec_met_by_strongest,
    ROUND(CAST(100.0 * (games_floor_ok - LAG(games_floor_ok) OVER (ORDER BY tier))
          / games_total AS NUMERIC), 1)                               AS gain_vs_prev_tier_pts
FROM coverage
ORDER BY tier;

-- Purpose: answers "how much of the modern game library can a class of GPU
-- handle?" Supports the "which games run on a GPU" side of the recommender and
-- quantifies how much extra coverage each step up in GPU tier buys.

-- Design: CTE desktop_tiers uses NTILE(5) to split the 433 desktop GPUs into
-- equal-sized performance quintiles. tier_bounds aggregates each tier's GPU count
-- and weakest/strongest G3DMark. modern_games isolates the 2,908 games from
-- 2020-2026 that publish a recommended GPU spec. coverage uses correlated scalar
-- subqueries to count games whose recommended spec is at or below each tier's
-- weakest card (guaranteed) and strongest card (best case). The final SELECT
-- converts to percentages and uses LAG() for the gain from the previous tier.

-- RESULT:
-- Tier | GPUs | G3D range     | Met by weakest % | Met by strongest % | Gain (pts)
-- 1    | 87   | 323 - 1108    | 0.7              | 4.9                | n/a
-- 2    | 87   | 1132 - 2886   | 4.9              | 12.1               | 4.2
-- 3    | 87   | 2892 - 7478   | 12.1             | 34.1               | 7.3
-- 4    | 86   | 7540 - 16222  | 34.1             | 89.1               | 22.0
-- 5    | 86   | 16239 - 41594 | 89.3             | 100.0              | 55.2

-- Takeaway: coverage rises slowly through the bottom three tiers, then jumps. Even
-- the weakest top-tier card (G3D about 16,200) meets the recommended spec of
-- about 89% of 2020-2026 titles; the rest of tier 5 adds only the last 10.7
-- points. Once a card clears the requirement, expected FPS matters more, which
-- is what the prediction model estimates.