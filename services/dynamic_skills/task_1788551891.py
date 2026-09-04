import os
import csv
import random

# Define the students' names and marks
students = [
    {"name": "Rudra", "Math": random.randint(1, 100), "Physics": random.randint(1, 100)},
    {"name": "Rohan", "Math": random.randint(1, 100), "Physics": random.randint(1, 100)},
    {"name": "Aarav", "Math": random.randint(1, 100), "Physics": random.randint(1, 100)},
    {"name": "Ishaan", "Math": random.randint(1, 100), "Physics": random.randint(1, 100)},
    {"name": "Aryan", "Math": random.randint(1, 100), "Physics": random.randint(1, 100)},
]

# Create the CSV file
try:
    with open(os.path.join(os.path.expanduser("~"), "Desktop", "student_scores.csv"), "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Name", "Math", "Physics"])
        for student in students:
            writer.writerow([student["name"], student["Math"], student["Physics"]])
except Exception as e:
    print(f"Failed to create CSV file: {e}")

# Calculate the average score
try:
    total_math = sum(student["Math"] for student in students)
    total_physics = sum(student["Physics"] for student in students)
    average_math = total_math / len(students)
    average_physics = total_physics / len(students)
    print(f"Average Math score: {average_math:.2f}")
    print(f"Average Physics score: {average_physics:.2f}")
except Exception as e:
    print(f"Failed to calculate average scores: {e}")

# Print the final message
print("RESULT: Created a CSV file named student_scores.csv on the Desktop with 5 sample students' Math and Physics marks, and calculated their average scores.")