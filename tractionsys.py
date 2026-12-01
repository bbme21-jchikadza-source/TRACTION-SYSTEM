import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import threading
import queue
import time
import csv
from datetime import datetime


# =========================================================
# SERIAL SETTINGS
# =========================================================
BAUD_RATE = 115200
DEFAULT_PORT = "COM3"  # Change this to your Arduino port.
LOAD_THRESHOLD_G = 0.5
FORCE_TOLERANCE_G = 1.0


class TractionDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Digital Traction Monitoring Dashboard")
        self.root.geometry("1000x720")
        self.root.minsize(800, 600)
        self.configure_theme()

        self.serial_connection = None
        self.serial_thread = None
        self.stop_event = threading.Event()
        self.message_queue = queue.Queue()

        self.connected = False
        self.no_load_time = 0
        self.on_load_time = 0
        self.load_state = "UNKNOWN"
        self.last_timing_update = None

        self.last_force = None
        self.last_target_force = None
        self.last_angle = None
        self.last_buzzer = "UNKNOWN"

        self.log_records = []

        self.build_gui()
        self.root.after(100, self.process_serial_queue)
        self.root.protocol("WM_DELETE_WINDOW", self.close_application)

    # =====================================================
    # GUI
    # =====================================================
    def configure_theme(self):
        self.colors = {
            "background": "#F1F5FB",
            "surface": "#FFFFFF",
            "text": "#172554",
            "muted": "#64748B",
            "border": "#D8E2F0",
            "blue": "#2563EB",
            "blue_active": "#1D4ED8",
            "teal": "#0F766E",
            "teal_active": "#115E59",
            "red": "#B91C1C",
            "red_active": "#991B1B",
            "indigo": "#4F46E5",
            "purple": "#7C3AED",
            "orange": "#C2410C",
            "green": "#15803D",
            "log_background": "#111827",
            "log_text": "#D1FAE5",
        }

        self.root.configure(bg=self.colors["background"])
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("TFrame", background=self.colors["background"])
        style.configure(
            "TLabel",
            background=self.colors["surface"],
            foreground=self.colors["text"],
        )
        style.configure(
            "Title.TLabel",
            background=self.colors["background"],
            foreground=self.colors["blue"],
            font=("Arial", 18, "bold"),
        )
        style.configure(
            "TLabelframe",
            background=self.colors["surface"],
            bordercolor=self.colors["border"],
            relief="solid",
            borderwidth=1,
        )
        style.configure(
            "TLabelframe.Label",
            background=self.colors["surface"],
            foreground=self.colors["indigo"],
            font=("Arial", 10, "bold"),
        )
        style.configure(
            "Card.TFrame",
            background=self.colors["surface"],
        )
        style.configure(
            "CardTitle.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["muted"],
            font=("Arial", 10),
        )
        style.configure(
            "Metric.TLabel",
            background=self.colors["surface"],
            foreground=self.colors["text"],
            font=("Arial", 15, "bold"),
        )
        for name, color in (
            ("Blue", "blue"),
            ("Teal", "teal"),
            ("Indigo", "indigo"),
            ("Purple", "purple"),
            ("Orange", "orange"),
            ("Green", "green"),
        ):
            style.configure(
                f"Metric.{name}.TLabel",
                background=self.colors["surface"],
                foreground=self.colors[color],
                font=("Arial", 15, "bold"),
            )
        style.configure(
            "TButton",
            background="#E2E8F0",
            foreground=self.colors["text"],
            padding=(10, 6),
            borderwidth=0,
            font=("Arial", 9, "bold"),
        )
        style.map(
            "TButton",
            background=[("active", "#CBD5E1"), ("disabled", "#E2E8F0")],
            foreground=[("disabled", "#94A3B8")],
        )
        for name, color, active in (
            ("Accent", "blue", "blue_active"),
            ("Success", "teal", "teal_active"),
            ("Danger", "red", "red_active"),
        ):
            style.configure(
                f"{name}.TButton",
                background=self.colors[color],
                foreground="#FFFFFF",
            )
            style.map(
                f"{name}.TButton",
                background=[
                    ("active", self.colors[active]),
                    ("disabled", "#CBD5E1"),
                ],
                foreground=[("disabled", "#F8FAFC")],
            )
        style.configure(
            "TEntry",
            fieldbackground=self.colors["surface"],
            foreground=self.colors["text"],
            padding=5,
        )
        style.configure(
            "TScrollbar",
            background="#CBD5E1",
            troughcolor=self.colors["background"],
            bordercolor=self.colors["background"],
            arrowcolor=self.colors["muted"],
        )

    def build_gui(self):
        title = ttk.Label(
            self.root,
            text="DIGITAL TRACTION MONITORING SYSTEM",
            style="Title.TLabel",
        )
        title.pack(pady=12)

        connection_frame = ttk.LabelFrame(
            self.root, text="Arduino Connection", padding=10
        )
        connection_frame.pack(fill="x", padx=15, pady=5)

        ttk.Label(connection_frame, text="COM Port:").pack(
            side="left", padx=5
        )

        self.port_entry = ttk.Entry(connection_frame, width=12)
        self.port_entry.insert(0, DEFAULT_PORT)
        self.port_entry.pack(side="left", padx=5)

        self.connect_button = ttk.Button(
            connection_frame,
            text="Connect",
            style="Accent.TButton",
            command=self.connect_serial
        )
        self.connect_button.pack(side="left", padx=5)

        self.disconnect_button = ttk.Button(
            connection_frame,
            text="Disconnect",
            style="Danger.TButton",
            command=self.disconnect_serial,
            state="disabled"
        )
        self.disconnect_button.pack(side="left", padx=5)

        self.connection_status = ttk.Label(
            connection_frame,
            text="Disconnected",
            foreground="red"
        )
        self.connection_status.pack(side="left", padx=15)

        # Live measurements
        measurements = ttk.LabelFrame(
            self.root, text="Live Measurements", padding=10
        )
        measurements.pack(fill="x", padx=15, pady=5)

        self.mass_label = self.create_value_label(
            measurements, "Measured Force", "0.0 g", 0, 0
        )
        self.target_label = self.create_value_label(
            measurements, "Target Force", "0.0 g", 0, 1
        )
        self.lower_label = self.create_value_label(
            measurements, "Lower Limit", "0.0 g", 0, 2
        )
        self.upper_label = self.create_value_label(
            measurements, "Upper Limit", "0.0 g", 0, 3
        )
        self.angle_label = self.create_value_label(
            measurements, "Encoder Angle", "0.0 deg", 1, 0
        )
        self.buzzer_label = self.create_value_label(
            measurements, "Buzzer", "OFF", 1, 1
        )
        self.force_status_label = self.create_value_label(
            measurements, "Force Status", "Waiting", 1, 2
        )

        # Timers
        timer_frame = ttk.LabelFrame(
            self.root, text="Load / No-Load Timing", padding=10
        )
        timer_frame.pack(fill="x", padx=15, pady=5)

        self.no_load_label = self.create_value_label(
            timer_frame, "Total No-Load Time", "00:00:00", 0, 0
        )
        self.on_load_label = self.create_value_label(
            timer_frame, "Total Load-Detected Time", "00:00:00", 0, 1
        )
        self.state_label = self.create_value_label(
            timer_frame, "Current State", "UNKNOWN", 0, 2
        )

        ttk.Label(
            timer_frame,
            text=f"Load is detected at {LOAD_THRESHOLD_G:.1f} g or above.",
            font=("Arial", 9, "italic")
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=8)

        # Event log
        log_frame = ttk.LabelFrame(
            self.root, text="System Logs and Events", padding=8
        )
        log_frame.pack(fill="both", expand=True, padx=15, pady=5)

        self.log_text = tk.Text(
            log_frame,
            height=14,
            wrap="word",
            state="disabled",
            font=("Consolas", 9),
            bg=self.colors["log_background"],
            fg=self.colors["log_text"],
            insertbackground=self.colors["surface"],
            selectbackground=self.colors["blue"],
            relief="flat",
            padx=8,
            pady=8,
        )
        self.log_text.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            log_frame, command=self.log_text.yview
        )
        scrollbar.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=scrollbar.set)

        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill="x")

        ttk.Button(
            bottom_frame,
            text="Save Logs to CSV",
            style="Success.TButton",
            command=self.save_logs
        ).pack(side="left", padx=5)

        ttk.Button(
            bottom_frame,
            text="Clear Displayed Logs",
            command=self.clear_logs
        ).pack(side="left", padx=5)

        ttk.Button(
            bottom_frame,
            text="Exit",
            style="Danger.TButton",
            command=self.close_application
        ).pack(side="right", padx=5)

    def create_value_label(self, parent, title, initial, row, column):
        frame = ttk.Frame(parent, padding=8, style="Card.TFrame")
        frame.grid(row=row, column=column, sticky="nsew")

        parent.grid_columnconfigure(column, weight=1)

        ttk.Label(frame, text=title, style="CardTitle.TLabel").pack(
            anchor="w"
        )

        metric_colors = {
            "Measured Force": "Teal",
            "Target Force": "Blue",
            "Lower Limit": "Indigo",
            "Upper Limit": "Indigo",
            "Encoder Angle": "Orange",
            "Buzzer": "Purple",
            "Force Status": "Green",
            "Total No-Load Time": "Teal",
            "Total Load-Detected Time": "Blue",
            "Current State": "Purple",
        }
        metric_style = (
            f"Metric.{metric_colors[title]}.TLabel"
            if title in metric_colors
            else "Metric.TLabel"
        )

        value = ttk.Label(
            frame,
            text=initial,
            style=metric_style,
        )
        value.pack(anchor="w")

        return value

    # =====================================================
    # SERIAL CONNECTION
    # =====================================================
    def connect_serial(self):
        port = self.port_entry.get().strip()

        if not port:
            messagebox.showerror("Error", "Enter the Arduino COM port.")
            return

        try:
            self.serial_connection = serial.Serial(
                port=port,
                baudrate=BAUD_RATE,
                timeout=1
            )

            # Arduino Uno normally resets when serial opens.
            time.sleep(2)
            self.serial_connection.reset_input_buffer()

            self.last_timing_update = None
            self.stop_event.clear()
            self.connected = True

            self.serial_thread = threading.Thread(
                target=self.read_serial,
                daemon=True
            )
            self.serial_thread.start()

            self.connection_status.config(
                text=f"Connected: {port}", foreground="green"
            )
            self.connect_button.config(state="disabled")
            self.disconnect_button.config(state="normal")
            self.port_entry.config(state="disabled")

            self.add_log(f"Connected to Arduino on {port}")

        except Exception as error:
            messagebox.showerror(
                "Connection Error",
                f"Could not connect to {port}.\n\n{error}\n\n"
                "Check the COM port and close Arduino Serial Monitor."
            )

    def disconnect_serial(self):
        self.stop_event.set()
        self.connected = False
        self.last_timing_update = None

        if self.serial_connection is not None:
            try:
                self.serial_connection.close()
            except Exception:
                pass

        self.serial_connection = None

        self.connection_status.config(
            text="Disconnected", foreground="red"
        )
        self.connect_button.config(state="normal")
        self.disconnect_button.config(state="disabled")
        self.port_entry.config(state="normal")

        self.add_log("Disconnected from Arduino")

    def read_serial(self):
        while not self.stop_event.is_set():
            try:
                if self.serial_connection is None:
                    break

                line = self.serial_connection.readline().decode(
                    "utf-8", errors="replace"
                ).strip()

                if line:
                    self.message_queue.put(line)

            except Exception as error:
                self.message_queue.put(
                    f"ERROR: Serial connection lost: {error}"
                )
                break

    # =====================================================
    # PROCESS SERIAL DATA
    # =====================================================
    def process_serial_queue(self):
        while not self.message_queue.empty():
            line = self.message_queue.get()

            self.add_log(line)
            self.parse_data(line)

        self.root.after(100, self.process_serial_queue)

    @staticmethod
    def parse_force_value(value, default_unit):
        value = value.strip().lower()
        if value.endswith("kg"):
            return float(value[:-2].strip()) * 1000.0
        if value.endswith("g"):
            return float(value[:-1].strip())

        multiplier = 1000.0 if default_unit == "kg" else 1.0
        return float(value) * multiplier

    def parse_data(self, line):
        # Parse the timer line from Arduino.
        if line.startswith("NoLoadMs:"):
            try:
                parts = [part.strip() for part in line.split("|")]

                for part in parts:
                    if part.startswith("NoLoadMs:"):
                        self.no_load_time = int(
                            part.split(":", 1)[1].strip()
                        )

                    elif part.startswith("OnLoadMs:"):
                        self.on_load_time = int(
                            part.split(":", 1)[1].strip()
                        )

                    elif part.startswith("State:"):
                        self.load_state = part.split(":", 1)[1].strip()

                self.no_load_label.config(
                    text=self.format_duration(self.no_load_time)
                )
                self.on_load_label.config(
                    text=self.format_duration(self.on_load_time)
                )
                self.state_label.config(text=self.load_state)

            except (ValueError, IndexError):
                self.add_log("WARNING: Could not parse timer data.")

            return

        # Firmware format: Count: n | Angle: n deg | Force: n / n g
        if line.startswith("Count:"):
            try:
                parts = [part.strip() for part in line.split("|")]

                for part in parts:
                    if part.startswith("Angle:"):
                        self.last_angle = float(
                            part.split(":", 1)[1]
                            .replace("deg", "")
                            .replace("°", "")
                            .strip()
                        )

                    elif part.startswith("Force:"):
                        measured, target = part.split(":", 1)[1].split(
                            "/", 1
                        )
                        default_unit = (
                            "kg" if target.strip().lower().endswith("kg")
                            else "g"
                        )
                        self.last_force = self.parse_force_value(
                            measured, default_unit
                        )
                        self.last_target_force = self.parse_force_value(
                            target, default_unit
                        )

                if self.last_angle is not None:
                    self.angle_label.config(
                        text=f"{self.last_angle:.1f} deg"
                    )

                if self.last_force is not None:
                    self.mass_label.config(
                        text=f"{self.last_force:.1f} g"
                    )

                if self.last_target_force is not None:
                    self.target_label.config(
                        text=f"{self.last_target_force:.1f} g"
                    )

                if self.last_force is not None:
                    self.update_load_timing(self.last_force)

                self.update_force_status()

            except (ValueError, IndexError):
                self.add_log("WARNING: Could not parse measurement data.")

            return

        # Parse mass, target, limits, encoder angle, and buzzer.
        if line.startswith("Mass:"):
            try:
                parts = [part.strip() for part in line.split("|")]

                for part in parts:
                    if part.startswith("Mass:"):
                        self.last_force = self.parse_force_value(
                            part.split(":", 1)[1], "kg"
                        )

                    elif part.startswith("Target:"):
                        self.last_target_force = self.parse_force_value(
                            part.split(":", 1)[1], "kg"
                        )

                    elif part.startswith("Lower:"):
                        lower = self.parse_force_value(
                            part.split(":", 1)[1], "kg"
                        )
                        self.lower_label.config(
                            text=f"{lower:.1f} g"
                        )

                    elif part.startswith("Upper:"):
                        upper = self.parse_force_value(
                            part.split(":", 1)[1], "kg"
                        )
                        self.upper_label.config(
                            text=f"{upper:.1f} g"
                        )

                    elif part.startswith("Angle:"):
                        self.last_angle = float(
                            part.split(":", 1)[1]
                            .replace("deg", "")
                            .replace("°", "")
                            .strip()
                        )

                    elif part.startswith("Buzzer:"):
                        self.last_buzzer = part.split(
                            ":", 1
                        )[1].strip()

                if self.last_force is not None:
                    self.mass_label.config(
                        text=f"{self.last_force:.1f} g"
                    )

                if self.last_target_force is not None:
                    self.target_label.config(
                        text=f"{self.last_target_force:.1f} g"
                    )

                if self.last_force is not None:
                    self.update_load_timing(self.last_force)

                if self.last_angle is not None:
                    self.angle_label.config(
                        text=f"{self.last_angle:.1f} deg"
                    )

                self.buzzer_label.config(text=self.last_buzzer)

                self.update_force_status()

            except (ValueError, IndexError):
                self.add_log("WARNING: Could not parse measurement data.")

        # Arduino events are already displayed in the log.
        # This branch can be used to add special handling later.
        elif line.startswith("EVENT:"):
            pass

    def update_force_status(self):
        if self.last_target_force is None:
            return

        if self.last_target_force <= 0.0:
            lower_limit = 0.0
            upper_limit = 0.0
        else:
            lower_limit = max(
                0.0, self.last_target_force - FORCE_TOLERANCE_G
            )
            upper_limit = self.last_target_force + FORCE_TOLERANCE_G

        self.lower_label.config(text=f"{lower_limit:.1f} g")
        self.upper_label.config(text=f"{upper_limit:.1f} g")

        if self.last_target_force <= 0.0:
            status = "TARGET ZERO"
        elif self.last_force is None:
            return
        elif self.last_force < lower_limit:
            status = "LOW FORCE"
        elif self.last_force > upper_limit:
            status = "HIGH FORCE"
        else:
            status = "WITHIN LIMITS"

        self.force_status_label.config(text=status)

    def update_load_timing(self, measured_force):
        now = time.monotonic()
        if self.last_timing_update is not None:
            elapsed_ms = int(
                (now - self.last_timing_update) * 1000
            )
            if self.load_state == "LOAD":
                self.on_load_time += elapsed_ms
            elif self.load_state == "NO LOAD":
                self.no_load_time += elapsed_ms

        self.load_state = (
            "LOAD" if measured_force >= LOAD_THRESHOLD_G else "NO LOAD"
        )
        self.last_timing_update = now

        self.no_load_label.config(
            text=self.format_duration(self.no_load_time)
        )
        self.on_load_label.config(
            text=self.format_duration(self.on_load_time)
        )
        self.state_label.config(text=self.load_state)

    # =====================================================
    # LOGGING AND TIME FORMATTING
    # =====================================================
    @staticmethod
    def format_duration(milliseconds):
        total_seconds = max(0, milliseconds // 1000)

        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def add_log(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        full_message = f"[{timestamp}] {message}"

        self.log_text.config(state="normal")
        self.log_text.insert("end", full_message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

        self.log_records.append([timestamp, message])

    def clear_logs(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

        # This clears the displayed/exported event history,
        # but does not reset Arduino's accumulated timers.
        self.log_records.clear()

    def save_logs(self):
        filename = filedialog.asksaveasfilename(
            title="Save System Logs",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )

        if not filename:
            return

        try:
            with open(
                filename, "w", newline="", encoding="utf-8"
            ) as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["Timestamp", "Message"])
                writer.writerows(self.log_records)

            messagebox.showinfo(
                "Saved",
                f"Logs saved successfully:\n{filename}"
            )

        except Exception as error:
            messagebox.showerror(
                "Save Error", f"Could not save the logs:\n{error}"
            )

    # =====================================================
    # CLOSE APPLICATION
    # =====================================================
    def close_application(self):
        self.disconnect_serial()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = TractionDashboard(root)
    root.mainloop()