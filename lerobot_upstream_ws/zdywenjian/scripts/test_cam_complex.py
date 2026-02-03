import cv2
import time
import threading

def open_cam(idx):
    print(f"Opening /dev/video{idx}...")
    cap = cv2.VideoCapture(idx)
    if not cap.isOpened():
        print(f"Failed to open /dev/video{idx}")
        return None
    
    # Mimic lerobot camera_opencv settings
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    print(f"Cam {idx}: w={width}, h={height}")
    return cap

def test_sequential():
    print("\n--- Sequential Test ---")
    caps = []
    for idx in [0, 2, 8]:
        cap = open_cam(idx)
        if cap: caps.append(cap)
    
    print(f"Opened {len(caps)} cameras.")
    for cap in caps: cap.release()

if __name__ == "__main__":
    test_sequential()
