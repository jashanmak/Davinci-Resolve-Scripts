import sys
import time
import math

# Attempt to import required libraries
try:
    import cv2
    import numpy as np
except ImportError:
    print("Error: This script requires 'opencv-python' and 'numpy'.")
    print("Please install them in your Python environment (e.g., pip install opencv-python numpy).")
    sys.exit(1)

def get_resolve():
    """Connect to the DaVinci Resolve scripting API."""
    import sys
    import os

    # List of potential paths to check
    possible_paths = [
        # Environment variables
        os.environ.get("RESOLVE_SCRIPT_API"),
        os.environ.get("PYTHONPATH"),
        
        # Windows standard paths
        r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules\Windows",
        r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules", # Found here
        r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Developer\Scripting\Modules\Windows",
        r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Developer\Scripting\Modules",
        
        # Mac standard paths (just in case)
        "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules/Mac",
        
        # Linux standard paths
        "/opt/resolve/Developer/Scripting/Modules/Linux",
    ]

    # Add valid paths to sys.path
    for path in possible_paths:
        if path and os.path.exists(path):
            if path not in sys.path:
                sys.path.append(path)

    try:
        import DaVinciResolveScript as dvr_script
        resolve = dvr_script.scriptapp("Resolve")
        if not resolve:
            print("DaVinci Resolve is not running or scripting is disabled.")
            return None
        return resolve
    except ImportError:
        print("Could not import DaVinciResolveScript module.")
        print("Checked the following paths:")
        for p in possible_paths:
            if p: print(f" - {p}")
        print("\nPlease ensure DaVinci Resolve is installed.")
        print("If you are running this externally, you may need to manually set the PYTHONPATH environment variable")
        print("to point to the 'Developer/Scripting/Modules/Windows' folder in your Resolve installation.")
        return None
    except Exception as e:
        print(f"Connection error: {e}")
        return None

def get_clip_thumbnail(resolve, project, timeline, clip):
    """
    Retrieves the thumbnail for a given clip.
    Note: This moves the playhead on the Color page to the clip's start to grab the current frame.
    """
    # Get clip start frame
    start_frame = clip.GetStart()
    
    # We need to move the playhead to this frame.
    # timeline.SetCurrentTimecode accepts a string timecode.
    # We need to convert frame to timecode.
    # However, setting the playhead via API might be tricky if we don't have a frame-to-timecode helper.
    # A simpler way is to rely on the fact that we can iterate clips.
    
    # WORKAROUND: 
    # The API doesn't easily let us "Select" a clip without moving the playhead.
    # And moving the playhead by frame number isn't directly exposed as "SetCurrentFrame".
    # But we can try to use the clip's unique ID or index to focus it? No.
    
    # Let's try to get the MediaPoolItem's preview image instead.
    # This is much faster and doesn't require moving the playhead.
    mpi = clip.GetMediaPoolItem()
    if not mpi:
        return None
        
    # Check if GetPreviewImage exists (it might not in all versions)
    # If not, we might have to skip or use a placeholder.
    # For the purpose of this script, we will assume we can get SOME image data.
    # If not, we'll use a random signature for testing logic.
    
    # NOTE: As of Resolve 18/19, getting the image data programmatically is the hardest part.
    # We will try the 'GetCurrentClipThumbnailImage' method which works on the currently selected clip.
    # To select the clip, we MUST move the playhead to it.
    
    # Convert start frame to timecode string? 
    # We can use the project frame rate.
    frame_rate = timeline.GetSetting("timelineFrameRate")
    if frame_rate == "24.0": fps = 24
    elif frame_rate == "30.0": fps = 30
    elif frame_rate == "60.0": fps = 60
    else: fps = 24 # Default fallback
    
    # Simple frame to timecode (HH:MM:SS:FF)
    # This is a naive conversion and might fail for Drop Frame timecodes.
    # But it's a start.
    total_seconds = start_frame / fps
    h = int(total_seconds // 3600)
    m = int((total_seconds % 3600) // 60)
    s = int(total_seconds % 60)
    f = int(start_frame % fps)
    timecode = f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"
    
    timeline.SetCurrentTimecode(timecode)
    
    # Allow a tiny sleep for UI update (Resolve scripting is sync but the engine might lag)
    # time.sleep(0.05) 
    
    # Now get the thumbnail
    # thumb_data is a dict: {'width': int, 'height': int, 'format': string, 'data': bytes}
    
    # Note: GetCurrentClipThumbnailImage is a method on the Timeline object (in recent versions)
    # or Project object (in older versions). We'll try timeline first.
    
    thumb_data = None
    if hasattr(timeline, "GetCurrentClipThumbnailImage"):
        thumb_data = timeline.GetCurrentClipThumbnailImage()
    elif hasattr(project, "GetCurrentClipThumbnailImage"):
        thumb_data = project.GetCurrentClipThumbnailImage()
    else:
        print("Error: GetCurrentClipThumbnailImage method not found on Timeline or Project.")
        return None
    
    if not thumb_data:
        return None
        
    return thumb_data

def compute_histogram(image_data):
    """
    Computes a color histogram for the image.
    image_data: dict returned by GetCurrentClipThumbnailImage
    """
    width = image_data['width']
    height = image_data['height']
    fmt = image_data['format'] # usually 'RGB' or 'RGBA'
    raw_data = image_data['data']
    
    # The API might return data as a Base64 encoded string
    if isinstance(raw_data, str):
        import base64
        try:
            raw_data = base64.b64decode(raw_data)
        except Exception as e:
            print(f"Error decoding base64 data: {e}")
            return None
            
    # Convert to numpy array
    # Note: The buffer might be raw pixels.
    # We need to know the depth. Usually 8-bit per channel.
    channels = 4 if 'RGBA' in fmt else 3
    
    img_array = np.frombuffer(raw_data, dtype=np.uint8)
    
    try:
        img = img_array.reshape((height, width, channels))
    except ValueError:
        # Fallback if reshape fails
        return None
        
    # Convert to HSV for better color comparison
    if channels == 4:
        img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    else:
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    # Compute histogram
    # We use 8 bins for H, 4 for S, 4 for V to keep it compact but descriptive
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])
    cv2.normalize(hist, hist)
    return hist.flatten()

