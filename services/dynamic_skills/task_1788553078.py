import os
import subprocess
import shutil
import pandas as pd

def create_pdf_on_cricut():
    # Check for input files
    pdf_files = [f for f in os.listdir(r"C:\Users\rudra\Downloads") if f.endswith('.pdf')]
    desktop_files = [f for f in os.listdir(r"C:\Users\rudra\OneDrive\Desktop") if f.endswith('.pdf')]

    # Check if input files exist
    if pdf_files:
        input_pdf = pdf_files[0]
        print(f"Using input PDF: {input_pdf}")
    elif desktop_files:
        input_pdf = desktop_files[0]
        print(f"Using input PDF from desktop: {input_pdf}")
    else:
        print("No input PDF found. Exiting.")
        return

    # Create output PDF
    output_pdf = "output.pdf"
    output_path = r"C:\Users\rudra\OneDrive\Desktop"
    shutil.copy(input_pdf, output_path)
    os.startfile(output_path)

    # Create CSV output
    output_csv = "output.csv"
    output_path = r"C:\Users\rudra\OneDrive\Desktop"
    df = pd.DataFrame({'Name': ['John', 'Anna', 'Peter', 'Linda'], 'Age': [28, 24, 35, 32]})
    df.to_csv(output_csv, index=False)
    os.startfile(output_csv)

    # Create Excel output
    output_excel = "output.xlsx"
    output_path = r"C:\Users\rudra\OneDrive\Desktop"
    df = pd.DataFrame({'Name': ['John', 'Anna', 'Peter', 'Linda'], 'Age': [28, 24, 35, 32]})
    df.to_excel(output_excel, index=False)
    os.startfile(output_excel)

    # Create text output
    output_txt = "output.txt"
    output_path = r"C:\Users\rudra\OneDrive\Desktop"
    with open(output_txt, 'w') as f:
        f.write("This is a text output file.")
    os.startfile(output_txt)

    # Create image output
    output_img = "output.png"
    output_path = r"C:\Users\rudra\OneDrive\Desktop"
    subprocess.run(['convert', input_pdf, output_img])

    # Print final message
    print("RESULT: Created PDF, CSV, Excel, text, and image output files on desktop.")

create_pdf_on_cricut()