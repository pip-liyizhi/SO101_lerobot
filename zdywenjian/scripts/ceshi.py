import cv2

def main():
    camera_index = 0  # 可改为 1/2/3...
    cap = cv2.VideoCapture(camera_index, cv2.CAP_V4L2)

    if not cap.isOpened():
        print(f"无法打开摄像头: /dev/video{camera_index}")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("读取帧失败")
            break

        cv2.imshow("Camera", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()