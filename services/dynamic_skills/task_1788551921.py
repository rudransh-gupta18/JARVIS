import os
import datetime
import platform
import csv
import pandas as pd

# Define the output file path
output_file_path = os.path.join(os.path.expanduser("~"), "Desktop", "system_summary.txt")

# Check if output file already exists
if os.path.exists(output_file_path):
    print("Output file already exists, skipping creation.")
else:
    # Get CPU architecture
    cpu_architecture = platform.machine()

    # Get total RAM in GB
    total_ram = os.sys.getloadavg()[0]
    total_ram_gb = round(total_ram / (1024.0 ** 3), 2)

    # Get current timestamp
    current_timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Create output file
    with open(output_file_path, "w", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow([cpu_architecture, str(total_ram_gb), current_timestamp])

    # Print a clear final message
    print("RESULT: System summary created successfully. Output file saved to Desktop.")

# Call os.startfile() on output file if it exists
if os.path.exists(output_file_path):
    try:
        os.startfile(output_file_path)
    except Exception as e:
        print(f"Error opening output file: {e}")