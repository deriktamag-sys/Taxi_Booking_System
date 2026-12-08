import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from datetime import datetime
from PIL import Image, ImageTk
from app.config import APP_TITLE, PLACES, VEHICLE_TYPES, FARE_PER_KM
from app.security import hash_password, verify_password


def normalize_phone(value):
    digits = "".join(character for character in value if character.isdigit())
    if digits.startswith("977"):
        digits = digits[3:]
    digits = digits.lstrip("0")
    if not 8 <= len(digits) <= 10:
        raise ValueError("Enter a valid Nepal phone number after +977.")
    return "+977" + digits


class TaxiApp(tk.Tk):
    def __init__(self, repository, ride_service):
        super().__init__()
        self.repository = repository
        self.ride_service = ride_service
        self.title(APP_TITLE)
        self.geometry("1280x820")
        self.minsize(1050, 720)
        self.dark = False
        self.session = None
        self.current_role = None
        self.current_page = None
        self.notified_booking_ids = set()
        self.notified_completion_ids = set()
        self.configure(bg="#f3f5f7")
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.apply_theme()
        self.show_auth()

    def palette(self):
        if self.dark:
            return {"bg": "#20252b", "card": "#2b323a", "fg": "#f0f2f4", "muted": "#b4bdc6", "field": "#39434d", "accent": "#d7a634", "line": "#46515d"}
        return {"bg": "#f3f5f7", "card": "#ffffff", "fg": "#26313b", "muted": "#687581", "field": "#ffffff", "accent": "#d7a634", "line": "#dce2e7"}

    def apply_theme(self):
        p = self.palette()
        self.configure(bg=p["bg"])
        self.style.configure("TFrame", background=p["bg"])
        self.style.configure("Card.TFrame", background=p["card"])
        self.style.configure("TLabel", background=p["bg"], foreground=p["fg"], font=("Segoe UI", 10))
        self.style.configure("Card.TLabel", background=p["card"], foreground=p["fg"], font=("Segoe UI", 10))
        self.style.configure("Title.TLabel", background=p["bg"], foreground=p["fg"], font=("Segoe UI", 21, "bold"))
        self.style.configure("CardTitle.TLabel", background=p["card"], foreground=p["fg"], font=("Segoe UI", 16, "bold"))
        self.style.configure("Muted.TLabel", background=p["bg"], foreground=p["muted"], font=("Segoe UI", 9))
        self.style.configure("CardMuted.TLabel", background=p["card"], foreground=p["muted"], font=("Segoe UI", 9))
        self.style.configure("TButton", font=("Segoe UI", 10), padding=(12, 7))
        self.style.configure("Accent.TButton", background=p["accent"], foreground="#18212a", font=("Segoe UI", 10, "bold"), padding=(13, 8))
        self.style.map("Accent.TButton", background=[("active", "#e6b943")])
        self.style.configure("Treeview", background=p["card"], fieldbackground=p["card"], foreground=p["fg"], rowheight=27)
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def refresh_theme(self):
        self.apply_theme()
        if self.current_page and hasattr(self.current_page, "apply_theme"):
            self.current_page.apply_theme()

    def toggle_theme(self):
        self.dark = not self.dark
        self.refresh_theme()

    def clear_page(self):
        for child in self.winfo_children():
            child.destroy()

    def show_auth(self):
        self.session = None
        self.current_role = None
        self.clear_page()
        self.current_page = AuthPage(self)
        self.current_page.pack(fill="both", expand=True)

    def login_success(self, role, user):
        self.current_role, self.session = role, user
        if role == "Admin":
            self.show_admin()
        elif role == "Driver":
            self.show_driver()
        else:
            self.show_home()

    def show_home(self): self.show_view(CustomerHome)
    def show_booking(self): self.show_view(BookingPage)
    def show_history(self): self.show_view(HistoryPage)
    def show_profile(self): self.show_view(ProfilePage)
    def show_payments(self): self.show_view(PaymentPage)
    def show_driver(self): self.show_view(DriverPage)
    def show_admin(self): self.show_view(AdminPage)

    def show_view(self, view_class):
        self.clear_page()
        self.current_page = view_class(self)
        self.current_page.pack(fill="both", expand=True)


class BasePage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app, padding=22)
        self.app = app
        self.repo = app.repository
        self.user = app.session or {}

    def header(self, title, subtitle=None):
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(0, 18))
        ttk.Label(row, text=title, style="Title.TLabel").pack(side="left")
        ttk.Button(row, text="Light / Dark", command=self.app.toggle_theme).pack(side="right", padx=(8, 0))
        if self.app.current_role == "Customer":
            for label, command in [("Home", self.app.show_home), ("Bookings", self.app.show_history),
                                   ("Profile", self.app.show_profile), ("Payments", self.app.show_payments)]:
                ttk.Button(row, text=label, command=command).pack(side="right", padx=3)
        elif self.app.current_role == "Driver":
            ttk.Button(row, text="Logout", command=self.app.show_auth).pack(side="right", padx=(8, 0))
            ttk.Button(row, text="Refresh", command=self.app.show_driver).pack(side="right", padx=3)
        elif self.app.current_role == "Admin":
            ttk.Button(row, text="Logout", command=self.app.show_auth).pack(side="right", padx=(8, 0))
            ttk.Button(row, text="Refresh", command=self.app.show_admin).pack(side="right", padx=3)
        if subtitle:
            ttk.Label(self, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(0, 14))

    def card(self, parent=None, padding=16):
        return ttk.Frame(parent or self, style="Card.TFrame", padding=padding)

    def message_error(self, error):
        messagebox.showerror("Taxi Booking System", str(error), parent=self)

    def apply_theme(self):
        p = self.app.palette()
        try: self.configure(style="TFrame")
        except tk.TclError: pass
        self._paint(self, p)

    def _paint(self, widget, p):
        for child in widget.winfo_children():
            try:
                if isinstance(child, tk.Canvas):
                    child.configure(bg=p["card"], highlightthickness=0)
                elif isinstance(child, tk.Frame):
                    child.configure(bg=p["card"] if getattr(child, "_is_card", False) else p["bg"])
                elif isinstance(child, tk.Entry):
                    child.configure(bg=p["field"], fg=p["fg"], insertbackground=p["fg"])
                elif isinstance(child, tk.Label):
                    child.configure(bg=p["card"] if getattr(child, "_is_card_label", False) else p["bg"], fg=p["fg"])
            except tk.TclError:
                pass
            self._paint(child, p)

    def nav_button(self, parent, text, command, accent=False):
        return ttk.Button(parent, text=text, command=command, style="Accent.TButton" if accent else "TButton")


