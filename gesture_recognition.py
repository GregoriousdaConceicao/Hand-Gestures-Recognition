# Presiza Python 3.10 - 3.13. Instala uluk:
#   pip install -U mediapipe opencv-python gTTS pygame

# Dala primeiru presiza internet atu download modelu (8 MB) no kria audio.
# Depois ne'e programa bele la'o offline.

# 1. Importa libraria ne'ebe presiza
import io
import math
import queue
import re
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# 2. Konfigurasaun
CAMERA_INDEX = 0
MAX_CAMERA_FAILURES = 30   # Para programa se kamera falla dala 30 tutuir malu

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "hand_landmarker.task"
MODEL_URLS = [
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task",
    "https://huggingface.co/litert-community/MediaPipe-HandLandmarker-Full/"
    "resolve/main/hand_landmarker.task",
]

# gTTS la iha lian Tetun. "id" mak besik liu.
# Atu uza lian Tetun loos: grava ita nia lian rasik no rai iha pasta "voice"
# ho naran tuir jestura, ezemplu: voice/olaa.mp3, voice/hau.wav
TTS_LANG = "id"
VOICE_DIR = BASE_DIR / "voice"          # Gravasaun rasik (uza uluk se iha)
CACHE_DIR = BASE_DIR / "audio_cache"    # Audio husi gTTS, kria dala ida deit

# 3. Mensajen ba kada jestura
gesture_messages = {
    "Olaa!": "Olaa!",
    "nia Naran": "nia Naran",
    "Hau": "Hau",
    "CHARLES": "Charles",
    "Obrigadu": "Obrigadu",
    "Absolute Cinema!": "Absolute Cinema!",
}

GESTURE_COOLDOWN = 3       # Segundu, konta ketak ba kada jestura
GESTURE_HOLD_FRAMES = 5    # Frame hira tenke hanesan molok simu jestura
GESTURE_LOST_FRAMES = 4    # Frame hira bele lakon molok konsidera jestura hotu
# "Olaa!" hein naruk liu, atu iha tempu hasa'e liman daruak ba "Absolute Cinema!"
HOLD_FRAMES_OVERRIDE = {"Olaa!": 12}

# 4. Limite ba forma liman (sukat ho foto liman loos)
FINGER_UP_RATIO = 1.18     # Distansia tutun-pulsu / PIP-pulsu: boot liu = loke
FINGER_DOWN_RATIO = 1.10   # Ki'ik liu = taka
THUMB_OUT_RATIO = 1.08     # Polegar dook husi ikun = loke
# Forma C. Distansia hotu fahe ho naruk palma, tan ne'e la depende ba kamera
C_MIN_FORWARD = 0.35       # Tutun indikador/klaran hakiduk husi palma ba oin
C_MAX_SPREAD = 0.67        # Indikador-ikun tenke besik malu (la nakloke)
C_GAP_RANGE = (0.40, 1.25) # Distansia polegar-indikador

FINGER_BASES = (5, 9, 13, 17)  # indikador, klaran, anelar, ikun
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14), (14, 15),
    (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]


