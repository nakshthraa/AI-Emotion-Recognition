
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import cv2
from deepface import DeepFace
import csv
import threading
from datetime import datetime
from pathlib import Path

# ==========================================
#              AI EMOTION LAB
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

BG = "#15101f"
PANEL = "#21182e"
PURPLE = "#bd72ff"
WHITE = "#ffffff"
GREY = "#aaa2b5"
GREEN = "#63df9a"
RED = "#ff6b75"

EMOTIONS = [
    "happy", "sad", "angry", "fear",
    "surprise", "neutral", "disgust"
]

COLORS = {
    "happy": "#63df9a",
    "sad": "#ffa45c",
    "angry": "#ff646e",
    "fear": "#bd72ff",
    "surprise": "#42d9e8",
    "neutral": "#d1d1d1",
    "disgust": "#80c878"
}

# ==========================================
#              GLOBAL VARIABLES
# ==========================================

emotion_counts = {e: 0 for e in EMOTIONS}
detections = []
total_observations = 0

emotion_history = []
MAX_HISTORY = 30

# Session tracking
session_counts = {e: 0 for e in EMOTIONS}
session_start_time = None
session_active = False

stats_lock = threading.Lock()

analysis_running = False
camera_running = False
camera_opening = False

cap = None
frame_count = 0
session_id = 0


# ==========================================
#                 MAIN WINDOW
# ==========================================

root = tk.Tk()
root.title("AI Emotion Lab")
root.geometry("1200x680")
root.minsize(1050, 650)
root.configure(bg=BG)


# ==========================================
#              AI ANALYSIS
# ==========================================

def analyze_frame(frame):

    global analysis_running
    global detections
    global total_observations

    try:

        results = DeepFace.analyze(
            frame,
            actions=["emotion"],
            enforce_detection=False,
            detector_backend="opencv"
        )

        if isinstance(results, dict):
            results = [results]

        new_detections = []

        with stats_lock:

            for result in results:

                region = result.get("region", {})
                emotion_result = result.get("emotion", {})

                if region.get("w", 0) > 0 and region.get("h", 0) > 0:

                    emotion = result.get(
                        "dominant_emotion", "neutral"
                    )

                    confidence = emotion_result.get(emotion, 0)

                    new_detections.append({
                        "region": region,
                        "emotion": emotion,
                        "confidence": confidence
                    })

                    if emotion in emotion_counts:

                        emotion_counts[emotion] += 1
                        total_observations += 1

                        if session_active:
                            session_counts[emotion] += 1

            detections = new_detections

            emotion_history.append(
                emotion_counts.copy()
            )

            if len(emotion_history) > MAX_HISTORY:
                emotion_history.pop(0)

    except Exception as error:
        print("Analysis error:", error)

    finally:
        analysis_running = False


# ==========================================
#             SAVE CSV REPORT
# ==========================================

def save_report():

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    filename = REPORT_DIR / (
        f"emotion_report_{timestamp}.csv"
    )

    with stats_lock:
        counts = emotion_counts.copy()
        total = total_observations

    try:

        with open(
            filename,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Emotion",
                "Detection Count",
                "Percentage",
                "Total Observations",
                "Report Date"
            ])

            for emotion, count in counts.items():

                percentage = (
                    (count / total) * 100
                    if total > 0 else 0
                )

                writer.writerow([
                    emotion,
                    count,
                    f"{percentage:.1f}%",
                    total,
                    timestamp
                ])

        messagebox.showinfo(
            "Report Saved",
            f"CSV report saved successfully!\n\n{filename}"
        )

    except Exception as error:

        messagebox.showerror(
            "Save Error",
            str(error)
        )


# ==========================================
#             RESET STATISTICS
# ==========================================

def reset_statistics():

    global total_observations

    with stats_lock:

        for emotion in EMOTIONS:
            emotion_counts[emotion] = 0

        total_observations = 0
        emotion_history.clear()

    update_statistics()

    status_label.config(
        text="Statistics reset successfully",
        fg=GREEN
    )