class AuthPage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.repo = app.repository
        self.role = tk.StringVar(value="Customer")
        self.mode = tk.StringVar(value="Sign in")
        self.vars = {}
        self.background = None
        self._build()

    def _build(self):
        self.configure(style="TFrame")
        bg_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Images", "background.png")
        try:
            self.background_source = Image.open(bg_path).convert("RGB")
            self.background_label = tk.Label(self, bd=0, highlightthickness=0)
            self.background_label.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.bind("<Configure>", self._resize_background)
        except (OSError, tk.TclError):
            self.configure(style="TFrame")
        panel = ttk.Frame(self, style="Card.TFrame", padding=28)
        panel.place(relx=.78, rely=.5, anchor="center", width=500, height=700)
        ttk.Label(panel, text="Taxi Booking", style="CardTitle.TLabel").pack(anchor="w", pady=(4, 2))
        ttk.Label(panel, text="A simple local ride booking demo", style="CardMuted.TLabel").pack(anchor="w", pady=(0, 10))
        ttk.Label(panel, text="Account type", style="Card.TLabel").pack(anchor="w")
        rolebox = ttk.Combobox(panel, textvariable=self.role, values=("Customer", "Driver", "Admin"), state="readonly")
        rolebox.pack(fill="x", pady=(4, 8)); rolebox.bind("<<ComboboxSelected>>", lambda _e: self._refresh_fields())
        self.mode_row = ttk.Frame(panel, style="Card.TFrame")
        self.mode_row.pack(fill="x", pady=(0, 8))
        ttk.Button(self.mode_row, text="Sign in", command=lambda: self._set_mode("Sign in")).pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.register_button = ttk.Button(self.mode_row, text="Register", command=lambda: self._set_mode("Register"))
        self.register_button.pack(side="left", expand=True, fill="x", padx=(4, 0))
        form_area = ttk.Frame(panel, style="Card.TFrame")
        form_area.pack(fill="both", expand=True)
        self.form_canvas = tk.Canvas(form_area, bg=self.app.palette()["card"], highlightthickness=0)
        self.form_canvas.pack(side="left", fill="both", expand=True)
        self.form_scrollbar = ttk.Scrollbar(form_area, orient="vertical", command=self.form_canvas.yview)
        self.form_scrollbar.pack(side="right", fill="y")
        self.form_canvas.configure(yscrollcommand=self.form_scrollbar.set)
        self.form = ttk.Frame(self.form_canvas, style="Card.TFrame")
        self.form_window = self.form_canvas.create_window((0, 0), window=self.form, anchor="nw")
        self.form.bind("<Configure>", lambda _event: self.form_canvas.configure(scrollregion=self.form_canvas.bbox("all")))
        self.form_canvas.bind("<Configure>", lambda event: self.form_canvas.itemconfigure(self.form_window, width=event.width))
        self.submit_button = ttk.Button(panel, text="Sign in", style="Accent.TButton", command=self._submit)
        self.submit_button.pack(fill="x", pady=(8, 0))
        self._refresh_fields()

    def _resize_background(self, event):
        if event.widget is not self or not hasattr(self, "background_source"):
            return
        width, height = max(1, event.width), max(1, event.height)
        resized = self.background_source.resize((width, height), Image.Resampling.LANCZOS)
        self.background_photo = ImageTk.PhotoImage(resized)
        self.background_label.configure(image=self.background_photo)

    def _set_mode(self, mode):
        self.mode.set(mode)
        self._refresh_fields()

    def _refresh_fields(self):
        for child in self.form.winfo_children(): child.destroy()
        self.form_canvas.yview_moveto(0)
        self.vars = {}
        role, mode = self.role.get(), self.mode.get()
        if role == "Admin":
            self.mode.set("Sign in")
            self.register_button.pack_forget()
            fields = [("Email", "email"), ("Password", "password")]
        elif mode == "Sign in":
            self.register_button.configure(state="normal")
            self.register_button.pack(side="left", expand=True, fill="x", padx=(4, 0))
            fields = [("Phone (+977)", "phone"), ("Password", "password")]
        elif role == "Customer":
            self.register_button.configure(state="normal")
            self.register_button.pack(side="left", expand=True, fill="x", padx=(4, 0))
            fields = [("Username", "name"), ("Phone (+977)", "phone"), ("Email", "email"),
                      ("Password", "password"), ("Address", "address")]
        else:
            self.register_button.configure(state="normal")
            self.register_button.pack(side="left", expand=True, fill="x", padx=(4, 0))
            fields = [("Username", "name"), ("Phone (+977)", "phone"), ("Email", "email"),
                      ("Password", "password"), ("Driver licence number", "licence"),
                      ("Vehicle name", "vehicle"), ("Vehicle number", "vehicle_number"),
                      ("Vehicle type", "vehicle_type"), ("Passport-size photo", "photo")]
        for label, key in fields:
            ttk.Label(self.form, text=label, style="Card.TLabel").pack(anchor="w", pady=(4, 2))
            if key == "vehicle_type":
                var = tk.StringVar(value="4 Wheeler")
                widget = ttk.Combobox(self.form, textvariable=var, values=VEHICLE_TYPES, state="readonly")
            elif key == "photo":
                var = tk.StringVar()
                row = ttk.Frame(self.form, style="Card.TFrame")
                widget = ttk.Entry(row, textvariable=var)
                widget.pack(side="left", fill="x", expand=True)
                ttk.Button(row, text="Browse", command=lambda v=var: v.set(filedialog.askopenfilename(parent=self, title="Choose photo", filetypes=[("Images", "*.png *.jpg *.jpeg")]))).pack(side="left", padx=(5, 0))
            else:
                var = tk.StringVar(value="+977" if key == "phone" else "")
                widget = ttk.Entry(self.form, textvariable=var, show="*" if key == "password" else "")
            self.vars[key] = var
            if key == "photo": row.pack(fill="x", pady=(0, 3))
            else: widget.pack(fill="x", pady=(0, 3))
        self.submit_button.configure(text="Create account" if role != "Admin" and mode == "Register" else "Sign in")
        if role != "Admin" and mode == "Register":
            ttk.Label(self.form, text="Account creation date and time are saved automatically.",
                      style="CardMuted.TLabel", wraplength=330).pack(anchor="w", pady=(5, 0))

    def _submit(self):
        role, mode = self.role.get(), self.mode.get()
        data = {key: value.get().strip() for key, value in self.vars.items()}
        try:
            if role != "Admin" and mode == "Register":
                required = ["name", "phone", "email", "password"]
                if role == "Customer": required.append("address")
                if role == "Driver": required += ["licence", "vehicle", "vehicle_number", "photo"]
                if any(not data.get(key) for key in required):
                    raise ValueError("Please complete all required fields.")
                if "@" not in data["email"]:
                    raise ValueError("Enter a valid email address.")
                if len(data["password"]) < 6:
                    raise ValueError("Password must contain at least 6 characters.")
                if len(data["password"].encode("utf-8")) > 72:
                    raise ValueError("For bcrypt, use a password no longer than 72 bytes.")
                phone = normalize_phone(data["phone"])
                password_hash = hash_password(data["password"])
                if role == "Customer":
                    self.repo.register_customer(data["name"], phone, data["email"], password_hash, data["address"])
                else:
                    self.repo.register_driver(data["name"], phone, data["email"], password_hash,
                        data["licence"], data["vehicle"], data["vehicle_number"], data["vehicle_type"], data.get("photo", ""))
                messagebox.showinfo("Registered", "Account created. You can now sign in.", parent=self)
                self.mode.set("Sign in"); self._refresh_fields(); return
            identifier = data.get("email", "") if role == "Admin" else data.get("phone", "")
            if role != "Admin":
                identifier = normalize_phone(identifier)
            password = data.get("password", "")
            if not identifier or not password:
                raise ValueError("Enter your sign-in details.")
            user = self.repo.authenticate(role, identifier)
            if not user or not verify_password(password, user["password_hash"]):
                raise ValueError("The account details are not correct for this role.")
            self.app.login_success(role, user)
        except Exception as error:
            messagebox.showerror("Sign in / Register", str(error), parent=self)


