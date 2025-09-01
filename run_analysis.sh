#!/bin/bash

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Activate virtual environment
source "$SCRIPT_DIR/venv/bin/activate"

# Run the main.py script
python "$SCRIPT_DIR/main.py"

# Keep the terminal window open until user presses Enter
echo "Press Enter to close..."
read