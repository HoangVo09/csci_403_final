import getpass
from gpu_rec_handler import gpu_rec_handler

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

    cursor = db.cursor()

    #Assigns the role for the system to publish data
    cursor.execute("SET search_path TO group5;")
    cursor.execute("SET ROLE group5;")

if __name__ == "__main__":
    fetch_credentials()
    