# ---------------------------------------------------------------- Modelu
def check_model(data):
    """.task mak arkivu zip. Bele iha byte mamuk iha oin, tan ne'e keta haree deit "PK"."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as bundle:
            if "hand_landmarks_detector.tflite" in bundle.namelist():
                return
    except zipfile.BadZipFile:
        pass
    raise ValueError(f"not a valid model ({len(data)} bytes, starts with {data[:16]!r})")


def load_model():
    """Lee modelu husi disku. Download uluk se seidauk iha."""
    if not MODEL_PATH.exists():
        part = MODEL_PATH.with_suffix(".part")
        for url in MODEL_URLS:
            try:
                print("Downloading hand model (8 MB, first run only)...")
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = response.read()
                check_model(data)
                part.write_bytes(data)
                part.replace(MODEL_PATH)
                break
            except Exception as e:
                print(f"  Download failed: {e}")
        else:
            raise RuntimeError(
                "Could not download the hand model. Check your internet, or download\n"
                f"  {MODEL_URLS[0]}\nin a browser and save it as\n  {MODEL_PATH}"
            )
    # Haruka bytes, la'os path: path ho karakter espesial bele falla iha Windows
    return MODEL_PATH.read_bytes()


# ---------------------------------------------------------------- Audio
class Speaker:
    """Toka audio ida-ida iha thread ketak, atu lian la ko'a malu."""

    def __init__(self, messages):
        self.messages = messages
        self.queue = queue.Queue(maxsize=3)
        self.stop_event = threading.Event()
        self.mixer = None
        try:
            import pygame
            pygame.mixer.init()
            self.mixer = pygame.mixer
        except Exception as e:
            print(f"Audio disabled, text only: {e}")
            return
        CACHE_DIR.mkdir(exist_ok=True)
        threading.Thread(target=self._prepare_all, daemon=True).start()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @staticmethod
    def slug(name):
        return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

    def _get_file(self, gesture):
        """Fo fila arkivu audio: gravasaun rasik, cache, ka kria foun."""
        name = self.slug(gesture)
        for ext in (".mp3", ".wav", ".ogg"):
            own = VOICE_DIR / (name + ext)
            if own.exists():
                return own

        text = self.messages[gesture]
        cached = CACHE_DIR / f"{name}-{self.slug(text)}-{TTS_LANG}.mp3"
        if not cached.exists():
            from gtts import gTTS
            part = cached.with_suffix(f".{threading.get_ident()}.part")
            try:
                gTTS(text=text, lang=TTS_LANG).save(str(part))
                part.replace(cached)
            finally:
                part.unlink(missing_ok=True)
        return cached

    def _prepare_all(self):
        """Kria audio hotu kedas, atu la hein bainhira jestura mosu."""
        for gesture in self.messages:
            if self.stop_event.is_set():
                return
            try:
                self._get_file(gesture)
            except Exception as e:
                print(f"Could not prepare audio (internet needed once): {e}")
                return

    def say(self, gesture):
        if self.mixer is None:
            return
        try:
            self.queue.put_nowait(gesture)
        except queue.Full:
            pass  # Barak liu ona iha fila, husik deit

    def _run(self):
        while not self.stop_event.is_set():
            try:
                gesture = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                self.mixer.music.load(str(self._get_file(gesture)))
                self.mixer.music.play()
                while self.mixer.music.get_busy() and not self.stop_event.is_set():
                    time.sleep(0.03)
                self.mixer.music.stop()
                self.mixer.music.unload()
            except Exception as e:
                print(f"Audio error (skip): {e}")

    def close(self):
        if self.mixer is None:
            return
        self.stop_event.set()
        self.thread.join(timeout=1)
        # Se gTTS sei hein internet, thread daemon hotu rasik ho programa
        if not self.thread.is_alive():
            self.mixer.quit()


