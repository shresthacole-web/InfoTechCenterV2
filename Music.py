
import tkinter as tk
from tkinter import ttk
import math
import wave
import struct
import os
import tempfile
import winsound
import threading

# ==========================================
# LUXURY CAR INFOTAINMENT
# ORIGINAL MUSIC PLAYER
# ==========================================

BLACK = "#080808"
PANEL = "#141414"
PANEL2 = "#1D1D1D"
WHITE = "#FFFFFF"
SILVER = "#AAAAAA"
GRAY = "#666666"

SAMPLE_RATE = 22050
music_folder = os.path.join(
    tempfile.gettempdir(), "luxury_car_music"
)

os.makedirs(music_folder, exist_ok=True)

# ==========================================
# ORIGINAL MUSIC LIBRARY
# ==========================================

songs = [
    {
        "name": "Midnight Drive",
        "artist": "Motor Sound Studios",
        "genre": "Electronic / Ambient",
        "bpm": 90,
        "notes": [220, 261, 329, 392, 329, 261, 220, 196]
    },
    {
        "name": "Neon Skyline",
        "artist": "Motor Sound Studios",
        "genre": "Synthwave",
        "bpm": 110,
        "notes": [261, 329, 392, 523, 392, 329, 261, 196]
    },
    {
        "name": "Open Highway",
        "artist": "Motor Sound Studios",
        "genre": "Chill Electronic",
        "bpm": 100,
        "notes": [196, 247, 294, 370, 294, 247, 196, 220]
    },
    {
        "name": "After Hours",
        "artist": "Motor Sound Studios",
        "genre": "Ambient",
        "bpm": 80,
        "notes": [174, 220, 261, 349, 261, 220, 174, 196]
    }
]

# ==========================================
# ORIGINAL MUSIC GENERATOR
# ==========================================

def generate_music(song):

    filename = os.path.join(
        music_folder,
        song["name"].replace(" ", "_") + ".wav"
    )

    duration = 16
    bpm = song["bpm"]
    notes = song["notes"]

    beat_length = 60 / bpm
    total_samples = SAMPLE_RATE * duration

    audio = []

    for i in range(total_samples):

        t = i / SAMPLE_RATE
        beat = t / beat_length

        note_index = int(beat / 2) % len(notes)
        frequency = notes[note_index]

        # Main melody
        melody = (
            math.sin(2 * math.pi * frequency * t) * 0.22
            + math.sin(2 * math.pi * frequency * 2 * t) * 0.06
        )

        # Soft bass
        bass_frequency = frequency / 2

        bass = (
            math.sin(2 * math.pi * bass_frequency * t)
            * 0.18
        )

        # Electronic kick drum
        kick_position = t % beat_length

        kick = 0

        if kick_position < 0.15:
            kick = (
                math.sin(
                    2 * math.pi *
                    (70 - kick_position * 200) *
                    kick_position
                )
                * 0.25
                * (1 - kick_position / 0.15)
            )

        # Soft rhythm pulse
        pulse = 0

        if kick_position < 0.08:
            pulse = (
                math.sin(2 * math.pi * 900 * t)
                * 0.035
                * (1 - kick_position / 0.08)
            )

        # Combine sounds
        sample = melody + bass + kick + pulse

        # Smooth fade at the end of each generated track
        fade = min(
            1,
            (duration - t) / 1.0
        )

        sample *= fade

        sample = max(-1, min(1, sample))

        audio.append(
            int(sample * 32767)
        )

    with wave.open(filename, "w") as file:

        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)

        file.writeframes(
            struct.pack(
                "<" + "h" * len(audio),
                *audio
            )
        )

    return filename


# ==========================================
# CREATE MUSIC FILES
# ==========================================

music_files = {}

def create_music_library():

    status_label.config(
        text="GENERATING ORIGINAL MUSIC..."
    )

    def generate():

        for song in songs:
            music_files[song["name"]] = generate_music(song)

        root.after(0, finish_loading)

    threading.Thread(
        target=generate,
        daemon=True
    ).start()


def finish_loading():

    for song in songs:
        song_list.insert(tk.END, song["name"])

    status_label.config(
        text="MUSIC LIBRARY READY"
    )


