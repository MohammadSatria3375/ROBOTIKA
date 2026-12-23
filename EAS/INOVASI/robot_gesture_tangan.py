"""Kendalikan ESP32 dengan gesture tangan.

Perintah serial mengikuti Robot/Robot.ino:
  telapak terbuka = 0 (berhenti)
  kepalan = 1 (maju)
  satu telunjuk tegak = 3 (belok kanan)
  pose dua jari/Victory = 2 (belok kiri)
  tiga jari terangkat = 4 (mundur)

Jalankan lewat jalankan_robot_gesture.bat atau:
  python robot_gesture_tangan.py --port COM3 --camera 0
Tekan Q untuk berhenti. Gesture yang tidak dikenali membuat robot berhenti.
"""

import argparse
import sys
import time
from pathlib import Path

try:
    import cv2
    import mediapipe as mp
    import serial
    from serial.tools import list_ports
except ImportError as exc:
    print("Pustaka belum tersedia. Jalankan jalankan_robot_gesture.bat terlebih dahulu.")
    print(f"Detail: {exc}")
    raise SystemExit(1)


BAUD_RATE = 115200
GESTURE_SCORE_MIN = 0.65
GESTURE_STABLE_FRAMES = 3
WINDOW_NAME = "Kontrol robot - telapak STOP / kepalan MAJU"
MODEL_PATH = Path(__file__).with_name("gesture_recognizer.task")
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]


def pilih_port(port_diminta):
    if port_diminta:
        return port_diminta

    ports = list(list_ports.comports())
    if len(ports) == 1:
        print(f"ESP32 terdeteksi pada {ports[0].device}: {ports[0].description}")
        return ports[0].device
    if not ports:
        raise RuntimeError("Port ESP32 tidak ditemukan. Sambungkan ESP32 dengan kabel USB data.")

    print("Port serial yang tersedia:")
    for index, port in enumerate(ports, start=1):
        print(f"  {index}. {port.device} — {port.description}")
    try:
        choice = int(input("Pilih nomor port ESP32: ").strip()) - 1
        return ports[choice].device
    except (ValueError, IndexError):
        raise RuntimeError("Nomor port tidak valid.")


def kirim_perintah(connection, perintah):
    # Firmware Robot.ino membaca satu karakter: 0/1/2/3. Newline tidak perlu.
    connection.write(str(perintah).encode("ascii"))


def gambar_tangan(frame, result):
    height, width = frame.shape[:2]
    for landmarks in result.hand_landmarks:
        points = [
            (int(mark.x * width), int(mark.y * height))
            for mark in landmarks
        ]
        for start, end in HAND_CONNECTIONS:
            cv2.line(frame, points[start], points[end], (70, 220, 70), 2)
        for point in points:
            cv2.circle(frame, point, 4, (40, 80, 255), -1)


def gesture_teratas(result):
    """Ambil nama dan skor gesture terbaik dari tangan pertama yang terlihat."""
    if not result.gestures or not result.gestures[0]:
        return "None", 0.0
    category = result.gestures[0][0]
    return category.category_name, float(category.score)


def pose_tiga_jari(result):
    """Deteksi tiga dari empat jari panjang terangkat memakai landmark tangan."""
    if not result.hand_landmarks:
        return False

    landmarks = result.hand_landmarks[0]
    # Pasangan tip/PIP: telunjuk, tengah, manis, kelingking.
    jari_terangkat = sum(
        landmarks[tip].y < landmarks[pip].y
        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18))
    )
    return jari_terangkat == 3


