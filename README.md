\# AI Emotion Recognition System



A real-time facial emotion recognition application built using Python, OpenCV, DeepFace, and Tkinter. It uses a webcam to detect faces and estimate facial emotions, with live analytics and session reports.



\## Features



\- Real-time face detection using a webcam

\- Facial emotion recognition using DeepFace

\- Seven emotion categories:

&#x20; - Happy

&#x20; - Sad

&#x20; - Angry

&#x20; - Fear

&#x20; - Surprise

&#x20; - Neutral

&#x20; - Disgust

\- Live emotion counts and percentages

\- Emotion distribution visualization

\- Emotion history graph

\- Session summary with duration and emotion statistics

\- Export session reports as CSV

\- Reset statistics and restart detection



\## Technologies Used



\- Python

\- OpenCV

\- DeepFace

\- TensorFlow

\- Tkinter

\- Pillow

\- CSV

\- Threading



\## Screenshots



\### Main Dashboard

!\[Main Dashboard](screenshots/dashboard.png)



\### Emotion History

!\[Emotion History](screenshots/emotion-history.png)



\### Session Summary

!\[Session Summary](screenshots/session-summary.png)



\### CSV Report

!\[CSV Report](screenshots/csv-report.png)



\## Installation



Clone the repository:



```bash

git clone https://github.com/nakshthraa/AI-Emotion-Recognition.git

cd AI-Emotion-Recognition

```



Create a virtual environment:



```bash

python -m venv .venv

```



Activate it in Windows PowerShell:



```powershell

.\\.venv\\Scripts\\Activate.ps1

```



Install the required packages:



```bash

pip install opencv-python==4.11.0.86 deepface tensorflow pillow

```



\## Run the Application



```bash

python app.py

```



Alternatively, double-click `Run\_Project.bat` on Windows.



\## Note



Emotion predictions are model-generated estimates based on facial expressions. They should not be treated as definitive indicators of a person's actual feelings.



\## Author



Nakshathra M.J.



GitHub: \[nakshthraa](https://github.com/nakshthraa)

