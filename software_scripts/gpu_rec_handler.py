import getpass

# Change USE_PG8000 to False and set the pyscopg version if you want to use
# pyscopg 2 or 3.
USE_PG8000 = True
PSYCOPG_VERSION = 3

dbkey = 'dbname'
if USE_PG8000:
    dbkey = 'database'
    import pg8000 as connector
elif PSYCOPG_VERSION == 3:
    import psycopg as connector
elif PSYCOPG_VERSION == 2:
    import psycopg2 as connector

LIST_TERMINATOR = 'd'
USER_EXIT = 'y'
USER_CONFIRMATION = 'y'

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

exit_loop = 'n'

print("Welcome! \nWould you like to see which GPUs can run a specific game? Enter 0 \nAlternatively, would you like to see which games can be run on a specific GPU? Enter 1")
while (exit_loop != USER_EXIT):
    selection = input("Selection: ")
    if (int(selection) == 0):
        games = []
        print("Input the list of games you would like to check (use the full name of the game). Input d when done")
        while True:
            game = input("Game: ")
            if (game == LIST_TERMINATOR):
                break
            games.append(game)

        query = "SELECT card FROM gpus WHERE g3dmark > (SELECT min_gpu_g3d FROM games WHERE name = %s) ORDER BY g3dmark;"
        for(game) in games:
            cursor.execute(query, [game])
        gpu_results = cursor.fetchall()
        for (card) in gpu_results:
            print(card)

    elif (int(selection) == 1):
        print("For dedicated NVIDIA or AMD GPUs enter the model (e.g GEFORCE RTX 5090, Radeon RX 6700 XT)")
        print("If you are testing a laptop GPU, append Laptop GPU to your model")
        gpu = input("Input the GPU you would like to test: ")
        query = "SELECT name FROM games WHERE min_gpu_g3d < (SELECT g3dmark FROM gpus WHERE card = %s);"
        cursor.execute(query, [gpu])
        game_results = cursor.fetchall()
        for (name) in game_results:
            print(name)
    else:
        retry = input("Invalid selection entered, would you like to try again? \n Enter (y/N) ")
        if (retry == USER_EXIT):
            exit_loop = 'y'
    exit_loop = 'y'