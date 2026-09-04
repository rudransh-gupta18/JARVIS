"""
services/files.py — File Finder and Folder Organizer for Jarvis
"""

import os
import shutil
import glob
from pathlib import Path

USER_HOME = Path.home()
SEARCH_DIRS = [
    USER_HOME / "Desktop",
    USER_HOME / "Documents",
    USER_HOME / "Downloads",
    USER_HOME / "OneDrive" / "Desktop",
    USER_HOME / "OneDrive" / "Documents",
]

# File categorization extensions for Downloads organizer
EXT_MAP = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico"],
    "Documents": [".pdf", ".docx", ".doc", ".xlsx", ".pptx", ".txt", ".csv", ".epub"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Installers": [".exe", ".msi", ".dmg", ".pkg"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".json", ".sql", ".ipynb"],
}

def find_files(query: str, max_results: int = 5) -> str:
    """Searches user desktop and document directories for matching files/folders."""
    q_lower = query.lower().strip()
    matches = []

    for base_dir in SEARCH_DIRS:
        if not base_dir.exists():
            continue
        try:
            for root, dirs, files in os.walk(base_dir):
                # Don't scan deep inside hidden/.git/node_modules dirs
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'AppData']]
                for name in dirs + files:
                    if q_lower in name.lower():
                        matches.append(os.path.join(root, name))
                        if len(matches) >= max_results:
                            break
                if len(matches) >= max_results:
                    break
        except Exception:
            continue

    if not matches:
        return f"I couldn't find any files or folders matching {query}, Sir."

    # Return top matches
    basenames = [os.path.basename(m) for m in matches]
    # Open the location of the first match in explorer safely without shell interpolation
    first_dir = os.path.dirname(matches[0])
    try:
        import subprocess
        subprocess.run(["explorer", first_dir])
    except Exception:
        pass
    return f"Found {len(matches)} matching items: {', '.join(basenames)}. I opened the folder for you, Sir."


def organize_downloads() -> str:
    """Organizes files in Downloads folder into categorized subfolders."""
    downloads_path = USER_HOME / "Downloads"
    if not downloads_path.exists():
        return "I could not find your Downloads directory, Sir."

    moved_count = 0
    for item in downloads_path.iterdir():
        if item.is_file() and not item.name.startswith("."):
            ext = item.suffix.lower()
            category = "Others"
            for cat, extensions in EXT_MAP.items():
                if ext in extensions:
                    category = cat
                    break
            
            dest_dir = downloads_path / category
            dest_dir.mkdir(exist_ok=True)
            try:
                shutil.move(str(item), str(dest_dir / item.name))
                moved_count += 1
            except Exception:
                pass

    if moved_count == 0:
        return "Your Downloads folder is already clean and organized, Sir."
    return f"Organized {moved_count} files in your Downloads folder into category folders, Sir."