# ==========================================
#          CAMERA OPENING THREAD
# ==========================================

def open_camera_worker(current_session):

    camera = None

    try:

        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

        if not camera.isOpened():

            camera.release()
            camera = cv2.VideoCapture(0)

        if camera.isOpened():

            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        root.after(
            0,
            lambda: finish_camera_open(
                camera,
                current_session
            )
        )

    except Exception as error:

        print("Camera opening error:", error)

        if camera is not None:
            camera.release()

        try:
            root.after(
                0,
                lambda: finish_camera_open(
                    None,
                    current_session
                )
            )
        except tk.TclError:
            pass


# ==========================================
#             START CAMERA
# ==========================================

def start_camera():

    global camera_opening
    global camera_running
    global frame_count
    global session_id

    if camera_running or camera_opening:
        return

    session_id += 1
    current_session = session_id

    frame_count = 0
    camera_opening = True
    camera_running = False

    status_label.config(
        text="Connecting to webcam...",
        fg=PURPLE
    )

    camera_label.config(
        image="",
        text="CONNECTING TO CAMERA...",
        fg=GREY
    )

    camera_label.image = None

    start_button.config(state="disabled")
    stop_button.config(state="normal")

    threading.Thread(
        target=open_camera_worker,
        args=(current_session,),
        daemon=True
    ).start()


# ==========================================
#          FINISH CAMERA OPENING
# ==========================================

def finish_camera_open(camera, current_session):

    global cap
    global camera_opening
    global camera_running
    global session_start_time
    global session_active

    if current_session != session_id or not camera_opening:

        if camera is not None:
            camera.release()

        return

    camera_opening = False

    if camera is None or not camera.isOpened():

        if camera is not None:
            camera.release()

        cap = None
        camera_running = False

        start_button.config(state="normal")
        stop_button.config(state="disabled")

        camera_label.config(
            image="",
            text="CAMERA NOT AVAILABLE",
            fg=RED
        )

        status_label.config(
            text="Could not connect to webcam",
            fg=RED
        )

        messagebox.showerror(
            "Camera Error",
            "Webcam not detected. Please check your camera."
        )

        return

    cap = camera
    camera_running = True

    # Start a fresh session
    with stats_lock:

        for emotion in EMOTIONS:
            session_counts[emotion] = 0

        session_start_time = datetime.now()
        session_active = True

    status_label.config(
        text="Camera running - AI detection active",
        fg=GREEN
    )

    update_camera(current_session)


# ==========================================
#             SESSION SUMMARY
# ==========================================