class CustomerHome(BasePage):
    QUOTE = "Every ride is a new journey."
    def __init__(self, app):
        super().__init__(app)
        self.header("Welcome, " + self.user.get("full_name", "Customer"))
        card = self.card(padding=12); card.pack(fill="x", pady=(0, 18))
        image_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Images", "background.png")
        try:
            source = Image.open(image_path).convert("RGB")
            source = source.crop((0, 0, int(source.width * .52), source.height))
            source.thumbnail((390, 235), Image.Resampling.LANCZOS)
            self.hero_photo = ImageTk.PhotoImage(source)
            ttk.Label(card, image=self.hero_photo, style="Card.TLabel").pack(side="left", padx=(0, 18))
        except OSError:
            self.hero_photo = None
        welcome = ttk.Frame(card, style="Card.TFrame")
        welcome.pack(side="left", fill="both", expand=True, padx=10)
        ttk.Label(welcome, text="Your next ride starts here", style="CardTitle.TLabel").pack(anchor="w", pady=(16, 8))
        ttk.Label(welcome, text=f"“{self.QUOTE}”", style="Card.TLabel", font=("Segoe UI", 13, "italic")).pack(anchor="w", pady=(0, 8))
        ttk.Label(welcome, text="Choose a destination, check the shortest route and fare, then send a request to an available driver.", style="CardMuted.TLabel", wraplength=480).pack(anchor="w")
        actions = ttk.Frame(self); actions.pack(fill="x")
        for text, desc, command in [
            ("Book a taxi", "Choose pickup, destination, and vehicle.", app.show_booking),
            ("View bookings", "Review ride history and current status.", app.show_history),
            ("Profile", "Update your contact details or password.", app.show_profile),
            ("Payment history", "Pay for completed rides and view receipts.", app.show_payments)]:
            item = self.card(actions, 16); item.pack(side="left", fill="both", expand=True, padx=6)
            ttk.Label(item, text=text, style="CardTitle.TLabel").pack(anchor="w")
            ttk.Label(item, text=desc, style="CardMuted.TLabel", wraplength=190).pack(anchor="w", pady=(6, 15))
            self.nav_button(item, "Open", command, True).pack(anchor="w")
        ttk.Button(self, text="Log out", command=app.show_auth).pack(anchor="e", pady=20)
        self.after(400, self._check_completed_rides)

    def _check_completed_rides(self):
        try:
            for ride in self.repo.completed_unpaid(self.user["id"]):
                if ride["booking_id"] not in self.app.notified_completion_ids:
                    self.app.notified_completion_ids.add(ride["booking_id"])
                    should_pay = messagebox.askyesno(
                        "Trip completed",
                        f"Your trip #{ride['booking_id']} is complete. Rate your driver and continue to payment?",
                        parent=self,
                    )
                    if should_pay:
                        self.app.show_payments()
                    break
        except Exception:
            return


