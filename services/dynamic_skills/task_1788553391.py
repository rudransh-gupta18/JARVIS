import os
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch

# Define the content for the PDF
def create_cricket_pdf():
    # Create a sample stylesheet
    styles = {
        'Heading1': ParagraphStyle(
            name='Heading1',
            fontSize=24,
            leading=30,
            alignment=1,
            color='#000000',
            fontName='Helvetica-Bold',
            bold=True
        ),
        'Heading2': ParagraphStyle(
            name='Heading2',
            fontSize=18,
            leading=22,
            alignment=1,
            color='#000000',
            fontName='Helvetica-Bold',
            bold=True
        ),
        'BodyText': ParagraphStyle(
            name='BodyText',
            fontSize=12,
            leading=14,
            alignment=1,
            color='#000000',
            fontName='Helvetica',
            spaceBefore=12
        )
    }

    # Create the PDF content
    content = [
        Paragraph('Cricket Overview', styles['Heading1']),
        Spacer(1, 0.5 * inch),
        Paragraph('Cricket is a popular team sport played with a bat and ball.', styles['BodyText']),
        Spacer(1, 0.5 * inch),
        Paragraph('The game is played between two teams, each consisting of 11 players.', styles['BodyText']),
        Spacer(1, 0.5 * inch),
        Paragraph('The objective of the game is to score runs by hitting the ball with the bat and running between the wickets.', styles['BodyText']),
        Spacer(1, 0.5 * inch),
        Paragraph('The game is divided into innings, with each team getting a chance to bat and bowl.', styles['BodyText']),
        Spacer(1, 0.5 * inch),
        Paragraph('The team with the most runs at the end of the game wins.', styles['BodyText'])
    ]

    # Create the PDF file
    output_file_path = os.path.join(r"C:\Users\rudra\OneDrive\Desktop", "Cricket_Overview.pdf")
    doc = SimpleDocTemplate(output_file_path, pagesize=(8.5 * inch, 11 * inch))
    doc.build(content)

# Open the created PDF file
try:
    os.startfile(output_file_path)
except Exception as e:
    print(f"Failed to open the PDF file: {e}")

# Print the final message
print("RESULT: A PDF titled 'Cricket Overview' has been created and saved to your desktop.")

# Execute the script
create_cricket_pdf()