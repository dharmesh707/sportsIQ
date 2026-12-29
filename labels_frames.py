import cv2, glob, os

for path in glob.glob("trimmed_clips/*.mp4"):
    name = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join("rtmpose_output", "label_frames", name)
    os.makedirs(out, exist_ok=True)
    video, i = cv2.VideoCapture(path), 0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        cv2.putText(frame, str(i), (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 255), 4)
        cv2.imwrite(os.path.join(out, f"{i:04d}.jpg"), frame)
        i += 1
    video.release()
    print(name, i, "frames")