import csv
import getpass

GAMES_CSV_FILE_PATH = "games.csv"
GPUS_CSV_FILE_PATH = "gpus.csv"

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

def read_file(file_name):
    table_name = file_name[:file_name.rfind('.')] # Removes the .csv extension
    lines = 0
    if table_name == "games":
        total_attributes = 25
    if table_name == "gpus":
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
    cursor.execute(query, attributes)

login = input('Login username: ')
secret = getpass.getpass()

credentials = {'user'    : login,
            'password': secret, 
            dbkey     : 'csci403',
            'host'    : 'ada.mines.edu'}

db = connector.connect(**credentials)

cursor = db.cursor()

#Assigns the role for the system to publish data
cursor.execute("SET search_path TO group5;")
cursor.execute("SET ROLE group5;")

# Clears the games table (if it exists) and creates a general table with the CSV contents
cursor.execute("DROP TABLE IF EXISTS games")
table_contents = """CREATE TABLE games (name text, release_year integer, steam_app_id integer, 
        min_gpu text, min_cpu text, min_ram_gb integer, rec_gpu text, rec_cpu text, rec_ram_gb integer,
        min_gpu_g3d integer, rec_gpu_g3d integer, engine_fps_cap integer, fps_1080p_high_iris_xe integer, 
        fps_1080p_high_radeon_780m integer, fps_1080p_high_gtx_1650 integer, 
        fps_1080p_high_gtx_1660_super integer, fps_1080p_high_rtx_3060 integer, fps_1080p_high_rx_7600 integer,
        fps_1080p_high_rtx_4060 integer, fps_1080p_high_rtx_5060 integer, fps_1080p_high_rtx_4070 integer, 
        fps_1080p_high_rx_7800_xt integer, fps_1080p_high_rtx_5070 integer, fps_1080p_high_rtx_4090 integer, 
        pageurl text, PRIMARY KEY (name, pageurl))"""
cursor.execute(table_contents)

# Clears the gpus table (if it exists) and creates a general table with the CSV contents
cursor.execute("DROP TABLE IF EXISTS gpus")
cursor.execute("CREATE TABLE gpus (card text, type text, g3dmark integer, pageurl text, PRIMARY KEY(card, pageurl))")

read_file(GAMES_CSV_FILE_PATH)
read_file(GPUS_CSV_FILE_PATH)
# Commits the final database object
db.commit()
