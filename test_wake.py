from wake_word import listen_for_wake_word


while True:

    if listen_for_wake_word():

        print("Activated!")