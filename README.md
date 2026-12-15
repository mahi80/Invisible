# Invisible — Live Camera Effects for Windows

Turn a laptop webcam or Android phone camera into a live virtual camera with real-time disappearance and cinematic effects. The processed feed is exposed to meeting applications through OBS Virtual Camera.

> **Project status:** Initial project specification. Treat features below as planned until implementation and tests are present in the repository.

## Goals
- Use the built-in laptop webcam or an Android phone camera exposed to Windows as a webcam.
- Switch between camera sources while the app is running.
- Segment the person from the live frame.
- Trigger disappearance and reappearance without ending the meeting.
- Add smoke, particle, portal and digital-glitch effects.
- Publish processed video to Teams, Zoom, Google Meet and OBS through a virtual camera.

## Architecture

```mermaid
flowchart TD
 A[Laptop webcam] --> C[Camera capture and normalization]
 B[Android phone webcam] --> C
 C --> D[Person segmentation]
 D --> E[Foreground mask and edge refinement]
 C --> F[Clean background plate / replacement]
 E --> G[Compositor and effects engine]
 F --> G
 G --> H[OBS Virtual Camera output]
 H --> I[Teams / Zoom / Meet]
 J[Desktop UI and hotkeys] --> G
```

The application captures frames from the selected camera, estimates a person mask, composites the foreground over a clean background plate or replacement, applies an effect, and sends frames to a virtual camera.

## Technology choices
| Layer | Initial choice | Purpose |
|---|---|---|
| Language | Python 3.11 | Application and processing pipeline |
| Camera I/O | OpenCV | Read webcam frames |
| Person segmentation | MediaPipe Selfie Segmentation | Person/foreground mask |
| Image processing | OpenCV + NumPy | Mask refinement, compositing and effects |
| Virtual camera | OBS Virtual Camera + pyvirtualcam | Output to meeting apps |
| Desktop UI | Tkinter initially | Camera selection and effect controls |
| Optional acceleration | Supported NVIDIA/CUDA path, if validated | Reduce latency where supported |

The first version should have a reliable CPU path. A GPU is optional. An NVIDIA GPU does not automatically accelerate every dependency; benchmark the actual pipeline before adding CUDA-specific components.

## Camera sources
### Laptop webcam
Usually appears as a Windows camera device. OpenCV index 0 is a common default, but device ordering varies.

### Android phone
Expose the phone to Windows as a webcam using a compatible bridge such as Camo or DroidCam over USB or Wi-Fi. Confirm Windows can see the phone camera before launching this application. The phone then appears as another Windows camera device. Camera indexes vary; device-name discovery is a planned improvement.

## How disappearance works
A foreground mask alone cannot reconstruct pixels hidden behind a person. For a convincing effect with a stationary camera, capture a clean background plate while nobody is in frame.
1. Fix camera position and framing.
2. Step completely out of view.
3. Capture the empty-room image.
4. Return to frame.
5. During disappearance, composite the clean plate wherever the person mask is detected.

If the camera moves or lighting changes, the plate may no longer align. Background inpainting or live scene reconstruction can be evaluated as a later enhancement.

## Effects and keyboard controls
| Key | Action |
|---|---|
| F8 | Disappear |
| F9 | Reappear / normal |
| F10 | Smoke teleport, then disappear |
| F11 | Digital glitch |
| F12 | Normal camera |
| 1 / 2 | Select camera source 1 / 2 |

The initial prototype may only receive shortcuts while its window has focus. System-wide hotkeys are a later enhancement.

## Windows 11 build and setup
### Prerequisites
- Windows 11, 64-bit.
- Python 3.11, 64-bit.
- OBS Studio installed.
- Laptop webcam; Android phone is optional.
- Windows camera privacy permission enabled for desktop apps.

### Clone and prepare environment
```powershell
git clone https://github.com/mahi80/Invisible.git
cd Invisible
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

When requirements.txt is added, install dependencies with:
```powershell
pip install -r requirements.txt
```

Open OBS Studio and start OBS Virtual Camera. Launch the app using the run command added with the first runnable application entry point. In Teams, Zoom or Meet, select OBS Virtual Camera as the camera device.

> The virtual-camera output requires the OBS Virtual Camera device to be installed and running.

## Performance targets
Initial target: 720p at 30 FPS with a stable end-to-end pipeline. After profiling, optimize toward 1080p at 30 FPS. Measure capture, segmentation, compositing and virtual-camera output separately.

Track average and P95 frame-processing time, effective FPS, dropped frames, camera-switch latency, segmentation quality, CPU/GPU utilization and effect-trigger latency.

## Development roadmap
- [ ] Repository scaffold, dependency pins and reproducible Windows setup.
- [ ] Camera discovery and laptop/Android source selection.
- [ ] Live preview and stable frame capture.
- [ ] Person segmentation and mask refinement.
- [ ] Clean background plate capture and disappearance/reappearance.
- [ ] OBS Virtual Camera output.
- [ ] Smoke and glitch effects.
- [ ] Global hotkeys and desktop UI.
- [ ] Image/video background replacement.
- [ ] Portal and particle disintegration effects.
- [ ] Performance profiling and optional GPU acceleration.
- [ ] Windows executable and installer.

## Troubleshooting
**Camera cannot be opened:** Close other apps using it, check Windows Settings → Privacy & security → Camera, and verify access in the Windows Camera app.

**Android camera is missing:** Confirm the phone-webcam bridge is connected and visible to Windows. Try another camera index until device discovery is implemented.

**OBS Virtual Camera is missing:** Install OBS Studio and start its Virtual Camera before launching the app.

**Person removal looks wrong:** Re-capture the clean plate with nobody in view. Keep camera position and lighting consistent.

**Low frame rate:** Start at 720p/30 FPS and profile each stage before changing models or enabling acceleration.

## Privacy
Video should be processed locally by default. The application should not record, upload or transmit camera footage to a remote service. Any future recording or network feature must be explicit and opt-in.

## License
No license has been selected yet. Do not assume the project is licensed for redistribution or commercial reuse.