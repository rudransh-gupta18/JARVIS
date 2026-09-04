import os
import shutil
import datetime

# Define the motivational quote
motivational_quote = "Believe you can and you're halfway there. - Theodore Roosevelt"

# Define the output file path
output_file_path = os.path.join(os.path.expanduser("~"), "Desktop", "hello_jarvis.txt")

# Define the input file paths
input_file_paths = []

# Check for input files in Downloads and Desktop directories
for root, dirs, files in os.walk("C:\\Users\\rudra\\Downloads"):
    for file in files:
        if file.endswith(('.pdf', '.jpg', '.png', '.csv', '.xlsx', '.txt')):
            input_file_paths.append(os.path.join(root, file))

for root, dirs, files in os.walk("C:\\Users\\rudra\\OneDrive\\Desktop"):
    for file in files:
        if file.endswith(('.pdf', '.jpg', '.png', '.csv', '.xlsx', '.txt')):
            input_file_paths.append(os.path.join(root, file))

# Create the output file
with open(output_file_path, "w") as f:
    f.write(motivational_quote)

# Copy input files to Desktop if they exist
for file in input_file_paths:
    shutil.copy(file, os.path.join(os.path.expanduser("~"), "Desktop"))

# Open the output file
try:
    os.startfile(output_file_path)
except Exception as e:
    print(f"Failed to open output file: {e}")

# Print the final message
print(f"RESULT: Created a file named hello_jarvis.txt on your Desktop with a motivational quote: {motivational_quote}")
print(f"Created on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")