def show_session_summary(counts, start_time):

    summary_window = tk.Toplevel(root)

    summary_window.title("Session Summary")
    summary_window.geometry("520x570")
    summary_window.configure(bg=BG)
    summary_window.resizable(False, False)

    total = sum(counts.values())

    if start_time is not None:

        duration = int(
            (datetime.now() - start_time).total_seconds()
        )

    else:
        duration = 0

    minutes = duration // 60
    seconds = duration % 60

    tk.Label(
        summary_window,
        text="SESSION SUMMARY",
        font=("Segoe UI", 22, "bold"),
        fg=PURPLE,
        bg=BG
    ).pack(pady=(25, 5))

    tk.Label(
        summary_window,
        text="Your emotion detection session results",
        font=("Segoe UI", 10),
        fg=GREY,
        bg=BG
    ).pack(pady=(0, 20))

    info_panel = tk.Frame(
        summary_window,
        bg=PANEL
    )

    info_panel.pack(
        fill="x",
        padx=25,
        pady=10
    )

    tk.Label(
        info_panel,
        text="TOTAL OBSERVATIONS",
        font=("Segoe UI", 10, "bold"),
        fg=GREY,
        bg=PANEL
    ).pack(pady=(15, 0))

    tk.Label(
        info_panel,
        text=str(total),
        font=("Segoe UI", 28, "bold"),
        fg=WHITE,
        bg=PANEL
    ).pack(pady=(0, 10))

    tk.Label(
        info_panel,
        text=f"SESSION DURATION: {minutes} min {seconds} sec",
        font=("Segoe UI", 11, "bold"),
        fg=GREEN,
        bg=PANEL
    ).pack(pady=(0, 15))

    tk.Label(
        summary_window,
        text="EMOTION BREAKDOWN",
        font=("Segoe UI", 12, "bold"),
        fg=WHITE,
        bg=BG
    ).pack(anchor="w", padx=30, pady=(20, 10))

    for emotion in EMOTIONS:

        count = counts[emotion]

        percentage = (
            (count / total) * 100
            if total > 0 else 0
        )

        row = tk.Frame(
            summary_window,
            bg=BG
        )

        row.pack(
            fill="x",
            padx=30,
            pady=4
        )

        tk.Label(
            row,
            text=emotion.upper(),
            font=("Segoe UI", 9, "bold"),
            fg=COLORS[emotion],
            bg=BG,
            width=12,
            anchor="w"
        ).pack(side="left")

        tk.Label(
            row,
            text=f"{count} observations",
            font=("Segoe UI", 9),
            fg=WHITE,
            bg=BG,
            width=15,
            anchor="w"
        ).pack(side="left")

        tk.Label(
            row,
            text=f"{percentage:.1f}%",
            font=("Segoe UI", 9, "bold"),
            fg=WHITE,
            bg=BG
        ).pack(side="right")

    if total > 0:

        dominant = max(
            EMOTIONS,
            key=lambda e: counts[e]
        )

        dominant_text = dominant.upper()
        dominant_color = COLORS[dominant]

    else:

        dominant_text = "NO DATA"
        dominant_color = GREY

    tk.Label(
        summary_window,
        text="MOST DETECTED EMOTION",
        font=("Segoe UI", 10, "bold"),
        fg=GREY,
        bg=BG
    ).pack(pady=(18, 3))

    tk.Label(
        summary_window,
        text=dominant_text,
        font=("Segoe UI", 18, "bold"),
        fg=dominant_color,
        bg=BG
    ).pack()

    tk.Button(
        summary_window,
        text="CLOSE SUMMARY",
        command=summary_window.destroy,
        font=("Segoe UI", 10, "bold"),
        bg="#7542a5",
        fg=WHITE,
        activebackground="#7542a5",
        activeforeground=WHITE,
        relief="flat",
        padx=25,
        pady=10,
        cursor="hand2"
    ).pack(pady=20)


# ==========================================
#               STOP CAMERA
# ==========================================

def stop_camera(show_summary=True):

    global cap
    global camera_running
    global camera_opening
    global session_id
    global session_active

    was_running = camera_running

    camera_running = False
    camera_opening = False
    session_id += 1

    with stats_lock:

        session_active = False

        final_counts = session_counts.copy()
        final_start_time = session_start_time

    if cap is not None:

        cap.release()
        cap = None

    camera_label.config(
        image="",
        text="CAMERA STOPPED\n\nPress Start Detection to begin",
        fg=GREY
    )

    camera_label.image = None

    start_button.config(state="normal")
    stop_button.config(state="disabled")

    status_label.config(
        text="Camera stopped",
        fg=GREY
    )

    if show_summary and was_running:

        show_session_summary(
            final_counts,
            final_start_time
        )


# ==========================================
#              UPDATE CAMERA
# ==========================================

