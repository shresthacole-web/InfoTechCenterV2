import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import math


import json
import threading
import urllib.parse
import urllib.request


# =====================================
# CAR INFOTAINMENT SYSTEM
# =====================================

root = tk.Tk()
root.title("Luxury Car Infotainment")

root.attributes("-fullscreen", True)
root.configure(bg="#080808")

# Color palette
BLACK = "#080808"
PANEL = "#141414"
PANEL2 = "#1D1D1D"
WHITE = "#FFFFFF"
SILVER = "#AAAAAA"
GRAY = "#666666"
DARK_GRAY = "#303030"
YELLOW = "#FFD700"

current_screen = "startup"
selected_song_label = None
selected_song = None


content_frame = None



# =====================================
# HELPER FUNCTIONS
# =====================================

def clear_screen():
    for widget in root.winfo_children():
        widget.destroy()


def make_label(parent, text, size, color=WHITE,
               weight="normal"):
    return tk.Label(
        parent,
        text=text,
        font=("Arial", size, weight),
        fg=color,
        bg=BLACK
    )


def make_button(parent, text, command, width=20):
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Arial", 14, "bold"),
        fg=WHITE,
        bg=PANEL2,
        activebackground="#444444",
        activeforeground=WHITE,
        bd=0,
        relief="flat",
        width=width,
        height=2,
        cursor="hand2"
    )


# =====================================
# TOP NAVIGATION BAR
# =====================================