# ==========================================
# MUSIC PLAYER FUNCTIONS
# ==========================================

current_song = None
playing = False
volume = 70


def play_song():

    global current_song, playing

    selection = song_list.curselection()

    if not selection and current_song is None:
        return

    if selection:
        current_song = songs[selection[0]]

    if current_song is None:
        return

    filename = music_files.get(current_song["name"])

    if filename:

        try:
            winsound.PlaySound(
                filename,
                winsound.SND_FILENAME |
                winsound.SND_ASYNC |
                winsound.SND_LOOP
            )

            playing = True

            update_song_information()

            status_label.config(
                text="NOW PLAYING"
            )

        except Exception as error:
            status_label.config(
                text=f"PLAYBACK ERROR: {error}"
            )


def pause_song():

    global playing

    winsound.PlaySound(
        None,
        winsound.SND_PURGE
    )

    playing = False

    status_label.config(
        text="PLAYBACK STOPPED"
    )


def stop_song():

    global playing, current_song

    winsound.PlaySound(
        None,
        winsound.SND_PURGE
    )

    playing = False
    current_song = None

    song_title.config(
        text="NO SONG SELECTED"
    )

    artist_label.config(text="Artist")
    genre_label.config(text="Genre")

    status_label.config(
        text="MUSIC STOPPED"
    )


def next_song():

    if not songs:
        return

    selection = song_list.curselection()

    index = selection[0] if selection else -1

    index = (index + 1) % len(songs)

    song_list.selection_clear(0, tk.END)
    song_list.selection_set(index)
    song_list.activate(index)

    play_song()


def previous_song():

    if not songs:
        return

    selection = song_list.curselection()

    index = selection[0] if selection else 0

    index = (index - 1) % len(songs)

    song_list.selection_clear(0, tk.END)
    song_list.selection_set(index)
    song_list.activate(index)

    play_song()


def update_song_information():

    if current_song is None:
        return

    song_title.config(
        text=current_song["name"]
    )

    artist_label.config(
        text=current_song["artist"]
    )

    genre_label.config(
        text=current_song["genre"]
    )


def change_volume(value):

    global volume

    volume = int(float(value))

    volume_label.config(
        text=f"{volume}%"
    )

    # Note: winsound does not provide individual
    # WAV playback volume control.


# ==========================================
# MAIN WINDOW
# ==========================================

root = tk.Tk()

root.title("Luxury Car Infotainment")
root.geometry("1200x750")
root.configure(bg=BLACK)

# ==========================================
# HEADER
# ==========================================

header = tk.Frame(
    root,
    bg=BLACK
)

header.pack(
    fill="x",
    padx=35,
    pady=20
)

tk.Label(
    header,
    text="◉ MOTOR SYSTEM",
    font=("Arial", 12, "bold"),
    fg=WHITE,
    bg=BLACK
).pack(anchor="w")

tk.Label(
    header,
    text="ORIGINAL MUSIC PLAYER",
    font=("Arial", 25, "bold"),
    fg=WHITE,
    bg=BLACK
).pack(anchor="w", pady=5)

# ==========================================
# MAIN CONTENT
# ==========================================

main = tk.Frame(
    root,
    bg=BLACK
)

main.pack(
    fill="both",
    expand=True,
    padx=35,
    pady=10
)

# ==========================================
# LEFT MUSIC LIBRARY
# ==========================================

left = tk.Frame(
    main,
    bg=PANEL,
    width=350
)

left.pack(
    side="left",
    fill="y",
    padx=(0, 20)
)

left.pack_propagate(False)

tk.Label(
    left,
    text="MUSIC LIBRARY",
    font=("Arial", 16, "bold"),
    fg=WHITE,
    bg=PANEL
).pack(
    anchor="w",
    padx=20,
    pady=20
)

tk.Label(
    left,
    text="ORIGINAL TRACKS",
    font=("Arial", 10, "bold"),
    fg=SILVER,
    bg=PANEL
).pack(
    anchor="w",
    padx=20,
    pady=10
)

