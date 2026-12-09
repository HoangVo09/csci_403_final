import getpass
from model import predict_fps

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

game_results = []
gpu_results = []
gpu = ""

while (exit_loop != USER_EXIT):
    print("""\n\nWelcome!
    Would you like to see which GPUs can run a specific game? Enter 0 
    Alternatively, would you like to see which games can be run on a specific GPU? Enter 1
    Would you like to save/view your configuration? Enter 2
    Would you like to delete your configuration? Enter 3
    Would you like to predict 1080p High FPS for a game and GPU? Enter 4
    Would you like to exit? Enter 5""")
    selection = input("Selection: ")
    if (int(selection) == 0):
        games = []
        print("Input the list of games you would like to check (use the full name of the game). Input d when done")
        while True:
            game = input("Game: ")
            if (game == LIST_TERMINATOR):
                break
            games.append(game)
        if(len(games) != 0):
            query = "SELECT card FROM gpus WHERE g3dmark > (SELECT min_gpu_g3d FROM games WHERE name = %s) ORDER BY g3dmark;"
            for(game) in games:
                cursor.execute(query, [game])
            gpu_results = cursor.fetchall()
            for card in gpu_results:
                print(card[0])

    elif (int(selection) == 1):
        print("""For dedicated NVIDIA or AMD GPUs enter the model (e.g GeForce RTX 5090, Radeon RX 6700 XT)
        If you are testing a laptop GPU, append Laptop GPU to your model""")
        gpu = input("Input the GPU you would like to test: ")
        query = "SELECT name FROM games WHERE min_gpu_g3d < (SELECT g3dmark FROM gpus WHERE card = %s);"
        cursor.execute(query, [gpu])
        game_results = cursor.fetchall()
        for name in game_results:
            print(name[0])

    elif (int(selection) == 2):
        print("Would you like to save (s) or view (v)")
        option = input("Choice: ")
        if (option == 's'):
            query = "SELECT g3dmark FROM gpus WHERE card = %s;"
            cursor.execute(query, [gpu])
            g3dmark = cursor.fetchone()
            update = """INSERT INTO user_configs (user_id, gpu, g3dmark) VALUES (%s, %s, %s) 
            ON CONFLICT (user_id) DO UPDATE SET gpu = EXCLUDED.gpu, g3dmark = EXCLUDED.g3dmark"""
            cursor.execute(update, (login,gpu,g3dmark[0]))
            db.commit()
        if (option == 'v'):
            query = "SELECT * FROM user_configs WHERE user_id = %s;"
            cursor.execute(query, [login])
            result = cursor.fetchone()
            print(result)
    elif (int(selection) == 3):
        cursor.execute("DELETE FROM user_configs WHERE user_id = %s", [login])
        print("Removed user information from database")
    elif (int(selection) == 4):
        game_name = input("Enter game name: ")
        gpu_name = input("Enter GPU name: ")
        result = predict_fps(db, game_name, gpu_name)
        if result is not None:
            matched_game, matched_gpu, g3d, fps = result
            print(f"\nGame: {matched_game}")
            print(f"GPU:  {matched_gpu} (G3DMark: {g3d})")
            print(f"Predicted 1080p High FPS: {fps:.1f} FPS")
    elif (int(selection) == 5):
        exit_loop = y
    else:
        retry = input("\nInvalid selection entered, would you like to try again? \n Enter (y/N) ")
        if (retry == USER_EXIT):
            exit_loop = 'y'

if __name__ == "__main__":
    run_gpu_rec_handler()