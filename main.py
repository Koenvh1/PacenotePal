import os
import threading
import time
import tkinter as tk
from tkinter import ttk

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from pycaw import pycaw
import yaml

import util
from acrally import ACRally
from editor import Editor


class Main:
    root = None
    stages = None
    voices = None
    call_earliness = None
    acrally = None
    btn_start = None
    btn_stop = None
    config = None


    def on_button_start(self):
        self.acrally = ACRally(
            str(self.stages.get()),
            self.config.get("voice", "English"),
            float(self.config.get("call_distance", 3.0)),
            int(self.config.get("calls_ahead", 4)),
            float(self.config.get("call_speed_multiplier", 1.0)),
        )
        self.acrally.start()
        self.btn_start["state"] = "disabled"
        self.btn_stop["state"] = "normal"


    def on_button_exit(self):
        if self.acrally:
            self.acrally.exit()
        self.btn_start["state"] = "normal"
        self.btn_stop["state"] = "disabled"

    def on_button_distance(self):
        distance_window = tk.Toplevel(self.root)
        distance_window.title("Odometer")
        distance_window.iconbitmap(util.resource_path("icon.ico"))
        distance_window.geometry("200x100")
        distance_window.attributes("-topmost", True)
        distance_var = tk.StringVar()
        distance_var.set("----")
        distance_label = ttk.Label(distance_window, textvariable=distance_var, font=("sans-serif", 40))
        distance_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        stop = False

        def retrieve_distance():
            nonlocal stop
            while not stop:
                if self.acrally:
                    if distance := self.acrally.get_distance():
                        distance_var.set(str(int(distance)))
                    else:
                        distance_var.set("----")
                time.sleep(0.05)

        def on_close():
            nonlocal stop
            stop = True
            distance_window.destroy()

        worker = threading.Thread(target=retrieve_distance, daemon=True)
        worker.start()
        distance_window.protocol("WM_DELETE_WINDOW", on_close)

    def on_button_pacenotes(self):
        editor = Editor()
        editor.main()

    def on_button_settings(self):
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.iconbitmap(util.resource_path("icon.ico"))
        settings_window.geometry("280x640")

        settings_frame = ttk.Frame(settings_window)
        settings_frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(settings_frame, text="Voice").grid(column=0, row=0, padx=5, pady=5)
        voice_var = tk.StringVar(value=self.config.get("voice", "English"))
        voice_combo = ttk.Combobox(settings_frame, values=[x.strip() for x in os.listdir("voices")], textvariable=voice_var)
        voice_combo.grid(column=1, row=0, padx=5, pady=5)

        ttk.Label(settings_frame, text="Call distance").grid(column=0, row=1, padx=5, pady=5)
        call_distance_var = tk.DoubleVar(value=self.config.get("call_distance", 3.0))
        call_distance_spinbox = ttk.Spinbox(settings_frame, textvariable=call_distance_var, from_=0.1, to=15.0, increment=0.1)
        call_distance_spinbox.grid(column=1, row=1, padx=5, pady=5)

        ttk.Label(settings_frame, text="Call distance in seconds before the corner:\n"
                                       "2.0 means two seconds before the corner"
                  ).grid(column=0, columnspan=2, row=2, sticky="W")

        ttk.Label(settings_frame, text="Calls ahead").grid(column=0, row=3, padx=5, pady=5)
        calls_ahead_var = tk.IntVar(value=self.config.get("calls_ahead", 4))
        calls_ahead_spinbox = ttk.Spinbox(settings_frame, textvariable=calls_ahead_var, from_=1, to=10, increment=1)
        calls_ahead_spinbox.grid(column=1, row=3, padx=5, pady=5)

        ttk.Label(settings_frame, text="The maximum number of notes you want to\n"
                                       "hear coming up that you have not passed yet"
                  ).grid(column=0, columnspan=2, row=4, sticky="W")

        ttk.Label(settings_frame, text="Speed multiplier").grid(column=0, row=5, padx=5, pady=5)
        call_speed_multiplier_var = tk.DoubleVar(value=self.config.get("call_speed_multiplier", 1.0))
        call_speed_multiplier_spinbox = ttk.Spinbox(settings_frame, textvariable=call_speed_multiplier_var, from_=0.0, to=2.0, increment=0.01)
        call_speed_multiplier_spinbox.grid(column=1, row=5, padx=5, pady=5)

        ttk.Label(settings_frame, text="The multiplier for how much earlier the call\n"
                                       "is made with higher speeds.\n"
                                       "1.0 is linear, 2.0 is quadratic, 0.5 is radical,\n"
                                       "0.0 disables the speed influence entirely\n"
                                       "making \"Call distance\" the distance in metres"
                  ).grid(column=0, columnspan=2, row=6, sticky="W")

        plot_frame = ttk.Frame(settings_frame)
        plot_frame.grid(column=0, row=7, columnspan=2, padx=5, pady=5)

        def plot():
            for child in plot_frame.winfo_children():
                child.destroy()

            x = np.linspace(1, 250, 251)
            y1 = call_distance_var.get() * ((x * (5/18))**call_speed_multiplier_var.get())

            fig = Figure(figsize=(2.5, 2.0), dpi=100)
            ax1 = fig.add_subplot(111)
            fig.subplots_adjust(left=0, right=1, bottom=0, top=1)

            ax1.plot(x, y1, color="red", label="Call distance (metres)")
            ax1.set_xlim(0, 250)
            ax1.set_ylim(0, y1.max())

            ax1.margins(0)

            for spine in ax1.spines.values():
                spine.set_visible(False)

            ax1.tick_params(
                axis="both",
                direction="in",
                pad=-18,
                labelsize=8,
                labelcolor="black",
                length=4,
                color="black",
            )

            ax1.set_xticks(ax1.get_xticks()[1:-1])
            ax1.set_yticks(ax1.get_yticks()[1:-1])

            label_style = dict(
                transform=ax1.transAxes,  # 0-1 coordinates relative to the axes
                fontsize=9,
                color="black",
                alpha=0.55,  # faint
            )
            ax1.text(0.98, 0.15, "Speed (km/h)", ha="right", va="bottom", **label_style)

            label_style = dict(
                transform=ax1.transAxes,  # 0-1 coordinates relative to the axes
                fontsize=9,
                color="red",
                alpha=0.55,  # faint
            )
            ax1.text(0.13, 0.98, "Distance (m)", ha="left", va="top", rotation=90, **label_style)

            ax1.grid(True, color="red", linewidth=0.4, alpha=0.3)

            ax2 = ax1.twinx()
            y2 = (call_distance_var.get() * ((x * (5/18))**call_speed_multiplier_var.get())) / (x * (5/18))
            ax2.plot(x, y2, color="blue", label="Call distance (seconds)")
            ax2.set_ylim(0, y2.max())
            ax2.margins(0)

            for spine in ax2.spines.values():
                spine.set_visible(False)

            ax2.tick_params(
                axis="both",
                direction="in",
                pad=-18,
                labelsize=8,
                labelcolor="black",
                length=4,
                color="black",
            )

            ax2.set_yticks(ax2.get_yticks()[1:-1])

            label_style = dict(
                transform=ax2.transAxes,  # 0-1 coordinates relative to the axes
                fontsize=9,
                color="blue",
                alpha=0.55,  # faint
            )
            ax2.text(0.80, 0.98, "Distance (sec)", ha="left", va="top", rotation=90, **label_style)

            ax2.grid(True, color="blue", linewidth=0.4, alpha=0.3)

            canvas = FigureCanvasTkAgg(fig, master=plot_frame)
            widget = canvas.get_tk_widget()
            widget.configure(width=250, height=200, highlightthickness=0, borderwidth=0)
            widget.pack()
            canvas.draw()

        plot()
        call_distance_var.trace_add("write", lambda *args: plot())
        call_speed_multiplier_var.trace_add("write", lambda *args: plot())

        def get_volume():
            current_pid = os.getpid()
            sessions = pycaw.AudioUtilities.GetAllSessions()

            for session in sessions:
                if session.Process and session.Process.pid == current_pid:
                    audio_volume = session._ctl.QueryInterface(pycaw.ISimpleAudioVolume)
                    return audio_volume.GetMasterVolume()
            return 1.0

        def set_volume(volume):
            volume = volume_var.get() / 100
            volume = max(0.0, min(1.0, volume))  # clamp

            current_pid = os.getpid()
            sessions = pycaw.AudioUtilities.GetAllSessions()

            for session in sessions:
                if session.Process and session.Process.pid == current_pid:
                    audio_volume = session._ctl.QueryInterface(pycaw.ISimpleAudioVolume)
                    audio_volume.SetMasterVolume(volume, None)
                    return True
            return False

        ttk.Label(settings_frame, text="Autostart").grid(column=0, row=8, padx=5, pady=5)
        autostart_var = tk.BooleanVar(value=self.config.get("autostart", False))
        autostart_checkbox = ttk.Checkbutton(settings_frame, variable=autostart_var, text="Start stage on startup")
        autostart_checkbox.grid(column=1, row=8, padx=5, pady=5)

        ttk.Label(settings_frame, text="Volume").grid(column=0, row=9, padx=5, pady=5)
        volume_var = tk.DoubleVar(value=get_volume() * 100)
        volume_scale = ttk.Scale(settings_frame, variable=volume_var, from_=0, to=100, command=set_volume)
        volume_scale.bind("<ButtonRelease>", lambda e: util.play_beep())
        volume_scale.grid(column=1, row=9, padx=5, pady=5)

        ttk.Label(settings_frame, text="Default stages").grid(column=0, row=10, padx=5, pady=5)
        ttk.Button(settings_frame, text="Edit default stages", command=self.on_button_default_stages).grid(column=1, row=10, padx=5, pady=5)

        def save():
            self.config["voice"] = voice_var.get()
            self.config["call_distance"] = call_distance_var.get()
            self.config["calls_ahead"] = calls_ahead_var.get()
            self.config["call_speed_multiplier"] = call_speed_multiplier_var.get()
            self.config["autostart"] = autostart_var.get()
            yaml.dump(self.config, open("config.yml", "w", encoding="utf-8"))
            settings_window.withdraw()

        save_btn = ttk.Button(settings_frame, text="Save", command=save)
        save_btn.grid(column=0, columnspan=2, row=11, padx=5, pady=5)

    def on_button_default_stages(self):
        stages_window = tk.Toplevel(self.root)
        stages_window.title("Default stages")
        stages_window.iconbitmap(util.resource_path("icon.ico"))
        stages_window.geometry("600x600")

        stages_frame = ttk.Frame(stages_window)
        stages_frame.pack(fill="both", expand=True)

        header = ttk.Label(stages_frame, text="These are the pacenote files that will be loaded in automatic mode per stage.")
        header.pack(fill="x", padx=15, pady=15)

        stages_scroll = util.ScrollableFrame(stages_frame)
        stages_scroll.pack(fill="both", expand=True)

        stages = yaml.safe_load(open(f"stages.yml", encoding="utf-8"))
        stage_files = os.listdir("pacenotes")
        stage_files = [file.replace(".yml", "") for file in stage_files]

        stages_content = stages_scroll.get_content()

        i = 1
        for key, value in stages["stages"].items():
            ttk.Label(stages_content, text=key, justify="left", anchor="w").grid(sticky="w", column=0, row=i, padx=5, pady=5)

            def create_entry(i=i):
                stages_combo = ttk.Combobox(stages_content, values=stage_files, width=50)

                def edit(e, key=key):
                    stages["stages"][key] = stages_combo.get()

                stages_combo.bind("<FocusOut>", edit)
                stages_combo.bind("<<ComboboxSelected>>", edit)
                stages_combo.bind("<Return>", edit)
                try:
                    stages_combo.current(stage_files.index(value))
                except ValueError:
                    stages_combo.set(value)
                stages_combo.grid(column=1, row=i, padx=5, pady=5)

            create_entry()
            i += 1

        def save():
            yaml.dump(stages, open("stages.yml", "w", encoding="utf-8"), allow_unicode=True)
            stages_window.withdraw()

        save_btn = ttk.Button(stages_frame, text="Save and close", command=save)
        save_btn.pack(fill="x", padx=15, pady=15)

    def __init__(self):
        self.config = yaml.safe_load(open("config.yml", encoding="utf-8"))

        root = tk.Tk()
        root.title("AC Rally Pacenote Pal")
        root.iconbitmap(util.resource_path("icon.ico"))
        root.geometry("440x230")
        self.root = root

        stages = os.listdir("pacenotes")
        stages = [file.replace(".yml", "") for file in stages]
        stages.insert(0, "-- Automatically detect stage --")

        ttk.Label(root, text="Select a stage:").pack(pady=(20, 5))
        self.stages = ttk.Combobox(root, values=stages, width=50)
        self.stages.current(0)
        self.stages.pack(pady=5, padx=15, fill="x")

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)

        self.btn_start = ttk.Button(btn_frame, text="Start", command=self.on_button_start)
        self.btn_start.pack(side=tk.LEFT, padx=10)

        self.btn_stop = ttk.Button(btn_frame, text="Stop", command=self.on_button_exit, state="disabled")
        self.btn_stop.pack(side=tk.LEFT, padx=10)

        btn_distance = ttk.Button(btn_frame, text="Odometer", command=self.on_button_distance)
        btn_distance.pack(side=tk.LEFT, padx=10)

        track_var = tk.StringVar()
        def retrieve_track():
            while True:
                if self.acrally:
                    notes_loaded = self.acrally.get_notes_loaded()
                    if track := self.acrally.get_track():
                        track_var.set(
                            "Current stage in ACR: " + track + "\n"
                            "Pacenotes loaded: " + notes_loaded
                        )
                    else:
                        track_var.set(
                            "No stage currently active in ACR\n" +
                            "Pacenotes loaded: " + notes_loaded
                        )
                else:
                    track_var.set("Select a stage and press the start button")
                time.sleep(0.05)
        worker = threading.Thread(target=retrieve_track, daemon=True)
        worker.start()

        ttk.Label(root, textvariable=track_var).pack(pady=(20, 5))

        btn_frame2 = tk.Frame(root)
        btn_frame2.pack(pady=10)

        btn_editor = ttk.Button(btn_frame2, text="Pacenote Editor", command=self.on_button_pacenotes)
        btn_editor.pack(side=tk.LEFT, padx=10)

        btn_settings = ttk.Button(btn_frame2, text="Settings", command=self.on_button_settings)
        btn_settings.pack(side=tk.LEFT, padx=10)

        # Play nothing to start audio session
        threading.Thread(target=util.initialise_audio, daemon=True).start()

        if self.config.get("autostart"):
            self.on_button_start()

        root.mainloop()

if __name__ == '__main__':
    app = Main()
