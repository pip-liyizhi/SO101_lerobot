import cv2
import time

def test_cam(idx):
    print(f"Testing /dev/video{idx}...")
    cap = cv2.VideoCapture(idx)
    if not cap.isOpened():
        print(f"Failed to open /dev/video{idx}")
        return
    
    # Try setting width/height as the actor does
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    ret, frame = cap.read()
    if ret:
        print(f"Success: Read frame from /dev/video{idx}, shape={frame.shape}")
    else:
        print(f"Failed to read frame from /dev/video{idx}")
    
    cap.release()

if __name__ == "__main__":
    # Test video0, video2, video8 as used in config
    test_cam(0)
    test_cam(2)
    test_cam(8)
