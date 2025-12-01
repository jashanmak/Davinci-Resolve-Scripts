# DaVinci Resolve Auto-Grouper

This plugin (script) automatically analyzes the clips in your current timeline and groups similar-looking ones together.

## Requirements

- **DaVinci Resolve Studio** (Free version might work, but Studio has full scripting support).
- **Python 3.6+** installed and configured in DaVinci Resolve.
- **OpenCV** and **Numpy** libraries installed in your Python environment.

## Installation

1.  **Install Dependencies**:
    Open your terminal or command prompt and run:
    ```bash
    pip install opencv-python numpy
    ```
    Make sure this is the same Python environment that DaVinci Resolve is using (check Resolve Preferences > System > General > Python Interpreter).

2.  **Save the Script**:
    Save `auto_group_clips.py` to a known location, or put it in your DaVinci Resolve Scripts folder:
    - **Windows**: `%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Fusion\Scripts\Comp` (or similar for Edit/Color page scripts if you prefer)
    - **Mac**: `/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Comp`

## Usage

1.  Open your project in DaVinci Resolve.
2.  Open the **Color Page**.
3.  Go to **Workspace** > **Console** > **Python**.
4.  Run the script:
    ```python
    exec(open("path/to/auto_group_clips.py").read())
    ```
    Or, if you placed it in the Scripts folder, you can run it from the **Workspace** > **Scripts** menu.

## How it Works

1.  The script iterates through all video clips in the first video track.
2.  It grabs a thumbnail for each clip (this may briefly move the playhead).
3.  It calculates a color histogram for each clip.
4.  It clusters the clips based on visual similarity.
5.  It attempts to assign assign a **Clip Color** (e.g., Orange, Blue) to visually group the clips in the timeline.

## Troubleshooting

- **"Could not import DaVinciResolveScript"**:
    1.  Ensure DaVinci Resolve is installed.
    2.  Locate the `Developer/Scripting/Modules/Windows` folder in your DaVinci Resolve installation directory (usually in `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support` or `C:\Program Files\Blackmagic Design\DaVinci Resolve`).
    3.  Copy the path to that folder.
    4.  Open `auto_group_clips.py` and add that path to the `possible_paths` list in the `get_resolve()` function.
    5.  Alternatively, set a `PYTHONPATH` environment variable pointing to that folder.

- **"DaVinci Resolve is not running"**: Make sure Resolve is open before running the script.
- **"Error: OpenCV..."**: You need to install the `opencv-python` library (`pip install opencv-python`).
- **Script is slow**: Analyzing images takes time. For a long timeline, this might take a few minutes.