# ---------------------------------------------------------------- Jestura
def distance(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def finger_ratios(world):
    """Limanfuan 4 loke ka taka? Sukat ho koordenada 3D.

    La depende ba liman karuk/loos, palma/kotuk, ka dook husi kamera.
    """
    return [distance(world[mcp + 3], world[0]) / max(distance(world[mcp + 1], world[0]), 1e-6)
            for mcp in FINGER_BASES]


def forward_offset(world, palm):
    """Tutun indikador no klaran dook hira husi planu palma (0 = liman belar)."""
    wrist = world[0]
    ax, ay, az = (world[5].x - wrist.x, world[5].y - wrist.y, world[5].z - wrist.z)
    bx, by, bz = (world[17].x - wrist.x, world[17].y - wrist.y, world[17].z - wrist.z)
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    length = max(math.sqrt(nx * nx + ny * ny + nz * nz), 1e-9)
    total = 0.0
    for tip in (world[8], world[12]):
        total += abs((tip.x - wrist.x) * nx + (tip.y - wrist.y) * ny + (tip.z - wrist.z) * nz)
    return total / (2 * length * palm)


def detect_single_hand_gesture(world, image):
    """Jestura ba liman ida. world = koordenada 3D, image = pozisaun iha imajen."""
    ratios = finger_ratios(world)
    up = [r > FINGER_UP_RATIO for r in ratios]
    down = [r < FINGER_DOWN_RATIO for r in ratios]
    thumb_out = (distance(world[4], world[17])
                 > THUMB_OUT_RATIO * distance(world[3], world[17]))

    # CHARLES - forma C: polegar, indikador no klaran kle'uk ba oin.
    # Anelar no ikun bele taka, ka kle'uk hamutuk ho sira seluk.
    palm = max(distance(world[0], world[9]), 1e-6)
    gap = distance(world[4], world[8]) / palm
    others_closed = down[2] and down[3]
    together = not down[2] and not down[3] and distance(world[8], world[20]) / palm < C_MAX_SPREAD
    if (thumb_out and not down[0] and not down[1] and (others_closed or together)
            and C_GAP_RANGE[0] < gap < C_GAP_RANGE[1]
            and forward_offset(world, palm) > C_MIN_FORWARD):
        return "C_SHAPE"

    # OLAA - limanfuan 5 nakloke
    if all(up) and thumb_out:
        return "FIVE_OPEN"

    # OBRIGADU - polegar deit mak hatudu ba leten (liman karuk ka loos)
    if all(down) and thumb_out:
        rise = image[2].y - image[4].y
        points_up = rise > 0 and rise > abs(image[4].x - image[2].x) * 0.6
        above_hand = image[4].y < min(image[i].y for i in (5, 6, 9, 10))
        return "THUMBS_UP" if points_up and above_hand else None

    # NIA NARAN / HAU - indikador deit mak sae, ho polegar ka lae
    if up[0] and all(down[1:]):
        return "NAMA_GESTURE" if thumb_out else "POINTING_SELF"

    return None


SINGLE_HAND_MESSAGES = {
    "FIVE_OPEN": "Olaa!",
    "NAMA_GESTURE": "nia Naran",
    "POINTING_SELF": "Hau",
    "C_SHAPE": "CHARLES",
    "THUMBS_UP": "Obrigadu",
}


def detect_gesture(hands, current=None):
    """hands = lista (world, image). current = jestura ne'ebe la'o hela."""
    found = []
    for world, image in hands:
        name = detect_single_hand_gesture(world, image)
        found.append((SINGLE_HAND_MESSAGES.get(name), world, image))

    if len(found) == 2:
        names = [f[0] for f in found]
        # ABSOLUTE CINEMA - liman rua nakloke
        if names == ["Olaa!", "Olaa!"]:
            return "Absolute Cinema!"
        # Liman ida nakloke, ida seluk besik atu nakloke: hein, keta dehan "Olaa!"
        if "Olaa!" in names and None in names:
            other = found[names.index(None)]
            if sum(r > FINGER_UP_RATIO for r in finger_ratios(other[1])) >= 3:
                return None

    candidates = [f for f in found if f[0]]
    if not candidates:
        return None
    # Liman rua ho jestura diferente: kontinua ida ne'ebe la'o hela,
    # se lae hili liman ne'ebe boot liu (besik liu kamera)
    for name, _, _ in candidates:
        if name == current:
            return name
    return max(candidates, key=lambda f: math.hypot(
        f[2][0].x - f[2][9].x, f[2][0].y - f[2][9].y))[0]


class GestureTracker:
    """Deside bainhira jestura estavel no bainhira tenke toka audio."""

    def __init__(self):
        self.current = None
        self.frames = 0
        self.lost = 0
        self.spoken = False
        self.last_spoken = {}

    def update(self, gesture, now):
        """Fo fila (jestura atu hatudu, True se tenke toka audio)."""
        if gesture is not None and gesture == self.current:
            self.frames += 1
            self.lost = 0
        else:
            self.lost += 1
            if self.current is None or self.lost > GESTURE_LOST_FRAMES:
                self.current = gesture
                self.frames = 1 if gesture else 0
                self.lost = 0
                self.spoken = False

        hold = HOLD_FRAMES_OVERRIDE.get(self.current, GESTURE_HOLD_FRAMES)
        if self.current is None or self.frames < hold:
            return None, False

        # Toka dala ida deit to'o jestura ne'e husik
        last = self.last_spoken.get(self.current)
        speak = not self.spoken and (last is None or now - last >= GESTURE_COOLDOWN)
        if speak:
            self.spoken = True
            self.last_spoken[self.current] = now
        return self.current, speak


# ---------------------------------------------------------------- Programa
def draw_hand(frame, points):
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, points[a], points[b], (255, 0, 0), 2)
    for point in points:
        cv2.circle(frame, point, 3, (0, 255, 0), -1)