song_list = tk.Listbox(
    left,
    bg=PANEL2,
    fg=WHITE,
    selectbackground="#444444",
    selectforeground=WHITE,
    font=("Arial", 12),
    relief="flat",
    highlightthickness=0
)

song_list.pack(
    fill="both",
    expand=True,
    padx=15,
    pady=10
)

# ==========================================
# RIGHT PLAYER PANEL
# ==========================================

right = tk.Frame(
    main,
    bg=BLACK
)

right.pack(
    side="left",
    fill="both",
    expand=True
)

tk.Label(
    right,
    text="NOW PLAYING",
    font=("Arial", 11, "bold"),
    fg=SILVER,
    bg=BLACK
).pack(
    anchor="w",
    pady=10
)

# Album artwork placeholder

artwork = tk.Frame(
    right,
    bg=PANEL,
    height=250
)

artwork.pack(
    fill="x",
    pady=10
)

artwork.pack_propagate(False)

tk.Label(
    artwork,
    text="◉",
    font=("Arial", 100),
    fg=WHITE,
    bg=PANEL
).pack(expand=True)

# Song information

song_title = tk.Label(
    right,
    text="NO SONG SELECTED",
    font=("Arial", 23, "bold"),
    fg=WHITE,
    bg=BLACK
)

song_title.pack(
    anchor="w",
    pady=(15, 5)
)

artist_label = tk.Label(
    right,
    text="Artist",
    font=("Arial", 12),
    fg=SILVER,
    bg=BLACK
)

artist_label.pack(anchor="w")

genre_label = tk.Label(
    right,
    text="Genre",
    font=("Arial", 10),
    fg=GRAY,
    bg=BLACK
)

genre_label.pack(anchor="w", pady=5)

# ==========================================
# PLAYBACK CONTROLS
# ==========================================

controls = tk.Frame(
    right,
    bg=BLACK
)

controls.pack(
    pady=25
)


def player_button(text, command, width=10):

    return tk.Button(
        controls,
        text=text,
        font=("Arial", 11, "bold"),
        bg=PANEL2,
        fg=WHITE,
        activebackground="#444444",
        activeforeground=WHITE,
        relief="flat",
        cursor="hand2",
        width=width,
        command=command
    )


player_button(
    "PREVIOUS",
    previous_song
).pack(side="left", padx=5, ipady=12)

player_button(
    "PLAY",
    play_song
).pack(side="left", padx=5, ipady=12)

player_button(
    "PAUSE",
    pause_song
).pack(side="left", padx=5, ipady=12)

player_button(
    "NEXT",
    next_song
).pack(side="left", padx=5, ipady=12)

player_button(
    "STOP",
    stop_song
).pack(side="left", padx=5, ipady=12)

# ==========================================
# VOLUME
# ==========================================

volume_frame = tk.Frame(
    right,
    bg=BLACK
)

volume_frame.pack(
    fill="x",
    pady=15
)

tk.Label(
    volume_frame,
    text="VOLUME",
    font=("Arial", 10, "bold"),
    fg=SILVER,
    bg=BLACK
).pack(side="left")

volume_slider = tk.Scale(
    volume_frame,
    from_=0,
    to=100,
    orient="horizontal",
    bg=BLACK,
    fg=WHITE,
    troughcolor=PANEL2,
    highlightthickness=0,
    command=change_volume
)

volume_slider.set(70)

volume_slider.pack(
    side="left",
    fill="x",
    expand=True,
    padx=20
)

volume_label = tk.Label(
    volume_frame,
    text="70%",
    fg=WHITE,
    bg=BLACK
)

volume_label.pack(side="right")

# ==========================================
# STATUS
# ==========================================

status_label = tk.Label(
    root,
    text="PREPARING MUSIC LIBRARY...",
    font=("Arial", 10, "bold"),
    fg=SILVER,
    bg=BLACK
)

status_label.pack(pady=10)

tk.Label(
    root,
    text="LUXURY INFOTAINMENT • ORIGINAL MUSIC",
    font=("Arial", 9),
    fg=GRAY,
    bg=BLACK
).pack(pady=10)

# ==========================================
# START MUSIC GENERATION
# ==========================================

create_music_library()

root.mainloop()