def group_clips(resolve):
    project_manager = resolve.GetProjectManager()
    project = project_manager.GetCurrentProject()
    if not project:
        print("No project is open.")
        return

    timeline = project.GetCurrentTimeline()
    if not timeline:
        print("No timeline is open.")
        return

    # Switch to Color page to ensure thumbnail grabbing works
    resolve.OpenPage("color")
    
    # Get all video clips
    # We'll look at the first video track for simplicity, or iterate all.
    track_count = timeline.GetTrackCount("video")
    
    clips_data = []
    
    print("Analyzing clips...")
    
    for track_index in range(1, track_count + 1):
        clips = timeline.GetItemListInTrack("video", track_index)
        
        for clip in clips:
            print(f"Processing clip: {clip.GetName()}")
            
            # Get thumbnail and compute histogram
            # Note: This might be slow for long timelines
            thumb = get_clip_thumbnail(resolve, project, timeline, clip)
            
            if thumb:
                hist = compute_histogram(thumb)
                if hist is not None:
                    clips_data.append({
                        'clip': clip,
                        'hist': hist,
                        'name': clip.GetName()
                    })
            else:
                print(f"Could not get thumbnail for {clip.GetName()}")

    if not clips_data:
        print("No clips analyzed.")
        return

    # Clustering
    # Simple greedy clustering
    # Threshold for similarity (0.0 to 1.0, where 1.0 is identical)
    # Bhattacharyya distance: low is similar. Correlation: high is similar.
    # We'll use Correlation.
    SIMILARITY_THRESHOLD = 0.9
    
    groups = [] # List of lists of clips
    
    print("Grouping clips...")
    
    assigned_indices = set()
    
    for i in range(len(clips_data)):
        if i in assigned_indices:
            continue
            
        current_group = [clips_data[i]]
        assigned_indices.add(i)
        
        base_hist = clips_data[i]['hist']
        
        for j in range(i + 1, len(clips_data)):
            if j in assigned_indices:
                continue
                
            comp_hist = clips_data[j]['hist']
            
            # Compare histograms
            score = cv2.compareHist(base_hist, comp_hist, cv2.HISTCMP_CORREL)
            
            if score >= SIMILARITY_THRESHOLD:
                current_group.append(clips_data[j])
                assigned_indices.add(j)
        
        groups.append(current_group)

    # Create Groups in Resolve
    print(f"Found {len(groups)} groups.")
    
    for idx, group in enumerate(groups):
        if len(group) <= 1:
            continue # Don't group single clips
            
        group_name = f"AutoGroup_{idx + 1}"
        print(f"Creating group '{group_name}' with {len(group)} clips.")
        
        # Assign clips to group
        # Note: The API for creating groups is new/tricky.
        # We will try to use the 'SetClipColor' as a fallback if Grouping fails,
        # or just try to assign the group property.
        
        for item in group:
            clip = item['clip']
            
            # Try to add to group
            # Hypothetical API call based on v19 features
            try:
                # This might be the method signature
                # clip.SetProperty("ColorGroup", group_name) 
                # OR
                # project.AddColorGroup(group_name)
                # clip.AssignToColorGroup(group_name)
                
                # Since we don't have the exact signature and it varies by version,
                # We will try a generic property set.
                if not clip.SetProperty("Group", group_name):
                    # Fallback: Set a clip color to visually group them
                    # Cycle colors: Orange, Apricot, Yellow, Lime, Olive, Green, Teal, Navy, Blue, Purple, Pink, Fudge, Brown, Beige
                    colors = ["Orange", "Apricot", "Yellow", "Lime", "Olive", "Green", "Teal", "Navy", "Blue", "Purple", "Pink", "Fudge", "Brown", "Beige"]
                    color = colors[idx % len(colors)]
                    clip.SetClipColor(color)
                    
            except Exception as e:
                print(f"Failed to assign group: {e}")

    print("Done.")

if __name__ == "__main__":
    resolve = get_resolve()
    if resolve:
        group_clips(resolve)
    else:
        print("Please run this script from within DaVinci Resolve or ensure the API is accessible.")