class BookingPage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.booking_id = None
        self.path = []
        self.distance = self.fare = None
        self.pickup = tk.StringVar(value=PLACES[0])
        self.destination = tk.StringVar(value=PLACES[1])
        self.vehicle = tk.StringVar(value="4 Wheeler")
        self.schedule = tk.StringVar(value="Immediate")
        self.ride_time = tk.StringVar()
        self.header("Book a taxi", "Select two places from the simulated map. Shortest route is calculated with Dijkstra’s algorithm.")
        body = ttk.Frame(self); body.pack(fill="both", expand=True)
        left = self.card(body, 16); left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = self.card(body, 12); right.pack(side="right", fill="both", expand=True, padx=(10, 0))
        ttk.Label(left, text="Trip details", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
        self._choice(left, "Pickup location", self.pickup, PLACES)
        self._choice(left, "Drop-off location", self.destination, PLACES)
        self._choice(left, "Vehicle type", self.vehicle, VEHICLE_TYPES)
        self._choice(left, "Ride time", self.schedule, ("Immediate", "Scheduled"))
        ttk.Label(left, text="Scheduled time (YYYY-MM-DD HH:MM)", style="Card.TLabel").pack(anchor="w", pady=(7, 3))
        time_entry = ttk.Entry(left, textvariable=self.ride_time)
        time_entry.pack(fill="x")
        time_entry.bind("<KeyRelease>", lambda _event: self.invalidate_quote())
        ttk.Label(left, text="Leave blank for an immediate ride.", style="CardMuted.TLabel").pack(anchor="w", pady=(3, 10))
        ttk.Button(left, text="Calculate fare", style="Accent.TButton", command=self.calculate).pack(fill="x", pady=(8, 5))
        ttk.Button(left, text="Confirm booking", command=self.confirm).pack(fill="x")
        self.result = ttk.Label(left, text="Choose a route and calculate the fare.", style="Card.TLabel", wraplength=360)
        self.result.pack(anchor="w", pady=(12, 0))
        ttk.Label(right, text="Simulated route map", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))
        ttk.Label(right, text="Select any two marked places. Distances use the project route table; this is not live GPS.", style="CardMuted.TLabel", wraplength=480).pack(anchor="w")
        self.map_label = ttk.Label(right, style="Card.TLabel", anchor="center")
        self.map_label.pack(fill="both", expand=True, pady=8)
        self.map_label.bind("<Configure>", self._render_map)
        self.map_route_label = ttk.Label(right, text="Shortest route appears here after fare calculation.", style="CardMuted.TLabel", wraplength=480)
        self.map_route_label.pack(anchor="w", pady=(0, 8))
        ttk.Label(right, text=f"Fare rate: Rs. {FARE_PER_KM} per kilometre", style="CardMuted.TLabel").pack(anchor="w")
        map_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Images", "Map.png")
        try:
            self.map_source = Image.open(map_path).convert("RGB")
            self.map_photo = None
            self.after(100, self._render_map)
        except OSError:
            self.map_source = None
            self.map_label.configure(text="Map.png was not found in the Images folder.")

    def _choice(self, parent, label, variable, values):
        ttk.Label(parent, text=label, style="Card.TLabel").pack(anchor="w", pady=(5, 3))
        widget = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        widget.pack(fill="x")
        widget.bind("<<ComboboxSelected>>", lambda _event: self.invalidate_quote())
        return widget

    def invalidate_quote(self):
        if getattr(self, "fare", None) is not None:
            self.distance = self.fare = None
            self.result.configure(text="Trip details changed. Calculate the fare again before confirming.")

    def _render_map(self, _event=None):
        if not getattr(self, "map_source", None) or not self.map_label.winfo_exists():
            return
        width = max(320, self.map_label.winfo_width())
        height = max(220, self.map_label.winfo_height())
        picture = self.map_source.copy()
        picture.thumbnail((width, height), Image.Resampling.LANCZOS)
        self.map_photo = ImageTk.PhotoImage(picture)
        self.map_label.configure(image=self.map_photo, text="")

    def calculate(self):
        try:
            if self.schedule.get() == "Scheduled":
                if not self.ride_time.get().strip(): raise ValueError("Enter the scheduled time in YYYY-MM-DD HH:MM format.")
                parsed = datetime.strptime(self.ride_time.get().strip(), "%Y-%m-%d %H:%M")
                if parsed <= datetime.now(): raise ValueError("Choose a future date and time.")
                ride_time = parsed.strftime("%Y-%m-%d %H:%M:%S")
            else:
                ride_time = None
            self.path, self.distance, self.fare = self.app.ride_service.calculate_fare(self.pickup.get(), self.destination.get())
            self.booking_id = self.app.ride_service.save_quote(self.user["id"], self.pickup.get(), self.destination.get(),
                self.vehicle.get(), self.schedule.get(), ride_time, self.distance, self.fare, self.booking_id)
            self.result.configure(text=f"Route: {' → '.join(self.path)}\nDistance: {self.distance:g} km\nEstimated fare: Rs. {self.fare:,.2f}\nQuote saved as booking #{self.booking_id}.")
            self.map_route_label.configure(text=f"Selected route: {' → '.join(self.path)}  •  {self.distance:g} km")
        except Exception as error:
            self.message_error(error)

    def confirm(self):
        if not self.booking_id or self.fare is None:
            messagebox.showwarning("Calculate first", "Calculate the fare before confirming the booking.", parent=self); return
        try:
            assigned = self.repo.confirm_booking(self.booking_id, self.user["id"])
            drivers = self.repo.get_available_drivers(self.vehicle.get())
            driver_text = "\n".join(f"{d['full_name']} • {d['vehicle_name']} • {d['vehicle_number']} ({d['vehicle_type']})" for d in drivers) or "No matching driver is currently available. The booking is saved as no-driver-found."
            if assigned:
                messagebox.showinfo("Booking sent", f"Booking #{self.booking_id} was offered to all available matching drivers. The first driver to accept gets the ride.\n\nAvailable drivers:\n{driver_text}", parent=self)
            else:
                messagebox.showinfo("Booking saved", f"No driver is available right now. Your booking is saved.\n\n{driver_text}", parent=self)
            self.app.show_history()
        except Exception as error:
            self.message_error(error)

    def apply_theme(self):
        super().apply_theme()
        self._render_map()


