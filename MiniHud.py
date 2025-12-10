import sys
import time
import spotipy
import os
from mediapipe.tasks.metadata.schema_py_generated import ReducerOptionsT
from spotipy.oauth2 import SpotifyOAuth
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPoint

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise RuntimeError("Spotify API credentials not set in environment variables")

REDIRECT_URI = 'http://127.0.0.1:8000/callback'
SCOPE = "user-read-playback-state user-modify-playback-state"


# Backend things aka The Engine
class SpotifyWorker(QThread):
    track_update = pyqtSignal(str, str)
    def __init__(self):
        super().__init__()
        self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=CLIENT_ID,client_secret=CLIENT_SECRET,redirect_uri=REDIRECT_URI,scope=SCOPE))
    def run(self):
        while True:
            try:
                current = self.sp.current_playback()
                print(f"DEBUG DATA {current}")

                if current is not None and current['is_playing']:
                    track_name = current['item']['name']
                    artists = ", ".join([artists['name'] for artists in current['item']['artists']])
                    self.track_update.emit(track_name, artists)
                else:
                    self.track_update.emit("Paused", "Spotify")
            except Exception as e:
                print(f"API Error: {e}")

            time.sleep(1.5)
    def next_track(self):
        try:
            self.sp.next_track()
        except Exception as e:
            print(f"Stupid: {e}")
    def previous_track(self):
        try:
            self.sp.previous_track()
        except Exception as e:
            print(f"Stupid: {e}")
    def toggle_play(self):
        try:
            state = self.sp.current_playback()
            if state and state['is_playing']:
                self.sp.pause_playback()
            else:
                self.sp.start_playback()
        except Exception as e:
            print(f"Stupid: {e}")


# Frontend things aka The Hud
class MiniHUD(QWidget):
    def __init__(self):
        super().__init__()
        self.play_btn = None
        self.next_btn = None
        self.prev_btn = None
        self.close_btn = None
        self.max_btn = None
        self.min_btn = None
        self.oldPos = None
        self.artist_label = None
        self.title_label = None

        # start the backend workers
        self.worker = SpotifyWorker()
        self.initUI()
        self.worker.track_update.connect(self.update_display)
        self.worker.start()

    # User Interface
    def initUI(self):
        # window setup
        self.setWindowTitle("Spotify Mini HUD")
        self.setGeometry(100, 100, 300, 100) # x y width height

        # the HUD look
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # layout and widgets
        layout = QVBoxLayout()

        # song title
        self.title_label = QLabel("Waiting for Spotify...")
        self.title_label.setStyleSheet("color: white; font-size: 16px; font-weight: bold;")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # singer name
        self.artist_label = QLabel("")
        self.artist_label.setStyleSheet("color: #1DB954; font-size: 12px;")  # Spotify Green
        self.artist_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # background box style
        self.setStyleSheet("""
                    QWidget {
                        background-color: rgba(0, 0, 0, 180); 
                        border-radius: 10px;
                    }
                """)
        
        
        # min, max, and close buttons
        btn_layout = QHBoxLayout()
        self.min_btn = QPushButton("-")
        self.max_btn = QPushButton("▢")
        self.close_btn = QPushButton("x")

        self.min_btn.clicked.connect(self.showMinimized)
        self.max_btn.clicked.connect(self.toggle_max_restore)
        self.close_btn.clicked.connect(self.close)

        self.min_btn.setFixedSize(24,24)
        self.max_btn.setFixedSize(24,24)
        self.close_btn.setFixedSize(24,24)

        # adding the skip, prev, and pause/resume buttons
        self.prev_btn = QPushButton("⏮")
        self.play_btn = QPushButton("⏯")
        self.next_btn = QPushButton("⏭")

        self.prev_btn.clicked.connect(self.worker.previous_track)
        self.play_btn.clicked.connect(self.worker.toggle_play)
        self.next_btn.clicked.connect(self.worker.next_track)


        btn_layout.addWidget(self.min_btn)
        btn_layout.addWidget(self.max_btn)
        btn_layout.addWidget(self.close_btn)

        btn_layout.addWidget(self.prev_btn)
        btn_layout.addWidget(self.play_btn)
        btn_layout.addWidget(self.next_btn)
        layout.addLayout(btn_layout)

        layout.addWidget(self.title_label)
        layout.addWidget(self.artist_label)
        self.setLayout(layout)

            # Enable dragging the window (since we removed the title bar)
        self.oldPos = self.pos()
    def update_display(self, title, artist):
        self.title_label.setText(title)
        self.artist_label.setText(artist)

            # --- DRAG & DROP LOGIC ---
    def mousePressEvent(self, event):
        self.oldPos = event.globalPosition().toPoint()
    def mouseMoveEvent(self, event):
        delta = QPoint(event.globalPosition().toPoint() - self.oldPos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPosition().toPoint()


        # --- MAIN EXECUTION ---
    def toggle_max_restore(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()




if __name__ == '__main__':
    app = QApplication(sys.argv)
    hud = MiniHUD()
    hud.show()
    sys.exit(app.exec())