def main():
    parser = argparse.ArgumentParser(
        description="Telapak=stop, kepalan=maju, telunjuk=kanan, dua jari kiri."
    )
    parser.add_argument("--port", help="Port ESP32, misalnya COM3; otomatis jika hanya satu port.")
    parser.add_argument("--camera", type=int, default=0, help="Nomor kamera; biasanya 0.")
    args = parser.parse_args()

    if not MODEL_PATH.is_file():
        print(f"Model gesture tidak ditemukan: {MODEL_PATH}")
        print("Jalankan jalankan_robot_gesture.bat agar model diunduh otomatis.")
        return 1

    camera = None
    connection = None
    try:
        camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(args.camera)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not camera.isOpened():
            raise RuntimeError(f"Kamera {args.camera} tidak dapat dibuka. Coba --camera 1.")

        port = pilih_port(args.port)
        connection = serial.Serial(port, BAUD_RATE, timeout=1, write_timeout=1)
        # Membuka port dapat me-reset ESP32. Pastikan motor berhenti setelah boot.
        time.sleep(2)
        connection.reset_input_buffer()
        kirim_perintah(connection, 0)
        perintah_aktif = 0

        base_options = mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH))
        options = mp.tasks.vision.GestureRecognizerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.55,
            min_hand_presence_confidence=0.55,
            min_tracking_confidence=0.55,
        )

        print("Kontrol aktif: telapak=STOP, kepalan=MAJU, telunjuk=KANAN, V=KIRI. Tekan Q untuk keluar.")
        gesture_kandidat = None
        kandidat_frames = 0
        previous_timestamp = 0

        with mp.tasks.vision.GestureRecognizer.create_from_options(options) as recognizer:
            cv2.namedWindow(WINDOW_NAME)
            while True:
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("Gambar kamera terputus.")

                # Tampilan dicerminkan agar gerakan tangan terasa alami seperti cermin.
                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                timestamp = max(previous_timestamp + 1, time.monotonic_ns() // 1_000_000)
                previous_timestamp = timestamp
                result = recognizer.recognize_for_video(image, timestamp)
                gambar_tangan(frame, result)

                name, score = gesture_teratas(result)
                # Open_Palm tetap menjadi STOP prioritas; selain itu, tiga jari
                # panjang yang terangkat dikenali sendiri karena bukan label bawaan.
                if not (name == "Open_Palm" and score >= GESTURE_SCORE_MIN) and pose_tiga_jari(result):
                    name, score = "Three_Fingers", 1.0

                if name == "Open_Palm" and score >= GESTURE_SCORE_MIN:
                    gesture_kandidat = None
                    kandidat_frames = 0
                    perintah_target = 0
                    status = f"TELAPAK TERBUKA - STOP ({score:.2f})"
                elif name in ("Closed_Fist", "Pointing_Up", "Victory", "Three_Fingers") and score >= GESTURE_SCORE_MIN:
                    perintah_gesture = {
                        "Closed_Fist": 1,
                        "Pointing_Up": 3,
                        "Victory": 2,
                        "Three_Fingers": 4,
                    }[name]
                    if gesture_kandidat == name:
                        kandidat_frames += 1
                    else:
                        gesture_kandidat = name
                        kandidat_frames = 1

                    if kandidat_frames >= GESTURE_STABLE_FRAMES:
                        perintah_target = perintah_gesture
                        status = {
                            1: "KEPALAN - MAJU",
                            2: "DUA JARI/V - BELOK KIRI",
                            3: "SATU TELUNJUK - BELOK KANAN",
                            4: "TIGA JARI - MUNDUR",
                        }[perintah_target]
                    else:
                        # Pertahankan perintah aktif sampai gesture baru stabil.
                        perintah_target = perintah_aktif
                        status = f"Tahan gesture {kandidat_frames}/{GESTURE_STABLE_FRAMES}..."
                else:
                    gesture_kandidat = None
                    kandidat_frames = 0
                    perintah_target = 0
                    status = "TANGAN TIDAK DIKENALI - STOP"

                if perintah_target != perintah_aktif:
                    kirim_perintah(connection, perintah_target)
                    perintah_aktif = perintah_target
                    print(status)

                color = (0, 200, 0) if perintah_aktif else (0, 0, 255)
                cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
                cv2.putText(frame, "Telapak STOP | Kepalan MAJU | 1 kanan | V kiri | 3 mundur | Q keluar",
                            (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.imshow(WINDOW_NAME, frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    except (RuntimeError, serial.SerialException, OSError) as exc:
        print(f"Kontrol tidak dapat berjalan: {exc}")
        return 1
    finally:
        if connection is not None:
            try:
                kirim_perintah(connection, 0)
                connection.close()
            except (serial.SerialException, OSError):
                pass
        if camera is not None:
            camera.release()
        cv2.destroyAllWindows()

    print("Robot dihentikan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
