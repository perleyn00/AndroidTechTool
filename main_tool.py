import os
import subprocess
import threading
import datetime
import customtkinter as ctk
from tkinter import filedialog
import serial.tools.list_ports

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AndroidTechTool(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("UNIVERSAL ANDROID SERVICING TOOL v1.0")
        self.geometry("950x620")
        self.resizable(False, False)

        self.selected_img_path = ""
        self.setup_ui()
        self.log("System initialized. Ready for USB connection...", "info")
        self.refresh_ports()

    def setup_ui(self):
        # Top Header Bar
        header = ctk.CTkFrame(self, height=55, corner_radius=0, fg_color="#1a1d24")
        header.pack(fill="x")
        title_lbl = ctk.CTkLabel(
            header,
            text="⚡ UNIVERSAL ANDROID SERVICING TOOL v1.0",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#38bdf8",
        )
        title_lbl.pack(side="left", padx=20, pady=12)

        # Port & Connection Bar
        port_bar = ctk.CTkFrame(self, height=45, fg_color="#232730")
        port_bar.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(port_bar, text="Detected COM / USB Ports:", font=ctk.CTkFont(weight="bold")).pack(
            side="left", padx=10
        )
        self.port_menu = ctk.CTkOptionMenu(port_bar, values=["Scanning..."], width=340)
        self.port_menu.pack(side="left", padx=10, pady=8)

        ctk.CTkButton(
            port_bar, text="🔄 Refresh Ports", width=120, command=self.refresh_ports
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            port_bar, text="📱 Check ADB", width=120, fg_color="#059669", hover_color="#047857",
            command=lambda: self.run_cmd(["adb", "devices"], "Checking ADB devices...")
        ).pack(side="left", padx=5)

        # Main Content Split (Left: Controls, Right: Live Log)
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=10)

        # Left Tabs
        self.tabview = ctk.CTkTabview(main_frame, width=480)
        self.tabview.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.tab_adb = self.tabview.add("ADB Servicing")
        self.tab_fastboot = self.tabview.add("Fastboot Flasher")
        self.tab_chipset = self.tabview.add("Chipset / EDL / MTK")

        self.build_adb_tab()
        self.build_fastboot_tab()
        self.build_chipset_tab()

        # Right Live Log Console
        log_frame = ctk.CTkFrame(main_frame, width=420, fg_color="#111317")
        log_frame.pack(side="right", fill="both", expand=True)

        log_header = ctk.CTkFrame(log_frame, height=35, fg_color="#1e222b")
        log_header.pack(fill="x")
        ctk.CTkLabel(log_header, text="OPERATION LOGS", font=ctk.CTkFont(weight="bold")).pack(
            side="left", padx=10, pady=5
        )
        ctk.CTkButton(
            log_header, text="Clear", width=60, height=24, fg_color="#dc2626", hover_color="#b91c1c",
            command=self.clear_log
        ).pack(side="right", padx=10, pady=5)

        self.log_box = ctk.CTkTextbox(
            log_frame, font=ctk.CTkFont(family="Consolas", size=12), fg_color="#0d0f12", text_color="#e2e8f0"
        )
        self.log_box.pack(fill="both", expand=True, padx=8, pady=8)

    def build_adb_tab(self):
        ctk.CTkLabel(self.tab_adb, text="Diagnostics & Device Info", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=15, pady=(10, 5)
        )
        ctk.CTkButton(
            self.tab_adb, text="Read Full Device Info (Brand, Model, Android, Patch)", width=420, height=38,
            command=self.read_adb_info
        ).pack(padx=15, pady=5)

        ctk.CTkLabel(self.tab_adb, text="Reboot & Mode Switching", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=15, pady=(15, 5)
        )
        btn_grid = ctk.CTkFrame(self.tab_adb, fg_color="transparent")
        btn_grid.pack(fill="x", padx=15, pady=5)

        ctk.CTkButton(
            btn_grid, text="Reboot Normal", width=200, height=38,
            command=lambda: self.run_cmd(["adb", "reboot"], "Rebooting device normally...")
        ).grid(row=0, column=0, padx=5, pady=5)

        ctk.CTkButton(
            btn_grid, text="Reboot Recovery", width=200, height=38,
            command=lambda: self.run_cmd(["adb", "reboot", "recovery"], "Rebooting to Recovery Mode...")
        ).grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkButton(
            btn_grid, text="Reboot Fastboot / Bootloader", width=200, height=38,
            command=lambda: self.run_cmd(["adb", "reboot", "bootloader"], "Rebooting to Bootloader...")
        ).grid(row=1, column=0, padx=5, pady=5)

        ctk.CTkButton(
            btn_grid, text="Reboot Qualcomm EDL (9008)", width=200, height=38, fg_color="#d97706", hover_color="#b45309",
            command=lambda: self.run_cmd(["adb", "reboot", "edl"], "Sending EDL 9008 reboot command...")
        ).grid(row=1, column=1, padx=5, pady=5)

    def build_fastboot_tab(self):
        ctk.CTkLabel(self.tab_fastboot, text="Fastboot Diagnostics", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=15, pady=(10, 5)
        )
        ctk.CTkButton(
            self.tab_fastboot, text="Read Fastboot Device Info (getvar all)", width=420, height=38,
            command=lambda: self.run_cmd(["fastboot", "getvar", "all"], "Reading Fastboot variables...")
        ).pack(padx=15, pady=5)

        ctk.CTkLabel(self.tab_fastboot, text="Partition Flasher (.img)", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=15, pady=(15, 5)
        )
        self.part_menu = ctk.CTkOptionMenu(
            self.tab_fastboot, values=["boot", "init_boot", "recovery", "vbmeta", "system", "super"], width=420
        )
        self.part_menu.pack(padx=15, pady=5)

        self.file_lbl = ctk.CTkLabel(self.tab_fastboot, text="No .img file selected", text_color="#94a3b8")
        self.file_lbl.pack(anchor="w", padx=15, pady=2)

        ctk.CTkButton(
            self.tab_fastboot, text="📂 Select .IMG Firmware File", width=420, height=36,
            command=self.select_img
        ).pack(padx=15, pady=5)

        ctk.CTkButton(
            self.tab_fastboot, text="⚡ FLASH PARTITION", width=420, height=40, fg_color="#dc2626", hover_color="#b91c1c",
            command=self.flash_partition
        ).pack(padx=15, pady=10)

        ctk.CTkButton(
            self.tab_fastboot, text="Reboot System from Fastboot", width=420, height=36,
            command=lambda: self.run_cmd(["fastboot", "reboot"], "Rebooting from Fastboot...")
        ).pack(padx=15, pady=5)

    def build_chipset_tab(self):
        info_text = (
            "Low-Level Chipset Mode Instructions:\n\n"
            "• MediaTek (BROM / Preloader):\n"
            "  Power off phone -> Hold Vol+ and Vol- -> Connect USB.\n"
            "  Click 'Refresh Ports' to verify MediaTek USB Port.\n\n"
            "• Qualcomm (EDL 9008):\n"
            "  Power off phone -> Short Test Point or Hold Vol+ & Vol- -> Connect USB.\n"
            "  Verify 'Qualcomm HS-USB QDLoader 9008' in Port list.\n\n"
            "Note: Place platform-tools (adb.exe, fastboot.exe) in the\n"
            "same folder as this program on your Windows PC."
        )
        box = ctk.CTkTextbox(self.tab_chipset, width=430, height=320, font=ctk.CTkFont(size=12))
        box.pack(padx=15, pady=15)
        box.insert("1.0", info_text)
        box.configure(state="disabled")

    def log(self, message, level="normal"):
        now = datetime.datetime.now().strftime("%H:%M:%S")
        prefix = f"[{now}] "
        self.log_box.insert("end", prefix + message + "\n")
        self.log_box.see("end")

    def clear_log(self):
        self.log_box.delete("1.0", "end")

    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        port_list = [f"{p.device} - {p.description}" for p in ports]
        if not port_list:
            port_list = ["No COM Port Detected (Check Cable/Drivers)"]
        self.port_menu.configure(values=port_list)
        self.port_menu.set(port_list[0])
        self.log(f"Port scan complete: {len(ports)} port(s) found.")

    def select_img(self):
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.img"), ("All Files", "*.*")])
        if path:
            self.selected_img_path = path
            self.file_lbl.configure(text=f"Selected: {os.path.basename(path)}", text_color="#38bdf8")
            self.log(f"Loaded image file: {path}")

    def flash_partition(self):
        if not self.selected_img_path:
            self.log("ERROR: Please select an .img file first!", "error")
            return
        part = self.part_menu.get()
        cmd = ["fastboot", "flash", part, self.selected_img_path]
        self.run_cmd(cmd, f"Flashing {os.path.basename(self.selected_img_path)} to '{part}'...")

    def read_adb_info(self):
        def task():
            self.log("Reading Android device properties via ADB...")
            props = {
                "Brand": "ro.product.brand",
                "Model": "ro.product.model",
                "Device Code": "ro.product.device",
                "Android Version": "ro.build.version.release",
                "Security Patch": "ro.build.version.security_patch",
                "Chipset / Board": "ro.board.platform",
            }
            for label, prop in props.items():
                try:
                    res = subprocess.check_output(["adb", "shell", "getprop", prop], stderr=subprocess.STDOUT, text=True).strip()
                    if res:
                        self.log(f"  {label}: {res}")
                except Exception as e:
                    self.log("ERROR: No ADB device connected or USB Debugging is off.")
                    return
            self.log("Device info read complete!")

        threading.Thread(target=task, daemon=True).start()

    def run_cmd(self, cmd_list, status_msg):
        def task():
            self.log(status_msg)
            try:
                process = subprocess.Popen(
                    cmd_list, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
                )
                for line in process.stdout:
                    if line.strip():
                        self.log("  " + line.strip())
                process.wait()
                self.log("Operation finished.")
            except FileNotFoundError:
                self.log(f"ERROR: '{cmd_list[0]}.exe' not found! Put adb.exe & fastboot.exe in the app folder.")
            except Exception as e:
                self.log(f"ERROR: {str(e)}")

        threading.Thread(target=task, daemon=True).start()


if __name__ == "__main__":
    app = AndroidTechTool()
    app.mainloop()
