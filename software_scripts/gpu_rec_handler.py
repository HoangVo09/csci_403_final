from database_accessor import fetch_credentials
def gpu_rec_handler():
    selection = input("Welcome! \n Would you like to see which GPUs can run a specific game? Enter 0 \n Alternatively, would you like to see which games can be run on a specific GPU? Enter 1")
    if (selection == 0):
        games = []
        while True:
            print("Input the list of games you would like to check. Input d when done")
            game = input("Game: ")
            if (game == d):
                break
            games.append(game)
        
        for i in range(len(games)):
            cursor.execute("SELECT names FROM gpus WHERE g3dmark > (SELECT min_gpu FROM games WHERE name = %(s)) ORDER BY g3dmark", games[i])
    if (selection == 1):
        print("Input the GPU you would like to test")
        cursor.execute("SELECT name FROM games WHERE min_g3d < (SELECT g3dmark FROM gpus WHERE names = %(s))" , games[i])

if __name__ == "__main__":
    fetch_credentials()
    gpu_rec_handler()