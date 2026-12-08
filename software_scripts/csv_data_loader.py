import csv
from ../database_operations import fetch_credentials

def read_file(file_name):
    table_name = file_name[:file_name.rfind('.')] # Removes the .csv extension
    lines = 0
    if table_name == "games":
        total_attributes = 25
    elif table_name == "gpus":
        total_attributes = 4
        
    with open(file_name, "r", newline="") as file:
        reader = csv.reader(file)
        next(reader, None)  # Skip header since tables are created manually

        for attribute_list in reader:
            if len(attribute_list) != total_attributes:
                print("Skipping line: " + str(lines)  + " for mis-matched attribute count: " + str(len(attribute_list)))
                lines += 1
                continue
            # Adds a new row to the table that will be used 
            insert_row(attribute_list, table_name)
            lines += 1
    
    # Used to validate that the total lines matches expectations
    print("Total lines processed: " + str(lines))

def insert_row(attributes, table_name):
    # Convert empty strings to NULL
    for i, attribute in enumerate(attributes):
        if attribute.strip() == "":
            attributes[i] = None

    if table_name == "games":
        query = """
            INSERT INTO games VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
        """
    elif table_name == "gpus":
        query = "INSERT INTO gpus VALUES (%s, %s, %s, %s)"
    else:
        raise ValueError("Unknown table: " + table_name)

    cursor.execute(query, attributes)

# Clears the games table (if it exists) and creates a general table with the CSV contents
cursor.execute("DROP TABLE IF EXISTS games")
table_contents = """CREATE TABLE games (name text, release_year integer, steam_app_id integer, 
        min_gpu text, min_cpu text, min_ram_gb integer, rec_gpu text, rec_cpu text, rec_ram_gb integer,
        min_gpu_g3d integer, rec_gpu_g3d integer, engine_fps_cap integer, fps_1080p_high_iris_xe integer, 
        fps_1080p_high_radeon_780m integer, fps_1080p_high_gtx_1650 integer, 
        fps_1080p_high_gtx_1660_super integer, fps_1080p_high_rtx_3060 integer, fps_1080p_high_rx_7600 integer,
        fps_1080p_high_rtx_4060 integer, fps_1080p_high_rtx_5060 integer, fps_1080p_high_rtx_4070 integer, 
        fps_1080p_high_rx_7800_xt integer, fps_1080p_high_rtx_5070 integer, fps_1080p_high_rtx_4090 integer, 
        pageurl text)"""
cursor.execute(table_contents)

# Clears the gpus table (if it exists) and creates a general table with the CSV contents
cursor.execute("DROP TABLE IF EXISTS gpus")
cursor.execute("CREATE TABLE gpus (names text, type text, g3dmark integer, pageurl text)")
lines = 0

read_file("../Dependencies/games.csv")
read_file("../Dependencies/gpus.csv")

# Commits the final database object
db.commit()