class HistoryPage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.header("Booking history", "Select a booking and open its details. The list refreshes when this page opens.")
        card = self.card(); card.pack(fill="both", expand=True)
        cols = ("booking_id", "created_at", "pickup", "destination", "driver_name", "fare", "status")
        self.tree = ttk.Treeview(card, columns=cols, show="headings", height=15)
        labels = {"booking_id":"Booking ID","created_at":"Date","pickup":"Pickup","destination":"Destination","driver_name":"Driver","fare":"Fare (Rs.)","status":"Status"}
        for col in cols: self.tree.heading(col, text=labels[col]); self.tree.column(col, width=145 if col in ("pickup","destination","driver_name") else 115)
        self.tree.pack(fill="both", expand=True)
        controls = ttk.Frame(card, style="Card.TFrame"); controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="View details", command=self.details).pack(side="right")
        ttk.Button(controls, text="Cancel pending ride", command=self.cancel).pack(side="right", padx=(0, 8))
        self._load()

    def _load(self):
        try:
            self.rows = self.repo.get_customer_bookings(self.user["id"])
            for row in self.rows:
                self.tree.insert("", "end", iid=str(row["booking_id"]), values=(row["booking_id"], row["created_at"], row["pickup"], row["destination"], row["driver_name"] or "—", f"{row['fare']:.2f}", row["status"].replace("_", " ").title()))
            for row in self.rows:
                if row["status"] == "driver_arriving" and row["booking_id"] not in self.app.notified_booking_ids:
                    self.app.notified_booking_ids.add(row["booking_id"])
                    messagebox.showinfo("Driver accepted", f"Your driver accepted booking #{row['booking_id']}. The taxi will arrive in about 5 minutes; please be ready.", parent=self)
        except Exception as error: self.message_error(error)

    def details(self):
        selected = self.tree.selection()
        if not selected: messagebox.showinfo("Select a booking", "Choose a booking first.", parent=self); return
        try:
            row = self.repo.booking_detail(int(selected[0]), self.user["id"])
            text = (f"Booking #{row['booking_id']}\nPickup: {row['pickup']}\nDestination: {row['destination']}\n"
                    f"Distance: {row['distance_km']} km\nFare: Rs. {row['fare']}\nStatus: {row['status']}\n"
                    f"Vehicle: {row['vehicle_name'] or 'Not assigned'} ({row['vehicle_number'] or '—'})\nDriver: {row['driver_name'] or 'Not assigned'}")
            messagebox.showinfo("Booking details", text, parent=self)
        except Exception as error: self.message_error(error)

    def cancel(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Select a booking", "Choose a booking first.", parent=self)
            return
        try:
            self.repo.cancel_booking(int(selected[0]), self.user["id"])
            messagebox.showinfo("Booking cancelled", "The pending ride has been cancelled.", parent=self)
            self.tree.delete(selected[0])
        except Exception as error:
            self.message_error(error)


class ProfilePage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.header("Profile", "Manage your account information.")
        card = self.card(); card.pack(anchor="n", fill="x", padx=70)
        try: row = self.repo.profile(self.user["id"])
        except Exception as error: self.message_error(error); return
        self.fields = {}
        for label,key in [("Username","full_name"),("Phone (+977)","phone"),("Email","email"),("Address","address")]:
            ttk.Label(card, text=label, style="Card.TLabel").pack(anchor="w", pady=(5,2))
            var=tk.StringVar(value=row.get(key) or ""); self.fields[key]=var
            ttk.Entry(card,textvariable=var).pack(fill="x",pady=(0,4))
        ttk.Label(card, text=f"Date joined: {row['created_at']}", style="CardMuted.TLabel").pack(anchor="w", pady=(6, 2))
        ttk.Button(card,text="Save profile",style="Accent.TButton",command=self.save).pack(anchor="e",pady=12)
        ttk.Separator(card).pack(fill="x",pady=8)
        ttk.Label(card,text="Change password",style="CardTitle.TLabel").pack(anchor="w")
        self.old=tk.StringVar(); self.new=tk.StringVar()
        ttk.Label(card,text="Current password",style="Card.TLabel").pack(anchor="w",pady=(5,2)); ttk.Entry(card,textvariable=self.old,show="*").pack(fill="x")
        ttk.Label(card,text="New password",style="Card.TLabel").pack(anchor="w",pady=(5,2)); ttk.Entry(card,textvariable=self.new,show="*").pack(fill="x")
        ttk.Button(card,text="Update password",command=self.change_password).pack(anchor="e",pady=10)

    def save(self):
        try:
            phone = normalize_phone(self.fields["phone"].get().strip())
            self.repo.update_profile(self.user["id"],self.fields["full_name"].get().strip(),phone,self.fields["email"].get().strip(),self.fields["address"].get().strip())
            self.user["full_name"]=self.fields["full_name"].get().strip()
            self.user["phone"]=phone
            self.user["email"]=self.fields["email"].get().strip()
            messagebox.showinfo("Profile", "Profile updated.", parent=self)
        except Exception as error: self.message_error(error)

    def change_password(self):
        try:
            if len(self.new.get()) < 6: raise ValueError("New password must have at least 6 characters.")
            if len(self.new.get().encode("utf-8")) > 72: raise ValueError("For bcrypt, use a password no longer than 72 bytes.")
            row=self.repo.authenticate(self.app.current_role,self.user.get("phone") or self.user.get("email"))
            if not row or not verify_password(self.old.get(),row["password_hash"]): raise ValueError("Current password is not correct.")
            self.repo.change_password(self.user["id"],hash_password(self.new.get()))
            messagebox.showinfo("Password", "Password updated.", parent=self)
            self.old.set(""); self.new.set("")
        except Exception as error: self.message_error(error)

class PaymentPage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.header("Payments and receipts", "Payments are recorded for completed demo rides. Online payment is a simulation only.")
        body=ttk.Frame(self); body.pack(fill="both",expand=True)
        left=self.card(body,14); left.pack(side="left",fill="both",expand=True,padx=(0,8))
        right=self.card(body,14); right.pack(side="right",fill="both",expand=True,padx=(8,0))
        ttk.Label(left,text="Completed rides to pay",style="CardTitle.TLabel").pack(anchor="w",pady=(0,8))
        self.open_tree=ttk.Treeview(left,columns=("id","route","fare"),show="headings",height=7)
        for col,title,width in [("id","Booking",75),("route","Route",220),("fare","Fare (Rs.)",95)]: self.open_tree.heading(col,text=title); self.open_tree.column(col,width=width)
        self.open_tree.pack(fill="x")
        self.open_tree.bind("<<TreeviewSelect>>",self._select)
        self.selected=None
        self.stars=tk.IntVar(value=5); self.comment=tk.StringVar()
        ttk.Label(left,text="Rate your driver (1–5 stars)",style="Card.TLabel").pack(anchor="w",pady=(12,3))
        ttk.Spinbox(left,from_=1,to=5,textvariable=self.stars,width=8).pack(anchor="w")
        ttk.Label(left,text="Comment",style="Card.TLabel").pack(anchor="w",pady=(8,3))
        ttk.Entry(left,textvariable=self.comment).pack(fill="x")
        buttons=ttk.Frame(left,style="Card.TFrame"); buttons.pack(fill="x",pady=12)
        ttk.Button(buttons,text="Pay cash",style="Accent.TButton",command=lambda:self.pay("cash")).pack(side="left",expand=True,fill="x",padx=(0,4))
        ttk.Button(buttons,text="Online demo payment",command=lambda:self.pay("online_demo")).pack(side="left",expand=True,fill="x",padx=(4,0))
        ttk.Label(left,text="No real card or bank information is collected.",style="CardMuted.TLabel").pack(anchor="w")
        ttk.Label(right,text="Payment history",style="CardTitle.TLabel").pack(anchor="w",pady=(0,8))
        self.pay_tree=ttk.Treeview(right,columns=("payment_id","receipt","date","booking","route","method","amount"),show="headings",height=12)
        for col,title,width in [("payment_id","Payment ID",75),("receipt","Receipt",100),("date","Paid at",125),("booking","Booking",70),("route","Route",150),("method","Method",90),("amount","Rs.",70)]: self.pay_tree.heading(col,text=title); self.pay_tree.column(col,width=width)
        self.pay_tree.pack(fill="both",expand=True)
        receipt_buttons=ttk.Frame(right,style="Card.TFrame"); receipt_buttons.pack(fill="x",pady=(8,0))
        ttk.Button(receipt_buttons,text="View receipt",command=lambda:self.show_receipt(False)).pack(side="right")
        ttk.Button(receipt_buttons,text="Download receipt",command=lambda:self.show_receipt(True)).pack(side="right",padx=(0,6))
        self._load()

    def _load(self):
        try:
            self.open_rows=self.repo.completed_unpaid(self.user["id"])
            for r in self.open_rows: self.open_tree.insert("","end",iid=str(r["booking_id"]),values=(r["booking_id"],f"{r['pickup']} → {r['destination']}",f"{r['fare']:.2f}"))
            self.payment_rows=self.repo.payment_history(self.user["id"])
            for r in self.payment_rows: self.pay_tree.insert("","end",iid=str(r["payment_id"]),values=(r["payment_id"],r["receipt_number"],r["paid_at"],r["booking_id"],f"{r['pickup']} → {r['destination']}",r["method"].replace("_demo"," demo"),f"{r['amount']:.2f}"))
        except Exception as error: self.message_error(error)

    def _select(self,_event=None):
        selected=self.open_tree.selection()
        self.selected=int(selected[0]) if selected else None

    def show_receipt(self, download):
        selected = self.pay_tree.selection()
        if not selected:
            messagebox.showinfo("Select payment", "Select a payment first.", parent=self)
            return
        try:
            r = self.repo.receipt_details(int(selected[0]), self.user["id"])
            receipt = ("TAXI BOOKING PAYMENT RECEIPT\n"
                f"Receipt: {r['receipt_number']}\nPayment ID: {r['payment_id']}\nBooking ID: {r['booking_id']}\n"
                f"Date/time: {r['paid_at']}\nCustomer: {r['customer_name']}\nDriver: {r['driver_name'] or '—'}\n"
                f"Pickup: {r['pickup']}\nDestination: {r['destination']}\nDistance: {r['distance_km']} km\n"
                f"Fare: Rs. {r['fare']}\nPayment method: {r['method'].replace('_demo', ' (demo)')}\n")
            if download:
                path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt",
                    initialfile=f"receipt_{r['receipt_number']}.txt", filetypes=[("Text receipt", "*.txt")])
                if not path:
                    return
                with open(path, "w", encoding="utf-8") as receipt_file:
                    receipt_file.write(receipt)
                messagebox.showinfo("Receipt saved", f"Receipt saved to:\n{path}", parent=self)
            else:
                messagebox.showinfo("Payment receipt", receipt, parent=self)
        except Exception as error:
            self.message_error(error)

    def pay(self,method):
        if not self.selected:
            messagebox.showinfo("Select a ride","Select a completed ride first.",parent=self); return
        row=next((r for r in self.open_rows if r["booking_id"]==self.selected),None)
        if not row: return
        try:
            if not row["driver_id"]: raise ValueError("This ride has no assigned driver to rate.")
            if not self.comment.get().strip(): raise ValueError("Please enter a short driver comment before payment.")
            self.repo.save_rating(self.selected,self.user["id"],row["driver_id"],int(self.stars.get()),self.comment.get().strip())
            receipt=self.repo.record_payment(self.selected,row["fare"],method)
            messagebox.showinfo("Payment receipt",f"Thank you for using Taxi Booking!\n\nReceipt: {receipt}\nBooking: #{self.selected}\nAmount: Rs. {row['fare']}\nMethod: {method.replace('_demo',' online demo').title()}",parent=self)
            self.app.show_payments()
        except Exception as error: self.message_error(error)