def update_camera(current_session):

    global frame_count
    global analysis_running

    if not camera_running:
        return

    if current_session != session_id:
        return

    if cap is None:
        return

    ret, frame = cap.read()

    if not ret:

        status_label.config(
            text="Camera reading failed",
            fg=RED
        )

        stop_camera()
        return

    frame = cv2.resize(frame, (700, 400))

    frame_count += 1

    # Run AI analysis every 10 frames
    if frame_count % 10 == 0 and not analysis_running:

        analysis_running = True

        threading.Thread(
            target=analyze_frame,
            args=(frame.copy(),),
            daemon=True
        ).start()

    # Get current detections safely
    with stats_lock:

        current_detections = [
            detection.copy()
            for detection in detections
        ]

    # Draw face boxes and emotion labels
    for detection in current_detections:

        region = detection["region"]

        x = region["x"]
        y = region["y"]
        w = region["w"]
        h = region["h"]

        emotion = detection["emotion"]
        confidence = detection["confidence"]

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            (210, 70, 255),
            2
        )

        label = f"{emotion.upper()} {confidence:.1f}%"

        label_y = max(25, y - 10)

        cv2.rectangle(
            frame,
            (x, max(0, y - 30)),
            (x + w, y),
            (210, 70, 255),
            -1
        )

        cv2.putText(
            frame,
            label,
            (x + 5, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2
        )

    # Convert image for Tkinter
    rgb_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    image = Image.fromarray(rgb_frame)
    photo = ImageTk.PhotoImage(image=image)

    camera_label.config(
        image=photo,
        text=""
    )

    camera_label.image = photo

    update_statistics()

    root.after(
        15,
        lambda: update_camera(current_session)
    )


# ==========================================
#           UPDATE STATISTICS
# ==========================================

def update_statistics():

    with stats_lock:

        counts = emotion_counts.copy()
        total = total_observations

    total_label.config(text=str(total))

    max_count = max(
        counts.values()
    ) if total else 1

    for emotion in EMOTIONS:

        count = counts[emotion]

        percentage = (
            (count / total) * 100
            if total > 0 else 0
        )

        count_labels[emotion].config(
            text=f"{count} ({percentage:.1f}%)"
        )

        bar = bars[emotion]
        bar.delete("all")

        bar_width = int(
            (count / max_count) * 100
        )

        bar.create_rectangle(
            0, 0, 100, 10,
            fill="#40344e",
            outline=""
        )

        if bar_width > 0:

            bar.create_rectangle(
                0, 0, bar_width, 10,
                fill=COLORS[emotion],
                outline=""
            )

    if total:

        most_detected = max(
            EMOTIONS,
            key=lambda e: counts[e]
        )

        most_label.config(
            text=most_detected.upper(),
            fg=COLORS[most_detected]
        )

    else:

        most_label.config(
            text="WAITING...",
            fg=PURPLE
        )


# ==========================================
#          EMOTION HISTORY GRAPH
# ==========================================

def show_history_graph():

    graph_window = tk.Toplevel(root)

    graph_window.title("Emotion History")
    graph_window.geometry("950x600")
    graph_window.configure(bg=BG)

    tk.Label(
        graph_window,
        text="EMOTION HISTORY",
        font=("Segoe UI", 20, "bold"),
        fg=PURPLE,
        bg=BG
    ).pack(pady=15)

    tk.Label(
        graph_window,
        text="Emotion detection counts over the last 30 updates",
        font=("Segoe UI", 10),
        fg=GREY,
        bg=BG
    ).pack()

    graph = tk.Canvas(
        graph_window,
        width=900,
        height=450,
        bg=PANEL,
        highlightthickness=0
    )

    graph.pack(padx=20, pady=20)

    def draw_graph():

        if not graph_window.winfo_exists():
            return

        graph.delete("all")

        with stats_lock:

            history = [
                item.copy()
                for item in emotion_history
            ]

        left = 65
        right = 850
        top = 35
        bottom = 365

        graph.create_line(
            left, top,
            left, bottom,
            fill=WHITE,
            width=2
        )

        graph.create_line(
            left, bottom,
            right, bottom,
            fill=WHITE,
            width=2
        )

        if len(history) < 2:

            graph.create_text(
                450, 200,
                text="Waiting for emotion data...",
                fill=GREY,
                font=("Segoe UI", 14)
            )

        else:

            maximum = max(
                max(item.values())
                for item in history
            )

            maximum = max(maximum, 1)

            for i in range(5):

                y = bottom - (
                    i / 4
                ) * (bottom - top)

                graph.create_line(
                    left, y,
                    right, y,
                    fill="#40344e"
                )

                graph.create_text(
                    35, y,
                    text=str(
                        int(maximum * i / 4)
                    ),
                    fill=GREY,
                    font=("Segoe UI", 9)
                )

            for emotion in EMOTIONS:

                points = []

                for index, item in enumerate(history):

                    x = left + (
                        index / (len(history) - 1)
                    ) * (right - left)

                    y = bottom - (
                        item[emotion] / maximum
                    ) * (bottom - top)

                    points.extend([x, y])

                if len(points) >= 4:

                    graph.create_line(
                        *points,
                        fill=COLORS[emotion],
                        width=3
                    )

            graph.create_text(
                450, 405,
                text="ANALYSIS UPDATES",
                fill=WHITE,
                font=("Segoe UI", 10)
            )

        legend_x = 80
        legend_y = 435

        for index, emotion in enumerate(EMOTIONS):

            x = legend_x + (
                index % 4
            ) * 205

            y = legend_y + (
                index // 4
            ) * 20

            graph.create_oval(
                x, y,
                x + 10, y + 10,
                fill=COLORS[emotion],
                outline=""
            )

            graph.create_text(
                x + 18,
                y + 5,
                text=emotion.upper(),
                fill=WHITE,
                anchor="w",
                font=("Segoe UI", 9)
            )

        graph_window.after(
            1000,
            draw_graph
        )

    draw_graph()


# ==========================================
#                 CLOSE APP
# ==========================================

def close_application():

    if messagebox.askyesno(
        "Exit AI Emotion Lab",
        "Are you sure you want to close the application?"
    ):

        stop_camera(show_summary=False)
        root.destroy()


# ==========================================
#                   HEADER
# ==========================================

header = tk.Frame(
    root,
    bg=BG
)

header.pack(
    fill="x",
    padx=25,
    pady=(20, 15)
)

tk.Label(
    header,
    text="AI EMOTION LAB",
    font=("Segoe UI", 24, "bold"),
    fg=PURPLE,
    bg=BG
).pack(side="left")

tk.Label(
    header,
    text="REAL-TIME EMOTION RECOGNITION",
    font=("Segoe UI", 10, "bold"),
    fg=GREY,
    bg=BG
).pack(side="right", pady=12)


# ==========================================
#                MAIN CONTENT
# ==========================================

content = tk.Frame(
    root,
    bg=BG
)

content.pack(
    fill="both",
    expand=True,
    padx=25,
    pady=(0, 85)
)


# ==========================================
#                CAMERA PANEL
# ==========================================

left_panel = tk.Frame(
    content,
    bg=PANEL
)

left_panel.pack(
    side="left",
    fill="both",
    expand=True,
    padx=(0, 15)
)

tk.Label(
    left_panel,
    text="LIVE CAMERA",
    font=("Segoe UI", 13, "bold"),
    fg=WHITE,
    bg=PANEL
).pack(
    anchor="w",
    padx=18,
    pady=15
)

camera_label = tk.Label(
    left_panel,
    text="CAMERA STOPPED\n\nPress Start Detection to begin",
    font=("Segoe UI", 14),
    fg=GREY,
    bg="#0e0b15",
    width=70,
    height=20
)

camera_label.pack(
    padx=15,
    pady=(0, 15),
    fill="both",
    expand=True
)


# ==========================================
#              ANALYTICS PANEL
# ==========================================

right_panel = tk.Frame(
    content,
    bg=PANEL,
    width=310
)

right_panel.pack(
    side="right",
    fill="y"
)

right_panel.pack_propagate(False)

tk.Label(
    right_panel,
    text="EMOTION ANALYTICS",
    font=("Segoe UI", 13, "bold"),
    fg=PURPLE,
    bg=PANEL
).pack(
    anchor="w",
    padx=18,
    pady=15
)

tk.Label(
    right_panel,
    text="TOTAL OBSERVATIONS",
    font=("Segoe UI", 9, "bold"),
    fg=GREY,
    bg=PANEL
).pack(
    anchor="w",
    padx=18
)

total_label = tk.Label(
    right_panel,
    text="0",
    font=("Segoe UI", 28, "bold"),
    fg=WHITE,
    bg=PANEL
)

total_label.pack(
    anchor="w",
    padx=18,
    pady=(0, 15)
)

tk.Label(
    right_panel,
    text="EMOTION DISTRIBUTION",
    font=("Segoe UI", 10, "bold"),
    fg=WHITE,
    bg=PANEL
).pack(
    anchor="w",
    padx=18,
    pady=(5, 12)
)

count_labels = {}
bars = {}

for emotion in EMOTIONS:

    row = tk.Frame(
        right_panel,
        bg=PANEL
    )

    row.pack(
        fill="x",
        padx=18,
        pady=5
    )

    tk.Label(
        row,
        text=emotion.upper(),
        font=("Segoe UI", 9, "bold"),
        fg=WHITE,
        bg=PANEL,
        width=8,
        anchor="w"
    ).pack(side="left")

    bar = tk.Canvas(
        row,
        width=100,
        height=10,
        bg=PANEL,
        highlightthickness=0
    )

    bar.pack(
        side="left",
        padx=4
    )

    bars[emotion] = bar

    count_label = tk.Label(
        row,
        text="0 (0.0%)",
        font=("Segoe UI", 8),
        fg=WHITE,
        bg=PANEL,
        width=10,
        anchor="e"
    )

    count_label.pack(side="right")

    count_labels[emotion] = count_label


tk.Label(
    right_panel,
    text="MOST DETECTED EMOTION",
    font=("Segoe UI", 9, "bold"),
    fg=GREY,
    bg=PANEL
).pack(
    anchor="w",
    padx=18,
    pady=(28, 5)
)

most_label = tk.Label(
    right_panel,
    text="WAITING...",
    font=("Segoe UI", 17, "bold"),
    fg=PURPLE,
    bg=PANEL
)

most_label.pack(
    anchor="w",
    padx=18
)


# ==========================================
#                   BUTTONS
# ==========================================

controls = tk.Frame(
    root,
    bg=BG
)

controls.place(
    relx=0.02,
    rely=0.88,
    relwidth=0.96,
    height=55
)


def make_button(
    parent,
    text,
    command,
    color,
    fg=WHITE
):

    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI", 10, "bold"),
        bg=color,
        fg=fg,
        activebackground=color,
        activeforeground=fg,
        relief="flat",
        bd=0,
        padx=18,
        pady=11,
        cursor="hand2"
    )


