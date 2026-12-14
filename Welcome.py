
import tkinter as tk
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

        # Slower loading animation
        progress += 1
        bar.config(width=int(progress * 3.5))

        if progress < 100:
            root.after(50, animate)
        else:
            welcome_screen()

    # Slight delay before loading begins
    root.after(500, animate)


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
    main.place(relx=0.5, rely=0.48, anchor="center")

    tk.Label(
        main,
        text="WELCOME ABOARD",
        font=("Arial", 38, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(pady=12)

    tk.Label(
        main,
        text="YOUR JOURNEY BEGINS HERE",
        font=("Arial", 11),
        fg=SILVER,
        bg=BLACK
    ).pack(pady=5)

    tk.Frame(
        main,
        bg=GRAY,
        width=100,
        height=1
    ).pack(pady=20)

    # Live clock
    clock = tk.Label(
        main,
        text="",
        font=("Arial", 42, "bold"),
        fg=WHITE,
        bg=BLACK
    )
    clock.pack(pady=5)

    date = tk.Label(
        main,
        text="",
        font=("Arial", 13),
        fg=SILVER,
        bg=BLACK
    )
    date.pack(pady=5)

    # Compact fuel meter on the main menu
    # Change FUEL_LEVEL to update this demo gauge.
    FUEL_LEVEL = 68

    fuel_panel = tk.Frame(
        main,
        bg=PANEL,
        width=340,
        height=112
    )
    fuel_panel.pack(pady=(14, 4))
    fuel_panel.pack_propagate(False)

    fuel_top = tk.Frame(fuel_panel, bg=PANEL)
    fuel_top.pack(fill="x", padx=14, pady=(9, 3))

    tk.Label(
        fuel_top,
        text="⛽  FUEL LEVEL",
        font=("Arial", 10, "bold"),
        fg=WHITE,
        bg=PANEL
    ).pack(side="left")

    tk.Label(
        fuel_top,
        text=f"{FUEL_LEVEL}%",
        font=("Arial", 11, "bold"),
        fg=WHITE,
        bg=PANEL
    ).pack(side="right")

    fuel_bar_bg = tk.Canvas(
        fuel_panel,
        width=310,
        height=12,
        bg=DARK_GRAY,
        highlightthickness=0
    )
    fuel_bar_bg.pack(padx=14, pady=(2, 8))
    fuel_bar_bg.create_rectangle(
        0, 0, 310 * max(0, min(FUEL_LEVEL, 100)) / 100, 12,
        fill=YELLOW if FUEL_LEVEL <= 20 else WHITE,
        outline=""
    )

    def update_time():

        if current_screen != "home":
            return

        now = datetime.now()

        clock.config(
            text=now.strftime("%I:%M:%S %p")
        )

        date.config(
            text=now.strftime("%A, %B %d, %Y")
        )

        root.after(1000, update_time)

    update_time()

    # Footer
    footer = tk.Frame(content_frame, bg=BLACK)
    footer.pack(side="bottom", fill="x", padx=45, pady=20)

    tk.Frame(
        footer,
        bg=DARK_GRAY,
        height=1
    ).pack(fill="x", pady=10)

    tk.Label(
        footer,
        text="LUXURY INFOTAINMENT  •  VERSION 1.0",
        font=("Arial", 9),
        fg=GRAY,
        bg=BLACK
    ).pack(side="left")

    tk.Label(
        footer,
        text="DESIGNED FOR THE JOURNEY",
        font=("Arial", 9),
        fg=GRAY,
        bg=BLACK
    ).pack(side="right")


# =====================================
# MUSIC MENU
# =====================================

def music_screen():

    global current_screen
    global selected_song_label

    current_screen = "music"

    build_app_shell("Music")

    tk.Label(
        content_frame,
        text="MUSIC LIBRARY",
        font=("Arial", 34, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(pady=(35, 5))

    tk.Label(
        content_frame,
        text="CHOOSE YOUR SOUNDTRACK",
        font=("Arial", 11),
        fg=SILVER,
        bg=BLACK
    ).pack(pady=5)

    tk.Frame(
        content_frame,
        bg=GRAY,
        width=100,
        height=1
    ).pack(pady=20)

    songs = [
        "Midnight Drive",
        "Open Road",
        "Night Lights",
        "Highway Dreams"
    ]

    song_frame = tk.Frame(content_frame, bg=BLACK)
    song_frame.pack(pady=5)

    for i, song in enumerate(songs):

        row = tk.Frame(
            song_frame,
            bg=PANEL,
            width=420,
            height=65
        )
        row.pack(pady=7)
        row.pack_propagate(False)

        tk.Label(
            row,
            text=f"0{i + 1}",
            font=("Arial", 12),
            fg=GRAY,
            bg=PANEL
        ).pack(side="left", padx=18)

        tk.Label(
            row,
            text=song,
            font=("Arial", 14, "bold"),
            fg=WHITE,
            bg=PANEL
        ).pack(side="left", padx=8)

        button = tk.Button(
            row,
            text="SELECT",
            font=("Arial", 10, "bold"),
            fg=BLACK,
            bg=WHITE,
            activebackground=SILVER,
            bd=0,
            cursor="hand2",
            command=lambda s=song: select_song(s)
        )
        button.pack(side="right", padx=15, ipadx=10)

    selected_song_label = tk.Label(
        content_frame,
        text="NO TRACK SELECTED",
        font=("Arial", 12, "bold"),
        fg=SILVER,
        bg=BLACK
    )
    selected_song_label.pack(pady=20)



# =====================================
# SONG SELECTION
# =====================================

def select_song(song):

    selected_song_label.config(
        text="NOW SELECTED: " + song
    )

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
        content_frame,
        text="NAVIGATION",
        font=("Arial", 27, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(pady=(10, 2))

    tk.Label(
        content_frame,
        text="CITY MAP  •  LOCATION OVERVIEW",
        font=("Arial", 10),
        fg=SILVER,
        bg=BLACK
    ).pack(pady=5)

    # Map frame
    map_frame = tk.Frame(content_frame, bg=BLACK)
    map_frame.pack(
        fill="both",
        expand=True,
        padx=35,
        pady=10
    )

    canvas = tk.Canvas(
        map_frame,
        bg="#19191B",
        highlightthickness=0
    )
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

    # Redraw map when resized
    canvas.bind("<Configure>", draw_map)

    # Bottom information bar
    controls = tk.Frame(content_frame, bg=BLACK)
    controls.pack(fill="x", padx=40, pady=10)

    tk.Label(
        controls,
        text="● CURRENT LOCATION",
        font=("Arial", 10, "bold"),
        fg=WHITE,
        bg=BLACK
    ).pack(side="left")

    tk.Label(
        controls,
        text="MAP VIEW  •  CITY OVERVIEW",
        font=("Arial", 9),
        fg=GRAY,
        bg=BLACK
    ).pack(side="left", padx=25)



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
