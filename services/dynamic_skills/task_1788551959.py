import os
import datetime
import platform
import csv
import pandas as pd

# Define the output file path
output_file_path = os.path.join(os.path.expanduser("~"), "Desktop", "system_summary.txt")

# Define the input file paths
input_file_path = os.path.join(os.path.expanduser("~"), "Desktop")

# Define the output file paths
output_csv_path = os.path.join(os.path.expanduser("~"), "Desktop", "system_summary.csv")
output_pdf_path = os.path.join(os.path.expanduser("~"), "Desktop", "system_summary.pdf")
output_excel_path = os.path.join(os.path.expanduser("~"), "Desktop", "system_summary.xlsx")

# Get the CPU architecture
cpu_architecture = platform.machine()

# Get the total RAM in GB
total_ram = os.cpu_count() * 2  # Assuming 2 cores per CPU

# Get the current timestamp
current_timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Create the output file
with open(output_file_path, "w") as file:
    file.write(f"CPU Architecture: {cpu_architecture}\n")
    file.write(f"Total RAM: {total_ram} GB\n")
    file.write(f"Current Timestamp: {current_timestamp}\n")

# Create the CSV file
with open(output_csv_path, "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow([cpu_architecture, total_ram, current_timestamp])

# Create the PDF file
import fpdf
pdf = fpdf.FPDF()
pdf.add_page()
pdf.set_font("Arial", size=15)
pdf.cell(200, 10, txt="System Summary", ln=True, align='C')
pdf.cell(200, 10, txt=f"CPU Architecture: {cpu_architecture}", ln=True, align='L')
pdf.cell(200, 10, txt=f"Total RAM: {total_ram} GB", ln=True, align='L')
pdf.cell(200, 10, txt=f"Current Timestamp: {current_timestamp}", ln=True, align='L')
pdf.output(output_pdf_path)

# Create the Excel file
import xlsxwriter
workbook = xlsxwriter.Workbook(output_excel_path)
worksheet = workbook.add_worksheet()
worksheet.write(0, 0, "CPU Architecture")
worksheet.write(0, 1, "Total RAM")
worksheet.write(0, 2, "Current Timestamp")
worksheet.write(1, 0, cpu_architecture)
worksheet.write(1, 1, total_ram)
worksheet.write(1, 2, current_timestamp)
workbook.close()

# Try to open the output files
try:
    os.startfile(output_file_path)
    os.startfile(output_csv_path)
    os.startfile(output_pdf_path)
    os.startfile(output_excel_path)
except Exception as e:
    print(f"Error opening output files: {e}")

# Print the final message
print("RESULT: System summary file created on your desktop with CPU architecture, total RAM, and current timestamp.")