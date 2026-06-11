import winsound
import threading
import tkinter as tk
import customtkinter as ctk
import cv2
from PIL import Image
from collections import deque
from ultralytics import YOLO
import datetime
import ctypes
import os
import sys

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except:
    pass

ctk.set_appearance_mode("Dark")


def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class UrbanGuardAI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("URBAN-GUARD AI")

        try:
            self.iconbitmap(get_resource_path("logonew.ico"))
        except Exception as e:
            print(f"Icon not found: {e}")

        self.app_w = 1940
        self.app_h = 1085

        self.geometry(f"{self.app_w}x{self.app_h}")

        self.lift()
        self.attributes("-topmost", False)

        # 🟢 DITO SINIKSIK (Line 47-49):
        # Itinago muna ang main window para hindi sila sumabay sa screen
        self.withdraw()
        self.show_loading_screen()  # Tinawag ang loading window

        self.alert_queue = deque(maxlen=15)
        self.model = YOLO(get_resource_path("yolov8n.pt"))

        self.current_frame = None
        self.cap = None
        self.is_running = False

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR CONTAINER (GRID CONFIGURED) ---
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(8, weight=1)  # Monitor Frame ang hihila ng extra space

        # Row 0: Title
        self.lbl_title = ctk.CTkLabel(self.sidebar, text="URBAN-GUARD AI", font=("Impact", 28))
        self.lbl_title.grid(row=0, column=0, pady=(20, 10), sticky="n")

        # Row 1: IP Entry
        self.ip_entry = ctk.CTkEntry(self.sidebar, placeholder_text="IP Webcam URL", width=220)
        self.ip_entry.grid(row=1, column=0, padx=20, pady=5)
        self.ip_entry.insert(0, "http://")

        # Row 2 to 7: Action Buttons (Fixed Width + Gitna)
        self.btn_start = ctk.CTkButton(self.sidebar, text="START STREAM", command=self.start_stream, fg_color="#1f538d",
                                       width=220)
        self.btn_start.grid(row=2, column=0, padx=20, pady=3)

        self.btn_stop = ctk.CTkButton(self.sidebar, text="STOP STREAM", command=self.stop_stream, fg_color="#cc7a00",
                                      width=220)
        self.btn_stop.grid(row=3, column=0, padx=20, pady=3)

        self.btn_snap = ctk.CTkButton(self.sidebar, text="TAKE SNAPSHOT", command=self.take_snapshot,
                                      fg_color="#2e7d32", width=220)
        self.btn_snap.grid(row=4, column=0, padx=20, pady=3)

        self.btn_clear = ctk.CTkButton(self.sidebar, text="CLEAR LOGS", command=self.clear_logs, fg_color="#5c5c5c",
                                       width=220)
        self.btn_clear.grid(row=5, column=0, padx=20, pady=3)

        self.btn_folder = ctk.CTkButton(self.sidebar, text="OPEN FOLDER", command=self.open_logs_folder,
                                        fg_color="#006064", width=220)
        self.btn_folder.grid(row=6, column=0, padx=20, pady=3)

        self.btn_exit = ctk.CTkButton(self.sidebar, text="EXIT SYSTEM", command=self.exit_system, fg_color="#8b0000",
                                      width=220)
        self.btn_exit.grid(row=7, column=0, padx=20, pady=3)

        # Row 8: System Monitor Panel (Dynamic stretching)
        self.monitor_frame = ctk.CTkFrame(self.sidebar, fg_color=("#E0E0E0", "#1E1E1E"), corner_radius=8, width=220)
        self.monitor_frame.grid(row=8, column=0, padx=20, pady=10, sticky="nsew")
        self.monitor_frame.grid_propagate(False)

        self.lbl_monitor_title = ctk.CTkLabel(self.monitor_frame, text="📊 SYSTEM MONITOR",
                                              font=("Arial", 11, "bold"),
                                              text_color=("#555555", "#A0A0A0"))
        self.lbl_monitor_title.pack(pady=(12, 4), padx=15, anchor="w")

        self.status_frame = ctk.CTkFrame(self.monitor_frame, fg_color="transparent")
        self.status_frame.pack(pady=4, padx=15, fill="x", anchor="w")

        self.lbl_status_dot = ctk.CTkLabel(self.status_frame, text="●", text_color="#808080", font=("Arial", 14))
        self.lbl_status_dot.pack(side="left", padx=(0, 5))

        self.lbl_status_text = ctk.CTkLabel(self.status_frame, text="SYSTEM: IDLE",
                                            font=("Arial", 11, "bold"),
                                            text_color=("#1A1A1A", "#FFFFFF"))
        self.lbl_status_text.pack(side="left")

        self.lbl_model_info = ctk.CTkLabel(self.monitor_frame, text="🤖 Model: YOLOv8n (Active)",
                                           font=("Arial", 10),
                                           text_color=("#555555", "#A0A0A0"))
        self.lbl_model_info.pack(pady=(4, 12), padx=15, anchor="w")

        # --- VIDEO & LOGS CONTAINER ---
        self.video_container = ctk.CTkFrame(self, fg_color="black")
        self.video_container.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.video_label = ctk.CTkLabel(self.video_container, text="")
        self.video_label.pack(fill="both", expand=True)

        self.log_frame = ctk.CTkFrame(self, width=300)
        self.log_frame.grid(row=0, column=2, padx=20, pady=20, sticky="nsew")
        ctk.CTkLabel(self.log_frame, text="ACTIVITY LOGS:").pack(pady=10)
        self.log_box = ctk.CTkTextbox(self.log_frame, text_color="#00FF00", font=("Consolas", 13), state="disabled")
        self.log_box.pack(fill="both", expand=True, padx=10, pady=10)

        # Row 9: Bottom Settings Container (Proteksyon sa cut-off gamit ang Pack sa loob ng Sub-frame)
        self.bottom_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent", width=220)
        self.bottom_frame.grid(row=9, column=0, padx=20, pady=(5, 15), sticky="s")

        self.lbl_lang = ctk.CTkLabel(self.bottom_frame, text="🌐 Language:", font=("Arial", 11))
        self.lbl_lang.pack(pady=(2, 0))

        self.lang_dropdown = ctk.CTkOptionMenu(
            self.bottom_frame,
            values=["English", "Filipino", "Spanish"],
            command=self.change_system_language,
            fg_color="#4A5568",
            button_color="#2D3748",
            width=220
        )
        self.lang_dropdown.set("English")
        self.lang_dropdown.pack(pady=3)

        self.btn_manual = ctk.CTkButton(self.bottom_frame, text="📖 USER MANUAL",
                                        command=self.show_user_manual,
                                        fg_color="#2c7a7b",
                                        hover_color="#234e52",
                                        width=220)
        self.btn_manual.pack(pady=4)

        self.mode_switch = ctk.CTkSwitch(self.bottom_frame, text="Dark Mode",
                                         command=self.toggle_theme_mode)
        self.mode_switch.select()
        self.mode_switch.pack(pady=4)

        self.lbl_about = ctk.CTkLabel(self.bottom_frame, text="ⓘ ABOUT US",
                                      font=("Arial", 12, "bold"),
                                      text_color=("#1A1A1A", "#FFFFFF"),
                                      cursor="hand2")
        self.lbl_about.pack(pady=(6, 2))
        self.lbl_about.bind("<Button-1>", lambda event: self.show_about_developers())

        # --- SHORTCUT KEY BINDINGS ---
        self.bind('<F1>', lambda event: self.start_stream())
        self.bind('<F2>', lambda event: self.stop_stream())
        self.bind('<F3>', lambda event: self.take_snapshot())
        self.bind('<F4>', lambda event: self.clear_logs())
        self.bind('<F5>', lambda event: self.open_logs_folder())
        self.bind('<F6>', lambda event: self.exit_system())
        self.bind('<F7>', lambda event: self.cycle_language())
        self.bind('<F8>', lambda event: self.show_user_manual())
        self.bind('<F9>', lambda event: self.toggle_theme_via_shortcut())
        self.bind('<F10>', lambda event: self.show_about_developers())

    def start_stream(self, event=None):
        url = self.ip_entry.get().strip()
        if url == "http://" or url == "" or url == "0":
            self.cap = cv2.VideoCapture(0)
        else:
            self.cap = cv2.VideoCapture(url)

        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        if self.cap.isOpened():
            self.is_running = True

            lang = self.lang_dropdown.get()
            if lang == "Filipino":
                self.lbl_status_text.configure(text="SYSTEM: AKTIBO")
            elif lang == "Spanish":
                self.lbl_status_text.configure(text="SISTEMA: ACTIVO")
            else:
                self.lbl_status_text.configure(text="SYSTEM: ACTIVE")

            self.lbl_status_dot.configure(text_color="#00FF00")
            self.update_frame()

    def center_window(self):
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w // 2) - (self.app_w // 2)
        y = (screen_h // 2) - (self.app_h // 2)
        self.geometry(f"{self.app_w}x{self.app_h}+{int(x)}+{int(y)}")

    # 🟢 BAGONG DAGDAG NA FUNCTION: Para sa 2-Second Loading Splash Screen
    def show_loading_screen(self):
        self.splash = ctk.CTkToplevel()
        self.splash.title("Loading...")
        self.splash.overrideredirect(True)  # Tinatanggal ang top-bar para malinis ang splash screen
        self.splash.attributes("-topmost", True)

        # Sukat at pag-sentro ng Loading Screen sa monitor
        s_width, s_height = 450, 220
        screen_w = self.splash.winfo_screenwidth()
        screen_h = self.splash.winfo_screenheight()
        x = (screen_w // 2) - (s_width // 2) - 60
        y = (screen_h // 2) - (s_height // 2) - 40
        self.splash.geometry(f"{s_width}x{s_height}+{x}+{y}")

        # UI ng Loading Screen (Frame, Title, at Text)
        frame = ctk.CTkFrame(self.splash, corner_radius=15, border_width=2, border_color="#1F85DE")
        frame.pack(fill="both", expand=True)

        ctk.CTkLabel(frame, text="URBAN-GUARD AI", font=("Impact", 32), text_color="#1F85DE").pack(pady=(35, 10))

        self.lbl_loading_status = ctk.CTkLabel(frame, text="⚡ Loading system components...",
                                               font=("Arial", 12, "italic"))
        self.lbl_loading_status.pack(pady=5)

        # Ang uusad na loading bar sa ilalim
        progressbar = ctk.CTkProgressBar(frame, width=300, mode="indefinite")
        progressbar.pack(pady=15)
        progressbar.start()

        # ⏱️ ANG TIMING CONTROLLER:
        # Pagkatapos ng eksaktong 2000 milliseconds (2 seconds), calls 'dismiss_loading_screen'
        self.after(2000, self.dismiss_loading_screen)

    # 🟢 BAGONG DAGDAG NA FUNCTION: Pantanggal ng loading at pagpapakita ng Main App
    def dismiss_loading_screen(self):
        self.splash.destroy()  # Isasara at sisirain ang loading pop-up window
        self.deiconify()  # Ibabalik at ipapakita na ang main window na tinago natin kanina
        self.center_window()  # Ipapantay sa gitna ang screen
        self.state("zoomed")  # Awtomatikong naka-maximize/fullscreen para maganda sa paningin

    def update_frame(self):
        if not self.is_running: return
        ret, frame = self.cap.read()
        if ret:
            self.current_frame = frame.copy()
            results = self.model(frame, verbose=False, conf=0.1, imgsz=320)

            msg = None
            for r in results:
                for box in r.boxes:
                    label = self.model.names[int(box.cls[0])].lower()
                    ts = datetime.datetime.now().strftime("%H:%M:%S")
                    fire_tags = ['fire', 'smoke', 'orange', 'hair dryer', 'remote', 'kite', 'pizza']
                    flood_tags = ['flood', 'water', 'surfboard', 'boat', 'umbrella']

                    if label in fire_tags:
                        msg = "!!! EMERGENCY: FIRE/SMOKE DETECTED !!!"
                        threading.Thread(target=lambda: winsound.Beep(2500, 800), daemon=True).start()
                    elif label in flood_tags:
                        msg = "!!! EMERGENCY: FLOOD LEVEL CRITICAL !!!"
                        threading.Thread(target=lambda: winsound.Beep(2500, 800), daemon=True).start()
                    else:
                        msg = f"[{ts}] {label.upper()}"

            if msg and (not self.alert_queue or self.alert_queue[0] != msg):
                self.alert_queue.appendleft(msg)
                self.log_box.configure(state="normal")
                self.log_box.delete("1.0", tk.END)
                self.log_box.insert("1.0", "\n".join(self.alert_queue))
                self.log_box.configure(state="disabled")

            img = cv2.cvtColor(results[0].plot(), cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img)
            vw, vh = self.video_container.winfo_width(), self.video_container.winfo_height()
            if vw > 10:
                ctk_img = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(vw, vh))
                self.video_label.configure(image=ctk_img)

        self.after(10, self.update_frame)

    def stop_stream(self, event=None):
        self.is_running = False
        if self.cap: self.cap.release()
        self.video_label.configure(image=None)

        lang = self.lang_dropdown.get()
        if lang == "Filipino":
            self.lbl_status_text.configure(text="SYSTEM: NAKA-IDLE")
        elif lang == "Spanish":
            self.lbl_status_text.configure(text="SISTEMA: INACTIVO")
        else:
            self.lbl_status_text.configure(text="SYSTEM: IDLE")

        self.lbl_status_dot.configure(text_color="#808080")

    def take_snapshot(self):
        if self.current_frame is not None:
            folder = "ACTIVITY LOGS"
            if not os.path.exists(folder):
                os.makedirs(folder)
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"snapshot_{ts}.jpg"
            filepath = os.path.join(folder, filename)
            cv2.imwrite(filepath, self.current_frame)
            self.add_manual_alert(f"SAVED TO LOGS: {filename}")
        else:
            self.add_manual_alert("ERROR: No stream!")

    def clear_logs(self):
        self.alert_queue.clear()
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state="disabled")

    def open_logs_folder(self):
        folder_name = "ACTIVITY LOGS"
        # Siguraduhing gawa ang folder para hindi mag-error kapag bago pa lang ang app
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)

        # Direkta nang bubuksan ang loob ng ACTIVITY LOGS folder
        os.startfile(os.path.abspath(folder_name))

    def exit_system(self, event=None):
        self.stop_stream()
        self.destroy()

    def toggle_theme_mode(self):
        # 🟢 SOLUSYON A: I-destroy muna ang windows, bago magpalit ng mode...
        manual_was_open = hasattr(self, 'manual_window') and self.manual_window.winfo_exists()
        about_was_open = hasattr(self, 'about_window') and self.about_window.winfo_exists()

        if manual_was_open: self.manual_window.destroy()
        if about_was_open: self.about_window.destroy()

        if self.mode_switch.get() == 1:
            ctk.set_appearance_mode("dark")
            self.mode_switch.configure(text="Dark Mode")
        else:
            ctk.set_appearance_mode("light")
            self.mode_switch.configure(text="Light Mode")

        # ...at mabilis nating muling itatayo (re-render) para hindi sila mawala sa paningin ng user!
        if manual_was_open: self.show_user_manual()
        if about_was_open: self.show_about_developers()

    def toggle_theme_via_shortcut(self):
        if self.mode_switch.get() == 1:
            self.mode_switch.deselect()
        else:
            self.mode_switch.select()
        self.toggle_theme_mode()

    def cycle_language(self):
        languages = ["English", "Filipino", "Spanish"]
        current_lang = self.lang_dropdown.get()
        next_index = (languages.index(current_lang) + 1) % len(languages)
        next_lang = languages[next_index]
        self.lang_dropdown.set(next_lang)
        self.change_system_language(next_lang)

    def show_user_manual(self):
        if hasattr(self, 'manual_window') and self.manual_window.winfo_exists():
            self.manual_window.lift()
            self.manual_window.focus_force()
            return

        self.manual_window = ctk.CTkToplevel(self)
        self.manual_window.overrideredirect(True)
        self.manual_window.transient(self)
        self.manual_window.update_idletasks()

        popup_w = 580
        popup_h = 600

        screen_w = self.manual_window.winfo_screenwidth()
        screen_h = self.manual_window.winfo_screenheight()

        pos_x = int((screen_w / 2) - (popup_w / 2)) - 70
        pos_y = int((screen_h / 2) - (popup_h / 2)) - 90

        self.manual_window.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")
        self.manual_window.attributes("-topmost", True)

        try:
            import ctypes
            from ctypes import windll
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            hwnd = windll.user32.GetParent(self.manual_window.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(ctypes.c_int(DWMWCP_ROUND)), ctypes.sizeof(ctypes.c_int(DWMWCP_ROUND))
            )
        except Exception:
            pass

        current_lang = self.lang_dropdown.get()

        if current_lang == "Filipino":
            title_text = "⚙️ GABAY SA GUMAGAMIT NG SYSTEM"
            back_btn_text = "⬅ BUMALIK"
            guidelines = (
                "MALIGAYANG PAGDATING SA URBAN-GUARD AI SYSTEM\n"
                "=========================================\n\n"
                "⌨️ MGA SHORTCUT KEYS (KEYBOARD DISENYO):\n"
                "• [ F1 ]  - Umpisahan ang Stream / Camera Feed\n"
                "• [ F2 ]  - Ihinto ang Kasalukuyang Stream\n"
                "• [ F3 ]  - Kumuha ng Larawan (Snapshot)\n"
                "• [ F4 ]  - Burahin ang Activity Logs Monitor\n"
                "• [ F5 ]  - Buksan ang Local Activity Logs Folder\n"
                "• [ F6 ]  - Alis o Isara ang System Application\n"
                "• [ F7 ]  - Palitan ang Wika (Cycle Language)\n"
                "• [ F8 ]  - Buksan itong Gabay sa Gumagamit\n"
                "• [ F9 ]  - I-toggle ang Dark / Light Mode\n"
                "• [ F10 ] - Buksan ang Tungkol sa Amin Panel\n"
                "• [ Tab ] - Lumipat sa IP Webcam URL Input Box\n"
                "• [ Backspace ] - Isara ang Manual o About Window popup\n\n"
                "🌐 NETWORK & VIDEO INTERFACE:\n"
                "• IP Address Entry Box (http://) - Dito inilalagay ang URL o IP address ng iyong IP Camera o CCTV stream.\n"
                "  *Tandaan: Kung webcam ng laptop ang gagamitin, iwanan lang itong blanko o may '0'.*\n\n"
                "📌 CORE BUTTONS FUNCTIONS:\n"
                "• UMPISAHAN - Binubuksan ang camera stream at sinisimulan ang real-time AI object detection.\n"
                "• I-HINTO - Inihihinto ang camera feed at AI processing temporarily.\n"
                "• KUMUHA NG LARAWAN - Kumuhuha ng screenshot ng frame at sine-save sa 'ACTIVITY LOGS' folder.\n\n"
                "📊 DATA STRUCTURE (FOR DEFENSE):\n"
                "• Ang Activity Logs ay pinapatakbo ng isang Queue (FIFO) structure gamit ang collections.deque.\n"
                "• Maximum capacity: 15 logs. Kapag sumobra, ang pinakalumang log ang unang mabubura."
            )
        elif current_lang == "Spanish":
            title_text = "⚙️ MANUAL DE USUARIO DEL SISTEMA"
            back_btn_text = "⬅ VOLVER"
            guidelines = (
                "BIENVENIDO AL SISTEMA URBAN-GUARD AI\n"
                "=========================================\n\n"
                "⌨️ TECLAS DE ACCESO DIRECTO (SHORTCUTS):\n"
                "• [ F1 ]  - Iniciar transmisión / Feed de cámara\n"
                "• [ F2 ]  - Detener la transmisión actual\n"
                "• [ F3 ]  - Tomar una captura de pantalla (Snapshot)\n"
                "• [ F4 ]  - Limpiar el monitor de registros de actividad\n"
                "• [ F5 ]  - Abrir la carpeta local de registros de actividad\n"
                "• [ F6 ]  - Salir o cerrar la aplicación del sistema\n"
                "• [ F7 ]  - Cambiar el idioma del sistema\n"
                "• [ F8 ]  - Abrir este Manual de Usuario\n"
                "• [ F9 ]  - Cambiar entre modo claro y oscuro\n"
                "• [ F10 ] - Abrir el panel de Sobre Nosotros\n"
                "• [ Tab ] - Enfocar el cuadro de entrada de la URL de la cámara IP\n"
                "• [ Backspace ] - Cerrar la ventana emergente actual\n\n"
                "🌐 INTERFAZ DE RED Y VIDEO:\n"
                "• Cuadro de entrada de dirección IP (http://) - Aquí se ingresa la URL o dirección IP de su cámara IP o CCTV.\n"
                "  *Nota: Si usa la cámara web de la computadora, déjela en blanco o ponga '0'.*\n\n"
                "📌 FUNCIONES DE LOS BOTONES PRINCIPALES:\n"
                "• INICIAR STREAM - Abre la transmisión de la cámara e inicia la detección de objetos por IA en tiempo real.\n"
                "• DETENER STREAM - Detiene temporalmente la transmisión de la cámara y el procesamiento de IA.\n\n"
                "📊 ESTRUCTURA DE DATOS (PARA LA DEFENSA):\n"
                "• Los registros de actividad se ejecutan mediante una estructura de cola (FIFO) utilizando collections.deque.\n"
                "• Capacidad máxima: 15 registros. Si se excede, el registro más antiguo se idéntica primero."
            )
        else:
            title_text = "⚙️ SYSTEM USER MANUAL"
            back_btn_text = "⬅ BACK"
            guidelines = (
                "WELCOME TO URBAN-GUARD AI SYSTEM\n"
                "=========================================\n\n"
                "⌨️ SYSTEM SHORTCUT KEYS:\n"
                "• [ F1 ]  - Start Video Stream / Camera Input\n"
                "• [ F2 ]  - Stop Active Video Stream\n"
                "• [ F3 ]  - Take Frame Snapshot\n"
                "• [ F4 ]  - Clear Activity Logs Display\n"
                "• [ F5 ]  - Open Local Activity Logs Folder\n"
                "• [ F6 ]  - Exit and Close System Application\n"
                "• [ F7 ]  - Cycle System Language\n"
                "• [ F8 ]  - Open this System User Manual\n"
                "• [ F9 ]  - Toggle Dark / Light Theme Mode\n"
                "• [ F10 ] - Open About Developers Panel\n"
                "• [ Tab ] - Switch Focus to IP Webcam URL Input Box\n"
                "• [ Backspace ] - Close active Pop-up Window\n\n"
                "🌐 NETWORK & VIDEO INTERFACE:\n"
                "• IP Address Entry Box (http://) - Enter the URL or IP address of your IP Camera, Drone feed, or CCTV stream.\n"
                "  *Note: If using a laptop webcam, leave it blank or enter '0'.*\n\n"
                "📌 CORE BUTTONS FUNCTIONS:\n"
                "• START STREAM - Launches camera stream and activates real-time AI object detection.\n"
                "• STOP STREAM - Temporarily halts the camera feed and AI processing.\n"
                "• TAKE SNAPSHOT - Captures a screenshot of the frame and saves it to the 'ACTIVITY LOGS' folder.\n\n"
                "📊 DATA STRUCTURE (FOR DEFENSE):\n"
                "• The Activity Logs system runs on a Queue (FIFO) structural hierarchy via collections.deque.\n"
                "• Maximum capacity: 15 logs. Once filled, the oldest generated data log gets deleted first."
            )

        header_frame = ctk.CTkFrame(self.manual_window, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 0))

        btn_back = ctk.CTkButton(header_frame, text=back_btn_text,
                                 fg_color="#4A5568", hover_color="#2D3748",
                                 command=self.manual_window.destroy,
                                 width=140, height=28, font=("Arial", 11, "bold"))
        btn_back.pack(side="left")

        title = ctk.CTkLabel(self.manual_window, text=title_text, font=("Arial", 18, "bold"))
        title.pack(pady=(5, 10))

        text_area = ctk.CTkTextbox(self.manual_window, width=540, height=510, font=("Arial", 12), wrap="word")
        text_area.pack(pady=(0, 15), padx=20)

        text_area.insert("0.0", guidelines)
        text_area.configure(state="disabled")

        self.manual_window.bind('<BackSpace>', lambda event: self.manual_window.destroy())
        self.manual_window.focus_force()

    def show_about_developers(self):
        if hasattr(self, 'about_window') and self.about_window.winfo_exists():
            self.about_window.lift()
            self.about_window.focus_force()
            return

        self.about_window = ctk.CTkToplevel(self)
        self.about_window.overrideredirect(True)
        self.about_window.transient(self)
        self.about_window.update_idletasks()

        popup_w = 450
        popup_h = 400

        screen_w = self.about_window.winfo_screenwidth()
        screen_h = self.about_window.winfo_screenheight()

        pos_x = int((screen_w / 2) - (popup_w / 2)) - 55
        pos_y = int((screen_h / 2) - (popup_h / 2)) - 70

        self.about_window.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")
        self.about_window.attributes("-topmost", True)

        try:
            import ctypes
            from ctypes import windll
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            hwnd = windll.user32.GetParent(self.about_window.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(ctypes.c_int(DWMWCP_ROUND)), ctypes.sizeof(ctypes.c_int(DWMWCP_ROUND))
            )
        except Exception:
            pass

        current_lang = self.lang_dropdown.get()
        back_text = "⬅ BUMALIK" if current_lang == "Filipino" else (
            "⬅ VOLVER" if current_lang == "Spanish" else "⬅ BACK")
        title_text = "🛈 ABOUT THE DEVELOPERS"

        header_frame = ctk.CTkFrame(self.about_window, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 0))

        btn_back = ctk.CTkButton(header_frame, text=back_text,
                                 fg_color="#4A5568", hover_color="#2D3748",
                                 command=self.about_window.destroy,
                                 width=140, height=28, font=("Arial", 11, "bold"))
        btn_back.pack(side="left")

        title = ctk.CTkLabel(self.about_window, text=title_text, font=("Arial", 18, "bold"))
        title.pack(pady=(10, 5))

        system_name = ctk.CTkLabel(self.about_window, text="URBAN-GUARD AI", font=("Arial", 14, "bold"),
                                   text_color="#1F85DE")
        system_name.pack(pady=(0, 15))

        credits_box = ctk.CTkTextbox(self.about_window, width=400, height=240, font=("Arial", 12), wrap="word")
        credits_box.pack(pady=(0, 15), padx=20)

        dev_info = (
            "SYSTEM OWNERSHIP & CREDITS\n"
            "=========================================\n\n"
            "This application was conceptualized, designed, and developed as an academic project for Data Structures and Algorithms (DSA).\n\n"
            "DEVELOPERS:\n"
            "• Lead Developer & System Architect: Purisima\n"
            "• UI/UX Designer & Frontend Developer: Mitchelle\n"
            "• AI Integrator & Backend Developer: John\n\n"
            "COURSE & SECTION:\n"
            "• BS Computer Engineering\n"
            "• Section: CpE 242\n\n"
            "© 2026 Urban-Guard AI. All Rights Reserved."
        )

        credits_box.insert("0.0", dev_info)
        credits_box.configure(state="disabled")

        self.about_window.bind('<BackSpace>', lambda event: self.about_window.destroy())
        self.about_window.focus_force()

    def add_manual_alert(self, message):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        msg = f"[{ts}] {message}"
        self.alert_queue.appendleft(msg)
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert("1.0", "\n".join(self.alert_queue))
        self.log_box.configure(state="disabled")

    def change_system_language(self, selected_lang):
        # 🟢 Solusyon A: Ganoon din kapag nag-change ng language dropdown
        manual_was_open = hasattr(self, 'manual_window') and self.manual_window.winfo_exists()
        about_was_open = hasattr(self, 'about_window') and self.about_window.winfo_exists()

        if manual_was_open: self.manual_window.destroy()
        if about_was_open: self.about_window.destroy()

        if selected_lang == "Filipino":
            self.btn_start.configure(text="UMPISAHAN")
            self.btn_stop.configure(text="I-HINTO")
            self.btn_snap.configure(text="KUMUHA NG LARAWAN")
            self.btn_clear.configure(text="BURAHIN ANG LOGS")
            self.btn_folder.configure(text="BUKSAN ANG FOLDER")
            self.btn_exit.configure(text="ALIS SA SYSTEM")
            self.btn_manual.configure(text="📖 GABAY SA GUMAGAMIT")
            self.lbl_about.configure(text="ⓘ TUNGKOL SA AMIN")
            self.lbl_lang.configure(text="🌐 Wika:")
            self.lbl_monitor_title.configure(text="📊 MONITOR NG SYSTEM")
            if self.is_running:
                self.lbl_status_text.configure(text="SYSTEM: AKTIBO")
            else:
                self.lbl_status_text.configure(text="SYSTEM: NAKA-IDLE")
        elif selected_lang == "Spanish":
            self.btn_start.configure(text="INICIAR STREAM")
            self.btn_stop.configure(text="DETENER STREAM")
            self.btn_snap.configure(text="TOMAR FOTO")
            self.btn_clear.configure(text="LIMPIAR REGISTROS")
            self.btn_folder.configure(text="ABRIR CARPETA")
            self.btn_exit.configure(text="SALIR DEL SISTEMA")
            self.btn_manual.configure(text="📖 MANUAL DE USUARIO")
            self.lbl_about.configure(text="ⓘ SOBRE NOSOTROS")
            self.lbl_lang.configure(text="🌐 Idioma:")
            self.lbl_monitor_title.configure(text="📊 MONITOR DEL SISTEMA")
            if self.is_running:
                self.lbl_status_text.configure(text="SISTEMA: ACTIVO")
            else:
                self.lbl_status_text.configure(text="SISTEMA: INACTIVO")
        else:
            self.btn_start.configure(text="START STREAM")
            self.btn_stop.configure(text="STOP STREAM")
            self.btn_snap.configure(text="TAKE SNAPSHOT")
            self.btn_clear.configure(text="CLEAR LOGS")
            self.btn_folder.configure(text="OPEN FOLDER")
            self.btn_exit.configure(text="EXIT SYSTEM")
            self.btn_manual.configure(text="📖 USER MANUAL")
            self.lbl_about.configure(text="ⓘ ABOUT US")
            self.lbl_lang.configure(text="🌐 Language:")
            self.lbl_monitor_title.configure(text="📊 SYSTEM MONITOR")
            if self.is_running:
                self.lbl_status_text.configure(text="SYSTEM: ACTIVE")
            else:
                self.lbl_status_text.configure(text="SYSTEM: IDLE")

        if manual_was_open: self.show_user_manual()
        if about_was_open: self.show_about_developers()


if __name__ == "__main__":
    app = UrbanGuardAI()
    app.mainloop()