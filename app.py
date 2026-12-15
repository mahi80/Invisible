import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import cv2
import mediapipe as mp
import numpy as np
import pyvirtualcam

WIDTH, HEIGHT, FPS = 1280, 720, 30


class CameraEngine:
    def __init__(self):
        self.cap = None
        self.virtual = None
        self.running = False
        self.camera_index = 0
        self.mode = "normal"
        self.plate = None
        self.lock = threading.Lock()
        self.segmenter = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)

    def start(self):
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap.release()
            self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera index {self.camera_index}")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, FPS)
        self.virtual = pyvirtualcam.Camera(
            width=WIDTH, height=HEIGHT, fps=FPS,
            fmt=pyvirtualcam.PixelFormat.BGR, backend="obs"
        )
        self.running = True
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while self.running:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            frame = cv2.resize(frame, (WIDTH, HEIGHT))
            with self.lock:
                mode = self.mode
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = self.segmenter.process(rgb)
            mask = cv2.GaussianBlur(result.segmentation_mask, (0, 0), 5)
            mask = np.clip((mask - 0.12) / 0.72, 0, 1)[..., None]

            if mode == "hidden":
                if self.plate is not None:
                    frame = (frame * mask + self.plate * (1 - mask)).astype(np.uint8)
                else:
                    # No clean plate: blurred-frame fallback, not true background reconstruction.
                    blurred = cv2.GaussianBlur(frame, (0, 0), 24)
                    frame = (frame * mask + blurred * (1 - mask)).astype(np.uint8)
            elif mode == "glitch":
                shifted = np.roll(frame, 14, axis=1)
                frame[::16] = np.clip(shifted[::16].astype(np.int16) + 25, 0, 255).astype(np.uint8)

            self.virtual.send(frame)
            self.virtual.sleep_until_next_frame()

    def set_mode(self, mode):
        with self.lock:
            self.mode = mode

    def capture_plate(self):
        if self.cap is None:
            raise RuntimeError("Start the camera first.")
        # Capture several frames after the user has stepped out of view.
        samples = []
        for _ in range(8):
            ok, frame = self.cap.read()
            if ok:
                samples.append(cv2.resize(frame, (WIDTH, HEIGHT)))
            time.sleep(0.08)
        if not samples:
            raise RuntimeError("Could not capture background plate.")
        self.plate = np.median(np.stack(samples), axis=0).astype(np.uint8)

    def switch(self, index):
        new_cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not new_cap.isOpened():
            new_cap.release()
            new_cap = cv2.VideoCapture(index)
        if not new_cap.isOpened():
            raise RuntimeError(f"Cannot open camera index {index}")
        new_cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
        new_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
        old = self.cap
        self.cap = new_cap
        self.camera_index = index
        if old:
            old.release()

    def stop(self):
        self.running = False
        time.sleep(0.2)
        if self.cap:
            self.cap.release()
            self.cap = None
        if self.virtual:
            self.virtual.close()
            self.virtual = None


class UI:
    def __init__(self, root):
        self.root = root
        self.engine = CameraEngine()
        self.started = False
        root.title("Invisible — Live Camera Effects")
        root.geometry("480x330")
        box = ttk.Frame(root, padding=18)
        box.pack(fill="both", expand=True)
        ttk.Label(box, text="INVISIBLE", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        self.status = tk.StringVar(value="Stopped")
        ttk.Label(box, textvariable=self.status).pack(anchor="w", pady=8)

        row = ttk.Frame(box); row.pack(anchor="w", pady=5)
        ttk.Button(row, text="Start", command=self.start).pack(side="left", padx=3)
        ttk.Button(row, text="Stop", command=self.stop).pack(side="left", padx=3)
        ttk.Button(row, text="Laptop camera (0)", command=lambda: self.switch(0)).pack(side="left", padx=3)
        ttk.Button(row, text="Phone / camera 2 (1)", command=lambda: self.switch(1)).pack(side="left", padx=3)

        ttk.Button(box, text="Capture clean background (step out first)", command=self.plate).pack(anchor="w", pady=8)
        effects = ttk.Frame(box); effects.pack(anchor="w")
        for label, mode in [("Normal · F12", "normal"), ("Disappear · F8", "hidden"), ("Glitch · F11", "glitch")]:
            ttk.Button(effects, text=label, command=lambda m=mode: self.mode(m)).pack(side="left", padx=3)
        ttk.Label(box, text="Select OBS Virtual Camera in Teams / Zoom. Camera shortcuts work when this window is focused.",
                  wraplength=430).pack(anchor="w", pady=14)
        root.bind("<F8>", lambda e: self.mode("hidden"))
        root.bind("<F9>", lambda e: self.mode("normal"))
        root.bind("<F11>", lambda e: self.mode("glitch"))
        root.bind("<F12>", lambda e: self.mode("normal"))
        root.protocol("WM_DELETE_WINDOW", self.close)

    def start(self):
        if self.started: return
        try:
            self.engine.start()
            self.started = True
            self.status.set("Running — OBS Virtual Camera")
        except Exception as e:
            messagebox.showerror("Start failed", str(e))

    def stop(self):
        self.engine.stop()
        self.started = False
        self.status.set("Stopped")

    def switch(self, index):
        try:
            if self.started: self.engine.switch(index)
            else: self.engine.camera_index = index
            self.status.set(f"Camera {index} selected")
        except Exception as e:
            messagebox.showerror("Camera switch failed", str(e))

    def plate(self):
        try:
            self.engine.capture_plate()
            self.status.set("Clean background captured")
        except Exception as e:
            messagebox.showerror("Background capture failed", str(e))

    def mode(self, mode):
        self.engine.set_mode(mode)
        self.status.set(f"Effect: {mode}")

    def close(self):
        self.stop()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    UI(window)
    window.mainloop()