class DriverPage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.driver_id=self.repo.driver_id_for_user(self.user["id"])
        self.header("Driver dashboard", "Review incoming ride requests and update your active trip.")
        if not self.driver_id:
            ttk.Label(self,text="Driver profile was not found.").pack(anchor="w"); return
        notebook=ttk.Notebook(self); notebook.pack(fill="both",expand=True)
        offers_tab=ttk.Frame(notebook,padding=12); rides_tab=ttk.Frame(notebook,padding=12); profile_tab=ttk.Frame(notebook,padding=22)
        notebook.add(offers_tab,text="Ride requests"); notebook.add(rides_tab,text="Active rides"); notebook.add(profile_tab,text="Earnings & profile")
        self.offers=ttk.Treeview(offers_tab,columns=("id","route","vehicle","fare","time"),show="headings",height=13)
        for c,t,w in [("id","Booking",80),("route","Route",280),("vehicle","Type",100),("fare","Fare (Rs.)",110),("time","Ride time",170)]: self.offers.heading(c,text=t); self.offers.column(c,width=w)
        self.offers.pack(fill="both",expand=True)
        self.offer_notice = ttk.Label(offers_tab, text="No matching ride requests are currently available. Use Refresh to check again.", style="Muted.TLabel")
        row=ttk.Frame(offers_tab); row.pack(fill="x",pady=8)
        ttk.Button(row,text="Accept request",style="Accent.TButton",command=lambda:self.respond(True)).pack(side="left",padx=(0,6))
        ttk.Button(row,text="Reject request",command=lambda:self.respond(False)).pack(side="left")
        self.rides=ttk.Treeview(rides_tab,columns=("id","customer","route","fare","status"),show="headings",height=13)
        for c,t,w in [("id","Booking",85),("customer","Customer",160),("route","Route",260),("fare","Fare (Rs.)",110),("status","Status",145)]: self.rides.heading(c,text=t); self.rides.column(c,width=w)
        self.rides.pack(fill="both",expand=True)
        row2=ttk.Frame(rides_tab); row2.pack(fill="x",pady=8)
        ttk.Button(row2,text="Start trip",command=lambda:self.set_status("in_progress")).pack(side="left",padx=(0,6))
        ttk.Button(row2,text="Complete trip",style="Accent.TButton",command=lambda:self.set_status("completed")).pack(side="left")
        self.profile_tab = profile_tab
        self._load_driver_summary()
        self.load()

    def _load_driver_summary(self):
        try:
            profile, stats = self.repo.driver_profile_and_stats(self.driver_id)
            if not profile:
                ttk.Label(self.profile_tab, text="Driver profile was not found.").pack(anchor="w")
                return
            ttk.Label(self.profile_tab, text="Driver profile", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
            for label, value in [("Username", profile["full_name"]), ("Phone", profile["phone"]),
                ("Email", profile["email"]), ("Licence", profile["licence_number"]),
                ("Vehicle", f"{profile['vehicle_name']} • {profile['vehicle_number']} • {profile['vehicle_type']}"),
                ("Availability", profile["availability"].title()),
                ("Completed ride earnings", f"Rs. {stats['earnings']:.2f}"),
                ("Driver rating", f"{stats['average_rating']:.1f} / 5 ({stats['rating_count']} ratings)")]:
                line = ttk.Frame(self.profile_tab); line.pack(fill="x", pady=5)
                ttk.Label(line, text=label, width=24).pack(side="left", anchor="w")
                ttk.Label(line, text=value, style="CardTitle.TLabel").pack(side="left", anchor="w")
        except Exception as error:
            self.message_error(error)

    def load(self):
        for tree in (self.offers,self.rides):
            for item in tree.get_children(): tree.delete(item)
        try:
            offers = self.repo.get_driver_offers(self.driver_id)
            if offers:
                self.offer_notice.pack_forget()
            else:
                self.offer_notice.pack(before=self.offers, fill="x", pady=6)
            for r in offers:
                self.offers.insert("","end",iid=str(r["offer_id"]),values=(r["booking_id"],f"{r['pickup']} → {r['destination']}",r["vehicle_type"],f"{r['fare']:.2f}",r["ride_time"] or r["ride_schedule"]))
            for r in self.repo.get_driver_rides(self.driver_id):
                self.rides.insert("","end",iid=str(r["booking_id"]),values=(r["booking_id"],r["customer_name"],f"{r['pickup']} → {r['destination']}",f"{r['fare']:.2f}",r["status"].replace("_"," ").title()))
        except Exception as error: self.message_error(error)

    def respond(self,accept):
        selected=self.offers.selection()
        if not selected: messagebox.showinfo("Select request","Choose a ride request first.",parent=self); return
        try:
            self.repo.respond_to_offer(int(selected[0]),self.driver_id,accept)
            if accept: messagebox.showinfo("Ride accepted","Ride accepted. The customer will be told the taxi should arrive in about 5 minutes.",parent=self)
            else: messagebox.showinfo("Request declined","Your offer was declined. Other matching drivers can still accept this ride.",parent=self)
            self.load()
        except Exception as error: self.message_error(error)

    def set_status(self,status):
        selected=self.rides.selection()
        if not selected: messagebox.showinfo("Select ride","Choose an active ride first.",parent=self); return
        try:
            self.repo.update_ride_status(int(selected[0]),self.driver_id,status)
            if status=="completed": messagebox.showinfo("Trip complete","Trip marked complete. The customer can rate the driver and pay.",parent=self)
            self.load()
        except Exception as error: self.message_error(error)


class AddDriverDialog(tk.Toplevel):
    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo=repo
        self.title("Add driver")
        self.geometry("410x600")
        self.transient(parent); self.grab_set()
        self.vars={}
        fields=[("Full name","name"),("Phone (+977)","phone"),("Email","email"),("Temporary password","password"),
                ("Licence number","licence"),("Vehicle name","vehicle"),("Vehicle number","vehicle_number")]
        box=ttk.Frame(self,padding=22); box.pack(fill="both",expand=True)
        ttk.Label(box,text="Add driver account",style="CardTitle.TLabel").pack(anchor="w",pady=(0,8))
        for label,key in fields:
            ttk.Label(box,text=label).pack(anchor="w",pady=(5,2))
            var=tk.StringVar(value="+977" if key=="phone" else ""); self.vars[key]=var
            ttk.Entry(box,textvariable=var,show="*" if key=="password" else "").pack(fill="x")
        ttk.Label(box,text="Vehicle type").pack(anchor="w",pady=(6,2))
        self.vars["vehicle_type"]=tk.StringVar(value="4 Wheeler")
        ttk.Combobox(box,textvariable=self.vars["vehicle_type"],values=VEHICLE_TYPES,state="readonly").pack(fill="x")
        ttk.Button(box,text="Save driver",style="Accent.TButton",command=self.save).pack(fill="x",pady=14)

    def save(self):
        d={k:v.get().strip() for k,v in self.vars.items()}
        try:
            required=("name","phone","email","password","licence","vehicle","vehicle_number")
            if any(not d[k] for k in required): raise ValueError("Complete all driver fields.")
            self.repo.add_driver_by_admin(d["name"],normalize_phone(d["phone"]),d["email"],hash_password(d["password"]),d["licence"],d["vehicle"],d["vehicle_number"],d["vehicle_type"])
            messagebox.showinfo("Driver added","Driver account created.",parent=self); self.destroy()
        except Exception as error: messagebox.showerror("Could not add driver",str(error),parent=self)


class AdminPage(BasePage):
    def __init__(self, app):
        super().__init__(app)
        self.header("Admin dashboard", "Manage demo accounts, driver records, bookings, and recorded revenue.")
        self.stat_vars = {key: tk.StringVar(value=label) for key, label in [
            ("users", "Total users: 0"), ("drivers", "Total drivers: 0"),
            ("bookings", "Total bookings: 0"), ("revenue", "Total revenue: Rs. 0.00")
        ]}
        stats_row=ttk.Frame(self); stats_row.pack(fill="x",pady=(0,10))
        for key in ("users","drivers","bookings","revenue"):
            stat_card=ttk.Frame(stats_row,style="Card.TFrame",padding=12); stat_card.pack(side="left",fill="x",expand=True,padx=4)
            ttk.Label(stat_card,textvariable=self.stat_vars[key],style="CardTitle.TLabel").pack(anchor="w")
        self.tabs=ttk.Notebook(self); self.tabs.pack(fill="both",expand=True)
        self.user_tree=self._make_tab("Users",[("id","ID",70),("name","Name",200),("phone","Phone",150),("email","Email",230),("created","Created",160)])
        self.driver_tree=self._make_tab("Drivers",[("id","Driver ID",75),("name","Name",150),("phone","Phone",130),("vehicle","Vehicle",140),("number","Vehicle No.",120),("type","Type",100),("availability","Availability",110)])
        self.booking_tree=self._make_tab("Bookings",[("id","ID",65),("customer","Customer",140),("route","Route",230),("fare","Fare",100),("status","Status",140),("driver","Driver",140)])
        controls=ttk.Frame(self); controls.pack(fill="x",pady=9)
        ttk.Button(controls,text="Add driver",command=self.add_driver).pack(side="left",padx=(0,5))
        ttk.Button(controls,text="Remove selected driver",command=self.remove_driver).pack(side="left",padx=5)
        self.status_var=tk.StringVar(value="completed")
        ttk.Combobox(controls,textvariable=self.status_var,values=("pending","accepted","driver_arriving","in_progress","completed","cancelled"),state="readonly",width=18).pack(side="left",padx=(15,5))
        ttk.Button(controls,text="Update selected booking status",command=self.update_booking).pack(side="left")
        self.load()

    def _make_tab(self,title,columns):
        frame=ttk.Frame(self.tabs,padding=10); self.tabs.add(frame,text=title)
        tree=ttk.Treeview(frame,columns=[c[0] for c in columns],show="headings")
        for key,label,width in columns: tree.heading(key,text=label); tree.column(key,width=width)
        tree.pack(fill="both",expand=True)
        return tree

    def load(self):
        for tree in (self.user_tree,self.driver_tree,self.booking_tree):
            for item in tree.get_children(): tree.delete(item)
        try:
            summary=self.repo.admin_summary()
            self.stat_vars["users"].set(f"Total users: {summary['total_users']}")
            self.stat_vars["drivers"].set(f"Total drivers: {summary['total_drivers']}")
            self.stat_vars["bookings"].set(f"Total bookings: {summary['total_bookings']}")
            self.stat_vars["revenue"].set(f"Total revenue: Rs. {summary['total_revenue']:,.2f}")
            for r in self.repo.admin_users(): self.user_tree.insert("","end",iid=str(r["user_id"]),values=(r["user_id"],r["full_name"],r["phone"],r["email"],r["created_at"]))
            for r in self.repo.admin_drivers(): self.driver_tree.insert("","end",iid=str(r["driver_id"]),values=(r["driver_id"],r["full_name"],r["phone"],r["vehicle_name"],r["vehicle_number"],r["vehicle_type"],r["availability"]))
            for r in self.repo.admin_bookings(): self.booking_tree.insert("","end",iid=str(r["booking_id"]),values=(r["booking_id"],r["customer_name"],f"{r['pickup']} → {r['destination']}",f"{r['fare']:.2f}",r["status"],r["driver_name"] or "—"))
        except Exception as error: self.message_error(error)

    def add_driver(self):
        dialog=AddDriverDialog(self,self.repo)
        self.wait_window(dialog)
        self.load()

    def remove_driver(self):
        selected=self.driver_tree.selection()
        if not selected: messagebox.showinfo("Select driver","Select a driver row first.",parent=self); return
        if not messagebox.askyesno("Remove driver","Remove this driver account?",parent=self): return
        try: self.repo.remove_driver(int(selected[0])); self.load()
        except Exception as error: self.message_error(error)

    def update_booking(self):
        selected=self.booking_tree.selection()
        if not selected: messagebox.showinfo("Select booking","Select a booking row first.",parent=self); return
        try: self.repo.admin_update_booking(int(selected[0]),self.status_var.get()); self.load()
        except Exception as error: self.message_error(error)
