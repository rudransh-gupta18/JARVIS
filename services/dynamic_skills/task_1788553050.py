import os
import random
import string

# List of random English words
words = ["apple", "banana", "cherry", "date", "elderberry", "fig", "grape", "honeydew"]

# Function to generate a random word
def generate_random_word():
    return ''.join(random.choice(string.ascii_lowercase) for _ in range(5))

# Create a text file on the desktop with random words
def create_text_file():
    output_path = os.path.join(os.path.expanduser('~'), 'Desktop', 'random_words.txt')
    with open(output_path, 'w') as file:
        for _ in range(10):
            file.write(generate_random_word() + '\n')
    print("Created a text file with random words on the desktop.")

# Main function
def main():
    create_text_file()
    print("RESULT: Created a text file with 10 random English words on the desktop.")

# Call the main function
if __name__ == "__main__":
    main()
    os.startfile(os.path.join(os.path.expanduser('~'), 'Desktop', 'random_words.txt'))