def open_camera():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"Cannot open camera {CAMERA_INDEX}. Close other apps that use it, "
            "check camera permission, or change CAMERA_INDEX."
        )
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)
    return cap


def run(cap, landmarker, speaker):
    tracker = GestureTracker()
    failures = 0
    start = time.monotonic()
    last_ms = -1

    while True:
        ret, frame = cap.read()
        if not ret:
            failures += 1
            if failures >= MAX_CAMERA_FAILURES:
                raise RuntimeError("Camera stopped sending frames.")
            if cv2.waitKey(30) & 0xFF == 27:
                break
            continue
        failures = 0

        frame = cv2.flip(frame, 1)
        height, width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # MediaPipe ezije timestamp ne'ebe sae beibeik
        now = time.monotonic()
        last_ms = max(last_ms + 1, int((now - start) * 1000))
        result = landmarker.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last_ms)

        hands = []
        for world, marks in zip(result.hand_world_landmarks, result.hand_landmarks):
            # Uza pixel, atu x no y iha eskala hanesan
            points = [(int(p.x * width), int(p.y * height)) for p in marks]
            draw_hand(frame, points)
            hands.append((world, [PixelPoint(*p) for p in points]))

        gesture = detect_gesture(hands, tracker.current)
        shown, speak = tracker.update(gesture, now)

        if shown:
            text = gesture_messages[shown]
            cv2.putText(frame, f"Gesture: {shown}", (50, 50),
                        cv2.FONT_HERSHEY_COMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, text, (50, 100),
                        cv2.FONT_HERSHEY_COMPLEX, 1.2, (0, 215, 255), 3, cv2.LINE_AA)
            if speak:
                print(f"Detected: {shown} -> '{text}'")
                speaker.say(shown)

        cv2.imshow("Gesture Recognition", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC atu sai
            print("\nExiting...")
            break


class PixelPoint:
    __slots__ = ("x", "y")

    def __init__(self, x, y):
        self.x = x
        self.y = y


def main():
    cap = landmarker = speaker = None
    try:
        landmarker = vision.HandLandmarker.create_from_options(
            vision.HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_buffer=load_model()),
                running_mode=vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=0.7,
                min_hand_presence_confidence=0.7,
                min_tracking_confidence=0.7,
            ))
        cap = open_camera()
        speaker = Speaker(gesture_messages)

        print("=== Gesture Recognition Started ===")
        print("Gestures available:")
        for gesture, msg in gesture_messages.items():
            print(f"  {gesture}: {msg}")
        print("Press ESC to exit")
        print("=" * 35)

        run(cap, landmarker, speaker)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except RuntimeError as e:
        print(f"Error: {e}")
    finally:
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
        if speaker is not None:
            speaker.close()
        if landmarker is not None:
            landmarker.close()
        print("Program closed")


if __name__ == "__main__":
    main()