def create_header():

    header = tk.Frame(root, bg=BLACK)
    header.pack(fill="x", padx=45, pady=20)

    tk.Label(
        header,
        text="◉  MOTOR SYSTEM",
        font=("Arial", 15, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(side="left")

    tk.Label(
        header,
        text="PERSONAL INFOTAINMENT",
        font=("Arial", 10),
        fg=GRAY,
        bg=BLACK
    ).pack(side="right")

    line = tk.Frame(root, bg=DARK_GRAY, height=1)
    line.pack(fill="x", padx=45)



def build_app_shell(active_tab):
    """Build the persistent left-tab layout used by every main screen."""
    global content_frame

    clear_screen()
    root.configure(bg=BLACK)
    create_header()

    body = tk.Frame(root, bg=BLACK)
    body.pack(fill="both", expand=True)

    sidebar = tk.Frame(body, bg="#101010", width=205)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    tk.Label(
        sidebar,
        text="CONTROL CENTER",
        font=("Arial", 9, "bold"),
        fg=GRAY,
        bg="#101010"
    ).pack(anchor="w", padx=20, pady=(25, 18))

    tabs = [
        ("⌂", "HOME", welcome_screen, "Home"),
        ("♫", "MUSIC", music_screen, "Music"),
        ("⛽", "GAS", show_gas_stations, "Gas"),
        ("⌖", "NAVIGATION", navigation_screen, "Navigation"),
        ("☀", "WEATHER", weather_screen, "Weather"),
        ("⚙", "SETTINGS", settings_screen, "Settings"),
    ]

    for symbol, label, command, tab_name in tabs:
        selected = tab_name == active_tab
        button = tk.Button(
            sidebar,
            text=f"{symbol}   {label}",
            command=command,
            font=("Arial", 11, "bold"),
            fg=WHITE if selected else SILVER,
            bg="#292929" if selected else "#101010",
            activebackground="#333333",
            activeforeground=WHITE,
            anchor="w",
            padx=18,
            pady=15,
            bd=0,
            relief="flat",
            cursor="hand2"
        )
        button.pack(fill="x", padx=10, pady=3)

    tk.Frame(sidebar, bg=DARK_GRAY, height=1).pack(
        fill="x", padx=18, pady=(18, 12)
    )
    tk.Label(
        sidebar,
        text="LUXURY INFOTAINMENT\nVERSION 1.0",
        font=("Arial", 8),
        fg=GRAY,
        bg="#101010",
        justify="left"
    ).pack(side="bottom", anchor="w", padx=20, pady=20)

    content_frame = tk.Frame(body, bg=BLACK)
    content_frame.pack(side="left", fill="both", expand=True)
    return content_frame



# =====================================
# STARTUP ANIMATION
# =====================================

def startup_screen():

    global current_screen
    current_screen = "startup"

    clear_screen()
    root.configure(bg=BLACK)

    create_header()

    center = tk.Frame(root, bg=BLACK)
    center.place(relx=0.5, rely=0.5, anchor="center")

    logo = tk.Label(
        center,
        text="◉",
        font=("Arial", 75),
        fg=WHITE,
        bg=BLACK
    )
    logo.pack()

    title = tk.Label(
        center,
        text="INITIALIZING SYSTEM",
        font=("Arial", 20, "bold"),
        fg=WHITE,
        bg=BLACK
    )
    title.pack(pady=15)

    status = tk.Label(
        center,
        text="PLEASE WAIT",
        font=("Arial", 10),
        fg=GRAY,
        bg=BLACK
    )
    status.pack(pady=5)

    bar_bg = tk.Frame(
        center,
        bg=DARK_GRAY,
        width=350,
        height=4
    )
    bar_bg.pack(pady=25)

    bar = tk.Frame(
        bar_bg,
        bg=WHITE,
        width=0,
        height=4
    )
    bar.place(x=0, y=0)

    # Seatbelt reminder
    seatbelt_reminder = tk.Label(
        center,
        text="PUT YOUR SEATBELT ON",
        font=("Arial", 13, "bold"),
        fg=YELLOW,
        bg=BLACK
    )
    seatbelt_reminder.pack(pady=15)

    progress = 0

    def animate():

        nonlocal progress

        progress += 1
        bar.config(width=int(progress * 3.5))

        if progress < 100:
            root.after(25, animate)
        else:
            welcome_screen()

    # 100 steps × 25 ms = approximately 2.5 seconds.
    root.after(0, animate)


# =====================================


# NEARBY GAS STATION LOOKUP
# Uses OpenStreetMap data. Station prices appear only when a station
# has a clearly marked USD-per-gallon price; missing prices are not guessed.
# =====================================

def haversine_miles(lat1, lon1, lat2, lon2):
    earth_radius_miles = 3958.8
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = (math.sin(dlat / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2)
    return 2 * earth_radius_miles * math.asin(math.sqrt(a))


def fetch_json(url, headers=None, timeout=20):
    request = urllib.request.Request(
        url,
        headers=headers or {"User-Agent": "LuxuryCarInfotainment/1.0"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


GAS_STATION_SEARCH_LOCATION = "Richland, Michigan, USA"


def find_gas_stations(location_text=GAS_STATION_SEARCH_LOCATION):
    # The search location is fixed to Richland, Michigan.
    geocode_url = (
        "https://nominatim.openstreetmap.org/search?"
        + urllib.parse.urlencode({"q": location_text, "format": "json", "limit": 1})
    )
    places = fetch_json(geocode_url)
    if not places:
        raise ValueError("I couldn't find that city or ZIP code. Try another location.")

    latitude = float(places[0]["lat"])
    longitude = float(places[0]["lon"])

    # Search OpenStreetMap for fuel stations within 20 km.
    overpass_query = (
        f'[out:json][timeout:25];'
        f'nwr["amenity"="fuel"](around:20000,{latitude},{longitude});'
        f'out center tags;'
    )
    overpass_url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(overpass_query)
    result = fetch_json(overpass_url, timeout=35)

    stations = []
    for element in result.get("elements", []):
        tags = element.get("tags", {})
        lat = element.get("lat")
        lon = element.get("lon")
        if lat is None or lon is None:
            center = element.get("center", {})
            lat = center.get("lat")
            lon = center.get("lon")
        if lat is None or lon is None:
            continue

        distance = haversine_miles(latitude, longitude, float(lat), float(lon))
        name = tags.get("name") or tags.get("brand") or "Unnamed gas station"

        # Only show a price when the map explicitly identifies USD per gallon.
        # OpenStreetMap price coverage is incomplete, so never invent a price.
        price_text = "Price not listed"
        price_value = tags.get("fuel:octane_87:price") or tags.get("fuel:regular:price")
        price_currency = (tags.get("fuel:octane_87:price:currency")
                          or tags.get("currency"))
        price_unit = (tags.get("fuel:octane_87:price:unit")
                      or tags.get("fuel:regular:price:unit")
                      or tags.get("price:unit"))
        if price_value:
            cleaned = str(price_value).replace("$", "").replace(",", "").strip()
            try:
                amount = float(cleaned)
                is_usd = "$" in str(price_value) or str(price_currency).upper() in ("USD", "US$")
                is_gallon = "gal" in str(price_unit).lower() or "gallon" in str(price_unit).lower()
                if is_usd and is_gallon:
                    price_text = f"${amount:.2f}/gal"
            except ValueError:
                pass

        stations.append({"name": name, "distance": distance, "price": price_text})

    stations.sort(key=lambda station: station["distance"])
    return stations[:3]


def show_gas_stations():
    """Show gas-station results in the main content area."""
    global current_screen
    current_screen = "gas_stations"
    build_app_shell("Gas")

    tk.Label(
        content_frame,
        text="NEARBY GAS STATIONS",
        font=("Arial", 25, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(pady=(30, 5))

    tk.Label(
        content_frame,
        text="SEARCH AREA: RICHLAND, MICHIGAN",
        font=("Arial", 10, "bold"),
        fg=SILVER,
        bg=BLACK
    ).pack(pady=(0, 12))

    status = tk.Label(
        content_frame,
        text="SEARCHING FOR GAS STATIONS...",
        font=("Arial", 11),
        fg=YELLOW,
        bg=BLACK
    )
    status.pack(pady=10)

    results_frame = tk.Frame(content_frame, bg=BLACK)
    results_frame.pack(fill="both", expand=True, padx=35, pady=8)

    def display_results(stations):
        if current_screen != "gas_stations" or not status.winfo_exists():
            return

        for child in results_frame.winfo_children():
            child.destroy()

        if not stations:
            status.config(text="NO GAS STATIONS FOUND NEAR RICHLAND", fg=SILVER)
            return

        status.config(text=f"CLOSEST {len(stations)} GAS STATIONS TO RICHLAND", fg=WHITE)

        for index, station in enumerate(stations, start=1):
            card = tk.Frame(results_frame, bg=PANEL, padx=16, pady=12)
            card.pack(fill="x", pady=6)

            top = tk.Frame(card, bg=PANEL)
            top.pack(fill="x")

            tk.Label(
                top,
                text=f"{index:02d}  {station['name']}",
                font=("Arial", 12, "bold"),
                fg=WHITE,
                bg=PANEL,
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            tk.Label(
                top,
                text=f"{station['distance']:.1f} miles",
                font=("Arial", 11, "bold"),
                fg=YELLOW,
                bg=PANEL
            ).pack(side="right")

            tk.Label(
                card,
                text=f"Regular gas: {station['price']}",
                font=("Arial", 10),
                fg=SILVER,
                bg=PANEL,
                anchor="w"
            ).pack(fill="x", pady=(6, 0))

    def worker():
        try:
            stations = find_gas_stations()
            root.after(0, lambda: display_results(stations))
        except Exception as error:
            message = str(error)

            def show_error():
                if current_screen == "gas_stations" and status.winfo_exists():
                    status.config(text=f"LOOKUP FAILED: {message}", fg=YELLOW)

            root.after(0, show_error)

    threading.Thread(target=worker, daemon=True).start()

    tk.Label(
        content_frame,
        text=("Distances are straight-line estimates. Prices are shown only "
              "when verified USD-per-gallon price data is available."),
        font=("Arial", 8),
        fg=GRAY,
        bg=BLACK,
        wraplength=700,
        justify="center"
    ).pack(pady=(4, 15))


# =====================================

# WELCOME SCREEN
# =====================================

def welcome_screen():
    global current_screen
    current_screen = "home"
    build_app_shell("Home")

    main = tk.Frame(content_frame, bg=BLACK)
    main.place(relx=0.5, rely=0.46, anchor="center")

    tk.Label(
        main, text="WELCOME ABOARD", font=("Arial", 38, "bold"),
        fg=WHITE, bg=BLACK
    ).pack(pady=12)

    tk.Label(
        main, text="YOUR JOURNEY BEGINS HERE", font=("Arial", 11),
        fg=SILVER, bg=BLACK
    ).pack(pady=5)

    tk.Frame(main, bg=GRAY, width=100, height=1).pack(pady=20)

    clock = tk.Label(
        main, text="", font=("Arial", 42, "bold"), fg=WHITE, bg=BLACK
    )
    clock.pack(pady=5)

    date = tk.Label(
        main, text="", font=("Arial", 13), fg=SILVER, bg=BLACK
    )
    date.pack(pady=5)

    # Demo gauge only; it is not connected to a real vehicle fuel sensor.
    fuel_level = 68
    fuel_panel = tk.Frame(main, bg=PANEL, width=340, height=100)
    fuel_panel.pack(pady=(16, 4))
    fuel_panel.pack_propagate(False)

    fuel_top = tk.Frame(fuel_panel, bg=PANEL)
    fuel_top.pack(fill="x", padx=14, pady=(10, 5))
    tk.Label(
        fuel_top, text="⛽  FUEL LEVEL", font=("Arial", 10, "bold"),
        fg=WHITE, bg=PANEL
    ).pack(side="left")
    tk.Label(
        fuel_top, text=f"{fuel_level}%", font=("Arial", 11, "bold"),
        fg=WHITE, bg=PANEL
    ).pack(side="right")

    fuel_bar = tk.Canvas(
        fuel_panel, width=310, height=12, bg=DARK_GRAY,
        highlightthickness=0
    )
    fuel_bar.pack(padx=14, pady=(2, 8))
    fuel_bar.create_rectangle(
        0, 0, 310 * max(0, min(fuel_level, 100)) / 100, 12,
        fill=YELLOW if fuel_level <= 20 else WHITE, outline=""
    )

    def update_time():
        if current_screen != "home" or not clock.winfo_exists():
            return
        now = datetime.now()
        clock.config(text=now.strftime("%I:%M:%S %p"))
        date.config(text=now.strftime("%A, %B %d, %Y"))
        root.after(1000, update_time)

    update_time()

    footer = tk.Frame(content_frame, bg=BLACK)
    footer.pack(side="bottom", fill="x", padx=35, pady=18)
    tk.Frame(footer, bg=DARK_GRAY, height=1).pack(fill="x", pady=10)
    tk.Label(
        footer, text="LUXURY INFOTAINMENT  •  VERSION 1.0",
        font=("Arial", 9), fg=GRAY, bg=BLACK
    ).pack(side="left")
    tk.Label(
        footer, text="DESIGNED FOR THE JOURNEY",
        font=("Arial", 9), fg=GRAY, bg=BLACK
    ).pack(side="right")


# =====================================
# MUSIC MENU
# =====================================

def music_screen():
    global current_screen, selected_song_label
    current_screen = "music"
    build_app_shell("Music")

    tk.Label(
        content_frame, text="MUSIC LIBRARY", font=("Arial", 34, "bold"),
        fg=WHITE, bg=BLACK
    ).pack(pady=(35, 5))

    tk.Label(
        content_frame, text="CHOOSE YOUR SOUNDTRACK", font=("Arial", 11),
        fg=SILVER, bg=BLACK
    ).pack(pady=5)

    tk.Frame(content_frame, bg=GRAY, width=100, height=1).pack(pady=20)

    songs = ["Midnight Drive", "Open Road", "Night Lights", "Highway Dreams"]
    song_frame = tk.Frame(content_frame, bg=BLACK)
    song_frame.pack(pady=5)

    for index, song in enumerate(songs, start=1):
        row = tk.Frame(song_frame, bg=PANEL, width=420, height=65)
        row.pack(pady=7)
        row.pack_propagate(False)

        tk.Label(
            row, text=f"{index:02d}", font=("Arial", 12),
            fg=GRAY, bg=PANEL
        ).pack(side="left", padx=18)

        tk.Label(
            row, text=song, font=("Arial", 14, "bold"),
            fg=WHITE, bg=PANEL
        ).pack(side="left", padx=8)

        tk.Button(
            row, text="SELECT", font=("Arial", 10, "bold"),
            fg=BLACK, bg=WHITE, activebackground=SILVER,
            bd=0, cursor="hand2",
            command=lambda selected=song: select_song(selected)
        ).pack(side="right", padx=15, ipadx=10)

    selected_song_label = tk.Label(
        content_frame, text="NO TRACK SELECTED",
        font=("Arial", 12, "bold"), fg=SILVER, bg=BLACK
    )
    selected_song_label.pack(pady=20)

    if selected_song:
        selected_song_label.config(text="NOW SELECTED: " + selected_song)


# =====================================
# SONG SELECTION
# =====================================

def select_song(song):
    global selected_song
    selected_song = song
    if selected_song_label is not None and selected_song_label.winfo_exists():
        selected_song_label.config(text="NOW SELECTED: " + song)
    print("Selected song:", song)


# =====================================
# NAVIGATION SCREEN
# GTA STYLE DARK MAP
# =====================================

def navigation_screen():
    global current_screen
    current_screen = "navigation"
    build_app_shell("Navigation")

    tk.Label(
        content_frame, text="NAVIGATION", font=("Arial", 27, "bold"),
        fg=WHITE, bg=BLACK
    ).pack(pady=(10, 2))

    tk.Label(
        content_frame, text="CITY MAP  •  LOCATION OVERVIEW",
        font=("Arial", 10), fg=SILVER, bg=BLACK
    ).pack(pady=5)

    map_frame = tk.Frame(content_frame, bg=BLACK)
    map_frame.pack(fill="both", expand=True, padx=35, pady=10)

    canvas = tk.Canvas(map_frame, bg="#19191B", highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    def draw_map(event=None):

        canvas.delete("all")

        w = canvas.winfo_width()
        h = canvas.winfo_height()

        if w < 100 or h < 100:
            return

        def point(x, y):
            return x * w, y * h

        def polygon(coords, fill, outline=""):
            points = []
            for x, y in coords:
                px, py = point(x, y)
                points.extend([px, py])

            canvas.create_polygon(
                *points,
                fill=fill,
                outline=outline
            )

        def road(coords, width, color):
            points = []
            for x, y in coords:
                px, py = point(x, y)
                points.extend([px, py])

            canvas.create_line(
                *points,
                fill=color,
                width=width,
                smooth=True,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND
            )

        # BACKGROUND
        canvas.create_rectangle(
            0, 0, w, h,
            fill="#19191B",
            outline=""
        )

        # LARGE PARK / OPEN AREA
        polygon(
            [
                (0.00, 0.00),
                (0.35, 0.00),
                (0.42, 0.18),
                (0.49, 0.37),
                (0.36, 0.52),
                (0.13, 0.43),
                (0.00, 0.36)
            ],
            "#111113"
        )

        # Park details
        for x, y in [
            (0.08, 0.13),
            (0.19, 0.23),
            (0.29, 0.12),
            (0.35, 0.30),
            (0.15, 0.34),
            (0.27, 0.40)
        ]:
            px, py = point(x, y)

            canvas.create_oval(
                px-7, py-5,
                px+7, py+5,
                fill="#29292C",
                outline=""
            )

        # CITY BLOCKS
        blocks = [
            (0.38, 0.02, 0.47, 0.13),
            (0.50, 0.02, 0.60, 0.14),
            (0.64, 0.02, 0.73, 0.14),
            (0.77, 0.02, 0.99, 0.14),

            (0.02, 0.44, 0.13, 0.56),
            (0.15, 0.46, 0.28, 0.58),
            (0.31, 0.42, 0.43, 0.52),
            (0.55, 0.31, 0.67, 0.46),
            (0.76, 0.25, 0.94, 0.39),

            (0.03, 0.61, 0.16, 0.75),
            (0.20, 0.61, 0.34, 0.76),
            (0.39, 0.57, 0.53, 0.73),
            (0.58, 0.54, 0.71, 0.73),
            (0.78, 0.46, 0.96, 0.62),

            (0.04, 0.78, 0.19, 0.96),
            (0.24, 0.80, 0.38, 0.95),
            (0.45, 0.78, 0.60, 0.94),
            (0.68, 0.77, 0.83, 0.92),
            (0.88, 0.76, 0.99, 0.93)
        ]

        for x1, y1, x2, y2 in blocks:

            x1p, y1p = point(x1, y1)
            x2p, y2p = point(x2, y2)

            canvas.create_rectangle(
                x1p, y1p,
                x2p, y2p,
                fill="#242427",
                outline="#39393D",
                width=2
            )

        # BUILDINGS
        building_color = "#303034"
        building_edge = "#444448"

        buildings = [
            (0.39, 0.04, 0.44, 0.09),
            (0.51, 0.04, 0.55, 0.09),
            (0.57, 0.06, 0.61, 0.11),
            (0.66, 0.04, 0.70, 0.11),
            (0.80, 0.04, 0.87, 0.09),
            (0.89, 0.05, 0.96, 0.10),

            (0.03, 0.47, 0.09, 0.52),
            (0.17, 0.48, 0.23, 0.53),
            (0.32, 0.44, 0.38, 0.49),
            (0.56, 0.34, 0.62, 0.41),
            (0.79, 0.28, 0.87, 0.34),

            (0.04, 0.64, 0.10, 0.70),
            (0.11, 0.65, 0.14, 0.72),
            (0.22, 0.64, 0.29, 0.70),
            (0.41, 0.60, 0.48, 0.68),
            (0.60, 0.57, 0.67, 0.65),
            (0.80, 0.49, 0.87, 0.56),

            (0.06, 0.81, 0.13, 0.87),
            (0.26, 0.83, 0.33, 0.90),
            (0.47, 0.81, 0.54, 0.87),
            (0.71, 0.80, 0.78, 0.87),
            (0.90, 0.79, 0.96, 0.87)
        ]

        for x1, y1, x2, y2 in buildings:

            x1p, y1p = point(x1, y1)
            x2p, y2p = point(x2, y2)

            canvas.create_rectangle(
                x1p, y1p,
                x2p, y2p,
                fill=building_color,
                outline=building_edge,
                width=2
            )

        # Smaller building details
        for x, y in [
            (0.53, 0.12),
            (0.68, 0.12),
            (0.83, 0.12),
            (0.92, 0.12),
            (0.07, 0.72),
            (0.28, 0.73),
            (0.49, 0.71),
            (0.64, 0.70),
            (0.84, 0.60),
            (0.14, 0.91),
            (0.35, 0.92),
            (0.56, 0.91)
        ]:
            px, py = point(x, y)

            canvas.create_rectangle(
                px-10, py-6,
                px+10, py+6,
                fill="#39393D",
                outline="#4A4A4E"
            )

        # LOCAL STREETS
        local_roads = "#66666A"

        # Vertical streets
        for x in [0.12, 0.29, 0.48, 0.69, 0.87]:

            road(
                [(x, 0.00), (x+0.01, 0.18),
                 (x-0.01, 0.35), (x, 0.55),
                 (x+0.01, 0.78), (x, 1.00)],
                9,
                local_roads
            )

        # Horizontal streets
        for y in [0.17, 0.39, 0.57, 0.76]:

            road(
                [(0.00, y), (0.20, y+0.01),
                 (0.40, y-0.01), (0.62, y),
                 (0.80, y+0.01), (1.00, y)],
                9,
                local_roads
            )

        # MAIN DIAGONAL ROADS
        main_road = "#88888C"

        road(
            [
                (-0.05, 0.30),
                (0.15, 0.36),
                (0.32, 0.43),
                (0.52, 0.50),
                (0.76, 0.57),
                (1.05, 0.62)
            ],
            31,
            main_road
        )

        road(
            [
                (0.34, -0.05),
                (0.40, 0.17),
                (0.47, 0.34),
                (0.54, 0.53),
                (0.66, 0.72),
                (0.76, 1.05)
            ],
            24,
            main_road
        )

        road(
            [
                (-0.05, 0.64),
                (0.16, 0.54),
                (0.34, 0.48),
                (0.53, 0.37),
                (0.73, 0.28),
                (1.05, 0.21)
            ],
            17,
            "#77777B"
        )

        # HIGHWAY AT BOTTOM
        highway = "#77777B"

        for y in [0.83, 0.87, 0.91, 0.95]:

            road(
                [
                    (0.00, y),
                    (0.22, y-0.02),
                    (0.45, y-0.07),
                    (0.68, y-0.08),
                    (0.88, y-0.06),
                    (1.00, y-0.05)
                ],
                7,
                highway
            )

        # Highway exit ramp
        road(
            [
                (0.86, 1.00),
                (0.85, 0.90),
                (0.83, 0.81),
                (0.77, 0.74),
                (0.69, 0.70)
            ],
            10,
            highway
        )

        # ADDITIONAL CURVED ROADS
        road(
            [
                (0.40, 0.20),
                (0.45, 0.24),
                (0.52, 0.23),
                (0.59, 0.19),
                (0.66, 0.20)
            ],
            8,
            "#77777B"
        )

        road(
            [
                (0.55, 0.32),
                (0.61, 0.27),
                (0.70, 0.25),
                (0.79, 0.28),
                (0.86, 0.35)
            ],
            9,
            "#77777B"
        )

        road(
            [
                (0.15, 0.49),
                (0.19, 0.43),
                (0.25, 0.39),
                (0.31, 0.40),
                (0.36, 0.45)
            ],
            8,
            "#77777B"
        )

        # CENTRAL LOCATION CROSSHAIR
        center_x = w * 0.50
        center_y = h * 0.50

        canvas.create_line(
            center_x, 0,
            center_x, h,
            fill="#999999",
            width=1
        )

        canvas.create_line(
            0, center_y,
            w, center_y,
            fill="#999999",
            width=1
        )

        # LOCATION PIN
        pin_x = center_x
        pin_y = center_y

        canvas.create_oval(
            pin_x - 12,
            pin_y - 12,
            pin_x + 12,
            pin_y + 12,
            fill="#080808",
            outline=WHITE,
            width=3
        )

        canvas.create_polygon(
            pin_x - 9, pin_y + 5,
            pin_x + 9, pin_y + 5,
            pin_x, pin_y + 25,
            fill="#080808",
            outline=WHITE,
            width=2
        )

        canvas.create_oval(
            pin_x - 4,
            pin_y - 4,
            pin_x + 4,
            pin_y + 4,
            fill=WHITE,
            outline=WHITE
        )

    # Redraw the map when the canvas changes size.
    canvas.bind("<Configure>", draw_map)

    # Drag anywhere on the map to pan the map artwork.
    pan_state = {"x": 0, "y": 0}

    def start_pan(event):
        pan_state["x"] = event.x
        pan_state["y"] = event.y

    def drag_pan(event):
        dx = event.x - pan_state["x"]
        dy = event.y - pan_state["y"]
        canvas.move("all", dx, dy)
        pan_state["x"] = event.x
        pan_state["y"] = event.y

    canvas.bind("<ButtonPress-1>", start_pan)
    canvas.bind("<B1-Motion>", drag_pan)

    controls = tk.Frame(content_frame, bg=BLACK)
    controls.pack(fill="x", padx=40, pady=10)

    tk.Label(
        controls, text="● CURRENT LOCATION", font=("Arial", 10, "bold"),
        fg=WHITE, bg=BLACK
    ).pack(side="left")

    tk.Label(
        controls, text="MAP VIEW  •  CITY OVERVIEW", font=("Arial", 9),
        fg=GRAY, bg=BLACK
    ).pack(side="left", padx=25)

    tk.Label(
        controls, text="DRAG MAP TO PAN", font=("Arial", 9, "bold"),
        fg=SILVER, bg=BLACK
    ).pack(side="right")




# =====================================
# WEATHER SCREEN
# Uses the existing infotainment window and left sidebar.
# Weather data is provided by Open-Meteo; no extra packages required.
# =====================================

WEATHER_CODES = {
    0: ("Clear Sky", "☀"), 1: ("Mainly Clear", "🌤"),
    2: ("Partly Cloudy", "⛅"), 3: ("Overcast", "☁"),
    45: ("Foggy", "🌫"), 48: ("Foggy", "🌫"),
    51: ("Light Drizzle", "🌧"), 53: ("Drizzle", "🌧"),
    55: ("Heavy Drizzle", "🌧"), 61: ("Light Rain", "🌦"),
    63: ("Rain", "🌧"), 65: ("Heavy Rain", "🌧"),
    71: ("Light Snow", "🌨"), 73: ("Snow", "❄"),
    75: ("Heavy Snow", "❄"), 77: ("Snow Grains", "❄"),
    80: ("Rain Showers", "🌦"), 81: ("Rain Showers", "🌧"),
    82: ("Heavy Showers", "🌧"), 85: ("Snow Showers", "🌨"),
    86: ("Heavy Snow Showers", "❄"), 95: ("Thunderstorm", "⛈"),
    96: ("Thunderstorm", "⛈"), 99: ("Heavy Thunderstorm", "⛈")
}

weather_city = "Kalamazoo, Michigan"


def weather_description(code):
    return WEATHER_CODES.get(code, ("Unknown", "🌤"))


def weather_screen():
    global current_screen, weather_city
    current_screen = "weather"
    build_app_shell("Weather")

    page = content_frame
    accent = YELLOW

    tk.Label(
        page, text="WEATHER CENTER", font=("Arial", 27, "bold"),
        fg=WHITE, bg=BLACK
    ).pack(anchor="w", padx=35, pady=(22, 3))

    tk.Label(
        page, text="LIVE CONDITIONS  •  5 DAY FORECAST",
        font=("Arial", 10), fg=SILVER, bg=BLACK
    ).pack(anchor="w", padx=35, pady=(0, 15))

    search_row = tk.Frame(page, bg=BLACK)
    search_row.pack(fill="x", padx=35, pady=(0, 15))

    city_entry = tk.Entry(
        search_row, font=("Arial", 12), bg=PANEL2, fg=WHITE,
        insertbackground=WHITE, relief="flat", width=32
    )
    city_entry.pack(side="left", ipady=10, padx=(0, 10))
    city_entry.insert(0, weather_city)

    status = tk.Label(
        page, text="WEATHER SYSTEM READY", font=("Arial", 9),
        fg=GRAY, bg=BLACK
    )
    status.pack(side="bottom", pady=10)

    current_panel = tk.Frame(page, bg=PANEL, padx=22, pady=16)
    current_panel.pack(fill="x", padx=35, pady=(0, 14))

    top = tk.Frame(current_panel, bg=PANEL)
    top.pack(fill="x")

    left = tk.Frame(top, bg=PANEL)
    left.pack(side="left", fill="both", expand=True)

    location_label = tk.Label(
        left, text="WAITING FOR LOCATION", font=("Arial", 11, "bold"),
        fg=SILVER, bg=PANEL
    )
    location_label.pack(anchor="w")

    temp_label = tk.Label(
        left, text="--°F", font=("Arial", 43, "bold"),
        fg=WHITE, bg=PANEL
    )
    temp_label.pack(anchor="w")

    condition_label = tk.Label(
        left, text="Loading weather...", font=("Arial", 13),
        fg=SILVER, bg=PANEL
    )
    condition_label.pack(anchor="w")

    icon_label = tk.Label(
        top, text="🌤", font=("Arial", 52), fg=WHITE, bg=PANEL
    )
    icon_label.pack(side="right", padx=25)

    details_row = tk.Frame(current_panel, bg=PANEL)
    details_row.pack(fill="x", pady=(14, 0))
    detail_values = []

    for heading, initial in [
        ("FEELS LIKE", "--°F"), ("HUMIDITY", "--%"),
        ("WIND SPEED", "-- mph")
    ]:
        box = tk.Frame(details_row, bg=PANEL2, padx=12, pady=9)
        box.pack(side="left", fill="both", expand=True, padx=4)
        tk.Label(
            box, text=heading, font=("Arial", 8, "bold"),
            fg=SILVER, bg=PANEL2
        ).pack(anchor="w")
        value = tk.Label(
            box, text=initial, font=("Arial", 16, "bold"),
            fg=WHITE, bg=PANEL2
        )
        value.pack(anchor="w", pady=(4, 0))
        detail_values.append(value)

    forecast_heading = tk.Label(
        page, text="5 DAY FORECAST", font=("Arial", 14, "bold"),
        fg=WHITE, bg=BLACK
    )
    forecast_heading.pack(anchor="w", padx=35, pady=(3, 9))

    forecast_row = tk.Frame(page, bg=BLACK)
    forecast_row.pack(fill="x", padx=30)

    forecast_widgets = []
    for _ in range(5):
        card = tk.Frame(forecast_row, bg=PANEL, padx=7, pady=10)
        card.pack(side="left", fill="both", expand=True, padx=5)
        day = tk.Label(card, text="---", font=("Arial", 9, "bold"),
                       fg=SILVER, bg=PANEL)
        day.pack(pady=3)
        ico = tk.Label(card, text="🌤", font=("Arial", 23),
                       fg=WHITE, bg=PANEL)
        ico.pack(pady=3)
        high = tk.Label(card, text="--°", font=("Arial", 15, "bold"),
                        fg=WHITE, bg=PANEL)
        high.pack()
        low = tk.Label(card, text="--°", font=("Arial", 10),
                       fg=SILVER, bg=PANEL)
        low.pack(pady=2)
        precip = tk.Label(card, text="", font=("Arial", 8, "bold"),
                          fg=YELLOW, bg=PANEL)
        precip.pack(pady=(3, 0))
        forecast_widgets.append((day, ico, high, low, precip))

    def show_error(message):
        if current_screen != "weather" or not status.winfo_exists():
            return
        status.config(text="WEATHER UPDATE FAILED  •  " + message[:100], fg=YELLOW)
        search_button.config(state="normal", text="SEARCH LOCATION →")

    def show_weather(data, city, country):
        if current_screen != "weather" or not page.winfo_exists():
            return

        current = data["current"]
        daily = data["daily"]
        code = current["weather_code"]
        description, weather_icon = weather_description(code)

        # Use a subtle weather-dependent accent while retaining the app's dark theme.
        if not current.get("is_day", 1):
            page_accent = "#9B9BFF"
        elif code in (71, 73, 75, 77, 85, 86):
            page_accent = "#A8E3FF"
        elif code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99):
            page_accent = "#65B9E8"
        elif code in (2, 3, 45, 48):
            page_accent = "#B5B5B5"
        else:
            page_accent = YELLOW

        location_label.config(text=f"{city.upper()}, {country.upper()}")
        temp_label.config(text=f"{round(current['temperature_2m'])}°F")
        condition_label.config(text=description)
        icon_label.config(text=weather_icon)
        detail_values[0].config(text=f"{round(current['apparent_temperature'])}°F")
        detail_values[1].config(text=f"{current['relative_humidity_2m']}%")
        detail_values[2].config(text=f"{round(current['wind_speed_10m'])} mph")

        for i, widgets in enumerate(forecast_widgets):
            day_label, icon, high_label, low_label, precip_label = widgets
            date = datetime.strptime(daily["time"][i], "%Y-%m-%d")
            forecast_code = daily["weather_code"][i]
            _, forecast_icon = weather_description(forecast_code)
            rain = daily["rain_sum"][i] or 0
            showers = daily["showers_sum"][i] or 0
            snow = daily["snowfall_sum"][i] or 0
            chance = daily["precipitation_probability_max"][i]

            day_label.config(text=date.strftime("%a").upper())
            icon.config(text=forecast_icon)
            high_label.config(text=f"{round(daily['temperature_2m_max'][i])}°")
            low_label.config(text=f"{round(daily['temperature_2m_min'][i])}°")
            if snow > 0:
                precip_text = f"❄ Snow: {chance}%"
            elif rain > 0 or showers > 0:
                precip_text = f"Rain: {chance}%"
            else:
                precip_text = ""
            precip_label.config(text=precip_text, fg=page_accent)

        status.config(text="LIVE WEATHER UPDATED  •  OPEN-METEO", fg=page_accent)
        search_button.config(state="normal", text="SEARCH LOCATION →")

    def fetch_weather_for_city(city):
        try:
            geo = fetch_json(
                "https://geocoding-api.open-meteo.com/v1/search?"
                + urllib.parse.urlencode({
                    "name": city, "count": 1, "language": "en", "format": "json"
                })
            )
            if not geo.get("results"):
                raise ValueError("City not found. Check the spelling.")
            place = geo["results"][0]
            data = fetch_json(
                "https://api.open-meteo.com/v1/forecast?"
                + urllib.parse.urlencode({
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "current": (
                        "temperature_2m,relative_humidity_2m,apparent_temperature,"
                        "is_day,weather_code,wind_speed_10m"
                    ),
                    "daily": (
                        "weather_code,temperature_2m_max,temperature_2m_min,"
                        "precipitation_probability_max,rain_sum,showers_sum,snowfall_sum"
                    ),
                    "temperature_unit": "fahrenheit",
                    "wind_speed_unit": "mph",
                    "timezone": "auto",
                    "forecast_days": 5
                })
            )
            city_name = place["name"]
            country_name = place.get("country", "")
            root.after(0, lambda: show_weather(data, city_name, country_name))
        except Exception as exc:
            error_text = str(exc)
            root.after(0, lambda: show_error(error_text))

    def search_weather():
        city = city_entry.get().strip()
        if not city:
            show_error("Enter a city name.")
            return
        search_button.config(state="disabled", text="SEARCHING...")
        status.config(text="CONNECTING TO WEATHER SERVICE...", fg=YELLOW)
        threading.Thread(
            target=fetch_weather_for_city, args=(city,), daemon=True
        ).start()

    search_button = tk.Button(
        search_row, text="SEARCH LOCATION →", command=search_weather,
        font=("Arial", 10, "bold"), fg=BLACK, bg=YELLOW,
        activebackground=WHITE, bd=0, relief="flat",
        cursor="hand2", padx=15, pady=10
    )
    search_button.pack(side="left")
    city_entry.bind("<Return>", lambda event: search_weather())

    def auto_refresh():
        if current_screen != "weather" or not page.winfo_exists():
            return
        search_weather()
        root.after(900000, auto_refresh)

    # Fetch immediately when the Weather tab opens. Refresh every 15 minutes
    # while the tab remains active.
    search_weather()
    root.after(900000, auto_refresh)


# =====================================
# SETTINGS SCREEN
# =====================================

def settings_screen():
    global current_screen
    current_screen = "settings"
    build_app_shell("Settings")

    tk.Label(
        content_frame,
        text="SETTINGS",
        font=("Arial", 30, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(pady=(35, 8))

    tk.Label(
        content_frame,
        text="PERSONALIZE YOUR INFOTAINMENT DISPLAY",
        font=("Arial", 10),
        fg=SILVER,
        bg=BLACK
    ).pack(pady=(0, 25))

    display_panel = tk.Frame(content_frame, bg=PANEL, padx=22, pady=18)
    display_panel.pack(fill="x", padx=45, pady=8)

    tk.Label(
        display_panel,
        text="DISPLAY",
        font=("Arial", 13, "bold"),
        fg=WHITE,
        bg=PANEL
    ).pack(anchor="w")

    tk.Label(
        display_panel,
        text="Toggle between fullscreen and windowed mode.",
        font=("Arial", 10),
        fg=SILVER,
        bg=PANEL
    ).pack(anchor="w", pady=(5, 12))

    def toggle_fullscreen():
        is_fullscreen = bool(root.attributes("-fullscreen"))
        root.attributes("-fullscreen", not is_fullscreen)
        fullscreen_button.config(
            text="SWITCH TO WINDOWED MODE" if not is_fullscreen
            else "SWITCH TO FULLSCREEN"
        )

    fullscreen_button = tk.Button(
        display_panel,
        text="SWITCH TO WINDOWED MODE" if root.attributes("-fullscreen")
        else "SWITCH TO FULLSCREEN",
        command=toggle_fullscreen,
        font=("Arial", 10, "bold"),
        fg=BLACK,
        bg=WHITE,
        activebackground=SILVER,
        bd=0,
        padx=14,
        pady=9,
        cursor="hand2"
    )
    fullscreen_button.pack(anchor="w")

    about_panel = tk.Frame(content_frame, bg=PANEL, padx=22, pady=18)
    about_panel.pack(fill="x", padx=45, pady=8)

    tk.Label(
        about_panel,
        text="ABOUT THIS SYSTEM",
        font=("Arial", 13, "bold"),
        fg=WHITE,
        bg=PANEL
    ).pack(anchor="w")

    tk.Label(
        about_panel,
        text="Luxury Car Infotainment  •  Version 1.0\nBlack & white interface",
        font=("Arial", 10),
        fg=SILVER,
        bg=PANEL,
        justify="left"
    ).pack(anchor="w", pady=(7, 0))



# =====================================
# KEYBOARD CONTROLS
# =====================================

def exit_fullscreen(event):

    root.attributes("-fullscreen", False)


root.bind("<Escape>", exit_fullscreen)


# =====================================
# START APPLICATION
# =====================================

startup_screen()

root.mainloop()