start_button = make_button(
    controls,
    "START DETECTION",
    start_camera,
    "#7542a5"
)

start_button.pack(
    side="left",
    padx=(0, 10)
)

stop_button = make_button(
    controls,
    "STOP CAMERA",
    stop_camera,
    "#a33d52"
)

stop_button.pack(
    side="left",
    padx=5
)

stop_button.config(
    state="disabled"
)

reset_button = make_button(
    controls,
    "RESET STATISTICS",
    reset_statistics,
    "#40344e"
)

reset_button.pack(
    side="left",
    padx=5
)

save_button = make_button(
    controls,
    "SAVE CSV REPORT",
    save_report,
    "#246e52"
)

save_button.pack(
    side="left",
    padx=5
)

graph_button = make_button(
    controls,
    "EMOTION HISTORY",
    show_history_graph,
    "#65418a"
)

graph_button.pack(
    side="left",
    padx=5
)


# ==========================================
#                 STATUS BAR
# ==========================================

status_label = tk.Label(
    root,
    text="Ready - Start detection to begin",
    font=("Segoe UI", 9),
    fg=GREY,
    bg=BG
)

status_label.place(
    relx=0.025,
    rely=0.96
)


# ==========================================
#                 START APP
# ==========================================

root.protocol(
    "WM_DELETE_WINDOW",
    close_application
)

update_statistics()

root.mainloop()
