#!/usr/bin/env python3
"""Graphical User Interface (GUI) for Halo: Campaign Evolved Save Unlocker.

Provides a clean, visual interface without requiring command-line execution.
Strictly uses Python's standard library (tkinter, tkinter.ttk).
Includes full bilingual support (English by default, with Spanish toggle).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Ensure src/ is on sys.path
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import debugmenu
import progress_modifier as pm
import registry
import registry_data
from progress_parser import FStr, SaveFile, SaveToolError

# Try to enable Windows DPI awareness for sharp rendering
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


STRINGS = {
    "en": {
        "title": "HALO: CAMPAIGN EVOLVED — UNLOCKER",
        "game_checking": "🔄 Checking game status...",
        "game_running": "🔴 Game running ({procs}) — Close it before saving",
        "game_closed": "🟢 Game closed (Safe to edit)",
        "save_label": "Save file:",
        "btn_browse": "Browse...",
        "btn_default": "Default",
        "btn_reload": "🔄 Reload",
        "banner_warning": "⚠️ WARNING: Unlocks are permanent. They sync to Halo's servers on next launch and cannot be reversed.",
        "lang_label": "Language:",
        
        # Tabs
        "tab_quick": " 🚀 Quick Unlock ",
        "tab_skulls": " 💀 Skulls (56) ",
        "tab_laso": " 👑 LASO (13) ",
        "tab_debug": " 🛠️ Debug Menu ",
        "tab_logs": " 📁 Backups & Logs ",
        
        # Tab 1: Quick
        "cat_skulls": "Skulls",
        "cat_missions": "Missions",
        "cat_difficulties": "Difficulties",
        "cat_rally": "Rally Points",
        "hero_title": "⭐ Complete Unlock (All in 1-Click)",
        "hero_desc": "Unlocks everything in the registry: all 56 skulls, 11 missions, 91 difficulties, and 45 rally points.",
        "cb_debug": "Also enable in-game Debug Menu (Game.ini)",
        "btn_unlock_all": "🚀 UNLOCK EVERYTHING",
        "group_box_title": "Category-Specific Unlocks",
        "btn_unlock_skulls": "💀 Unlock All Skulls (56)",
        "btn_unlock_missions": "🚩 Unlock All Missions (11)",
        "btn_unlock_difficulties": "🏆 Unlock All Difficulties (91)",
        "btn_unlock_rally": "📍 Unlock All Rally Points (45)",
        
        # Tab 2: Skulls
        "search_label": "Search:",
        "filter_label": "Filter:",
        "filter_all": "All",
        "filter_locked": "Locked Only",
        "filter_unlocked": "Unlocked Only",
        "filter_hidden": "Hidden from UI",
        "btn_check_all": "Check All",
        "btn_uncheck_all": "Uncheck All",
        "btn_unlock_selected_skulls": "✨ Unlock Selected",
        "col_sel": "Sel",
        "col_skull_name": "Skull Name",
        "col_tag": "Gameplay Tag",
        "col_status": "Status",
        "col_details": "Details",
        "status_unlocked": "🟢 Unlocked",
        "status_locked": "⚪ Locked",
        "detail_hidden": "⚠️ Hidden in game UI",
        "detail_standard": "Standard",
        
        # Tab 3: LASO
        "laso_title": "👑 LASO (Legendary All Skulls On)",
        "laso_desc": "Unlocks official campaign completion tags on Legendary difficulty with all skulls enabled (13 missions).",
        "laso_progress": "LASO Progress: {unlocked} / {total} missions",
        "btn_unlock_all_laso": "👑 UNLOCK ALL LASO",
        "laso_table_title": "Campaign LASO Missions:",
        "btn_unlock_selected_laso": "✨ Unlock Selected LASO",
        "col_laso_id": "ID",
        "col_laso_mission": "Mission",
        "col_laso_tag": "Save Tag",
        "status_completed": "🟢 Completed",
        "status_pending": "⚪ Pending",
        
        # Tab 4: Debug Menu
        "debug_box_title": "In-Game Developer / Debug Menu Status",
        "debug_status_on": "Status: 🟢 ENABLED",
        "debug_status_off": "Status: ⚪ Disabled ({desc})",
        "debug_status_missing": "Status: ⚪ Not configured ({desc})",
        "btn_debug_on": "🟢 ENABLE Debug Menu",
        "btn_debug_off": "🔴 DISABLE Debug Menu",
        "debug_how_to": "How to use the Debug Menu in-game:",
        "debug_guide": (
            "1. Close the game before enabling this option.\n"
            "2. Click 'ENABLE Debug Menu'. This adds the required settings to Game.ini and marks it read-only so the game does not overwrite it.\n"
            "3. Launch Halo: Campaign Evolved.\n"
            "4. On the main menu or in-game, press 'G' to toggle the debug menu.\n"
            "5. Features: Free camera, live skull toggles, teleport, engine stats, and god mode.\n\n"
            "Note: You can disable it anytime by clicking 'DISABLE Debug Menu'."
        ),
        
        # Tab 5: Logs
        "backups_title": "Automatic Save Backups (*.bak):",
        "btn_open_folder": "📂 Open Save Folder",
        "no_backups": "  (No .bak backup files found in save folder)",
        "logs_title": "Action Log:",
        
        # Messages & Dialogs
        "msg_game_running_title": "Game Running",
        "msg_game_running_desc": "Halo is currently running ({procs}).\n\nPlease close the game completely before applying changes to prevent data corruption.",
        "msg_confirm_title": "Confirm Unlock",
        "msg_confirm_warning": (
            "{details}\n\n"
            "⚠️ CRITICAL NOTICE:\n"
            "Unlocking is permanent. Halo's servers will sync and save these unlocks "
            "the next time you start the game and they cannot be undone.\n\n"
            "Do you want to proceed and apply changes?"
        ),
        "msg_no_save": "No valid save file is loaded.",
        "msg_no_changes": "Everything in scope is already unlocked.",
        "msg_done_title": "Unlock Complete",
        "msg_done_desc": "Done!\n\nAdded {count} gameplay tags successfully.\nYou can now launch the game.",
        "msg_none_selected": "Please select at least one item from the list.",
        "msg_skulls_done": "Successfully unlocked {count} selected skull(s).",
        "msg_laso_done": "Successfully unlocked {count} LASO completion(s).",
        "msg_debug_on_confirm": "Enable the developer debug menu in Game.ini?",
        "msg_debug_on_done": "Debug menu enabled successfully.\n\nPress 'G' on the main menu to open it in-game.",
        "msg_debug_off_confirm": "Disable the developer debug menu in Game.ini?",
        "msg_debug_off_done": "Debug menu disabled.",
        "msg_error": "An error occurred:\n\n{error}",
    },
    "es": {
        "title": "HALO: CAMPAIGN EVOLVED — UNLOCKER",
        "game_checking": "🔄 Verificando estado del juego...",
        "game_running": "🔴 Juego en ejecución ({procs}) — Ciérralo antes de guardar",
        "game_closed": "🟢 Juego cerrado (Seguro para editar)",
        "save_label": "Archivo de guardado:",
        "btn_browse": "Examinar...",
        "btn_default": "Predeterminado",
        "btn_reload": "🔄 Recargar",
        "banner_warning": "⚠️ AVISO: Los desbloqueos son permanentes. Se sincronizan con los servidores de Halo al abrir el juego y no se pueden deshacer.",
        "lang_label": "Idioma:",
        
        # Tabs
        "tab_quick": " 🚀 Desbloqueo Rápido ",
        "tab_skulls": " 💀 Calaveras (56) ",
        "tab_laso": " 👑 LASO (13) ",
        "tab_debug": " 🛠️ Menú de Depuración ",
        "tab_logs": " 📁 Respaldos y Registro ",
        
        # Tab 1: Quick
        "cat_skulls": "Calaveras",
        "cat_missions": "Misiones",
        "cat_difficulties": "Dificultades",
        "cat_rally": "Puntos Reunión",
        "hero_title": "⭐ Desbloqueo Completo (Todo en 1 clic)",
        "hero_desc": "Desbloquea absolutamente todo el contenido del registro: 56 calaveras, 11 misiones, 91 dificultades y 45 puntos de control.",
        "cb_debug": "Incluir activación del Menú de Depuración (Game.ini)",
        "btn_unlock_all": "🚀 DESBLOQUEAR TODO",
        "group_box_title": "Desbloqueos por Categoría Específica",
        "btn_unlock_skulls": "💀 Desbloquear Todas las Calaveras (56)",
        "btn_unlock_missions": "🚩 Desbloquear Todas las Misiones (11)",
        "btn_unlock_difficulties": "🏆 Desbloquear Todas las Dificultades (91)",
        "btn_unlock_rally": "📍 Desbloquear Puntos de Reunión (45)",
        
        # Tab 2: Skulls
        "search_label": "Buscar:",
        "filter_label": "Filtro:",
        "filter_all": "Todas",
        "filter_locked": "Solo Bloqueadas",
        "filter_unlocked": "Solo Desbloqueadas",
        "filter_hidden": "Ocultas de UI",
        "btn_check_all": "Marcar todas",
        "btn_uncheck_all": "Desmarcar todas",
        "btn_unlock_selected_skulls": "✨ Desbloquear Marcadas",
        "col_sel": "Sel",
        "col_skull_name": "Nombre de Calavera",
        "col_tag": "Etiqueta Técnica (Tag)",
        "col_status": "Estado Actual",
        "col_details": "Detalles",
        "status_unlocked": "🟢 Desbloqueado",
        "status_locked": "⚪ Bloqueado",
        "detail_hidden": "⚠️ Oculta en UI del juego",
        "detail_standard": "Estándar",
        
        # Tab 3: LASO
        "laso_title": "👑 LASO (Legendary All Skulls On)",
        "laso_desc": "Desbloquea las etiquetas oficiales de finalización de campaña en dificultad Legendaria con todas las calaveras activas (13 misiones).",
        "laso_progress": "Progreso LASO: {unlocked} / {total} misiones",
        "btn_unlock_all_laso": "👑 DESBLOQUEAR TODO LASO",
        "laso_table_title": "Misiones de Campaña LASO:",
        "btn_unlock_selected_laso": "✨ Desbloquear LASO Seleccionadas",
        "col_laso_id": "ID",
        "col_laso_mission": "Misión",
        "col_laso_tag": "Tag de Guardado",
        "status_completed": "🟢 Completado",
        "status_pending": "⚪ Pendiente",
        
        # Tab 4: Debug Menu
        "debug_box_title": "Estado del Menú de Desarrollador / Depuración",
        "debug_status_on": "Estado: 🟢 ACTIVADO",
        "debug_status_off": "Estado: ⚪ Desactivado ({desc})",
        "debug_status_missing": "Estado: ⚪ No configurado ({desc})",
        "btn_debug_on": "🟢 ACTIVAR Menú de Depuración",
        "btn_debug_off": "🔴 DESACTIVAR Menú de Depuración",
        "debug_how_to": "¿Cómo usar el Menú de Depuración en el juego?",
        "debug_guide": (
            "1. Cierra el juego antes de activar esta opción.\n"
            "2. Haz clic en 'ACTIVAR Menú de Depuración'. Esto añade las claves necesarias en Game.ini y lo marca como solo lectura para que el juego no lo borre al salir.\n"
            "3. Inicia Halo: Campaign Evolved.\n"
            "4. En el menú principal o dentro de una partida, presiona la tecla 'G' para abrir el menú de depuración.\n"
            "5. Funcionalidades disponibles: Cámara libre, selector de calaveras en vivo, teletransporte, estadísticas del motor y más.\n\n"
            "Nota: Puedes desactivarlo en cualquier momento haciendo clic en 'DESACTIVAR Menú de Depuración'."
        ),
        
        # Tab 5: Logs
        "backups_title": "Copias de Seguridad Automáticas (*.bak):",
        "btn_open_folder": "📂 Abrir Carpeta de Guardado",
        "no_backups": "  (No se encontraron copias de seguridad .bak en la carpeta)",
        "logs_title": "Registro de Acciones (Log):",
        
        # Messages & Dialogs
        "msg_game_running_title": "Juego en Ejecución",
        "msg_game_running_desc": "El juego Halo está en ejecución ({procs}).\n\nDebes cerrar el juego por completo antes de aplicar cambios para evitar corrupción de datos.",
        "msg_confirm_title": "Confirmar Desbloqueo",
        "msg_confirm_warning": (
            "{details}\n\n"
            "⚠️ AVISO IMPORTANTE:\n"
            "El desbloqueo es permanente. Los servidores de Halo sincronizarán los desbloqueos "
            "la próxima vez que inicies el juego y no se podrán revertir.\n\n"
            "¿Deseas continuar y aplicar los cambios?"
        ),
        "msg_no_save": "No hay ningún archivo de guardado válido cargado.",
        "msg_no_changes": "Todo el contenido ya está completamente desbloqueado.",
        "msg_done_title": "Desbloqueo Completado",
        "msg_done_desc": "¡Todo listo!\n\nSe han desbloqueado {count} elementos con éxito.\nYa puedes iniciar el juego.",
        "msg_none_selected": "Por favor marca al menos un elemento de la lista.",
        "msg_skulls_done": "Se han desbloqueado {count} calaveras con éxito.",
        "msg_laso_done": "Se han desbloqueado {count} misiones LASO con éxito.",
        "msg_debug_on_confirm": "¿Deseas activar el menú de depuración en Game.ini?",
        "msg_debug_on_done": "El Menú de Depuración ha sido activado correctamente.\n\nPresiona 'G' en el menú principal para abrirlo.",
        "msg_debug_off_confirm": "¿Deseas desactivar el menú de depuración?",
        "msg_debug_off_done": "El Menú de Depuración ha sido desactivado.",
        "msg_error": "Ocurrió un error:\n\n{error}",
    },
}


class HaloUnlockerGUI:
    def __init__(self, root: tk.Tk, initial_save: Path | None = None, initial_game_ini: Path | None = None, lang: str = "en"):
        self.root = root
        self.lang = lang if lang in STRINGS else "en"
        
        self.root.title("Halo: Campaign Evolved — Save Unlocker")
        self.root.geometry("960x720")
        self.root.minsize(860, 620)

        self.save_path: Path = initial_save or pm.DEFAULT_SAVE
        self.game_ini_path: Path = initial_game_ini or debugmenu.DEFAULT_GAME_INI

        self.current_save: SaveFile | None = None
        self.original_bytes: bytes | None = None
        self.save_load_error: str | None = None

        self._game_is_running: bool = False
        self._running_procs: list[str] = []

        self.skull_checked: dict[str, bool] = {}
        self.laso_checked: dict[str, bool] = {}

        self._setup_styles()
        self._build_ui()
        self._start_game_monitor()
        self.load_save_state()

    def t(self, key: str, **kwargs) -> str:
        """Translate a string key into the current active language."""
        text = STRINGS.get(self.lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
        if kwargs:
            text = text.format(**kwargs)
        return text

    def _setup_styles(self):
        self.colors = {
            "bg_dark": "#16181d",
            "bg_card": "#21252d",
            "bg_card_hover": "#282d37",
            "bg_header": "#1b1e24",
            "accent_cyan": "#00b4d8",
            "accent_blue": "#0077b6",
            "accent_green": "#2ec4b6",
            "accent_gold": "#ffb703",
            "accent_red": "#e63946",
            "text_light": "#f8f9fa",
            "text_dim": "#a0aab8",
            "border": "#2f3542",
            "success": "#38b000",
        }

        self.root.configure(bg=self.colors["bg_dark"])

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(".", background=self.colors["bg_dark"], foreground=self.colors["text_light"], font=("Segoe UI", 9))
        style.configure("TFrame", background=self.colors["bg_dark"])
        style.configure("Card.TFrame", background=self.colors["bg_card"], relief="flat")
        style.configure("Header.TFrame", background=self.colors["bg_header"])

        style.configure("TLabel", background=self.colors["bg_dark"], foreground=self.colors["text_light"], font=("Segoe UI", 9))
        style.configure("Card.TLabel", background=self.colors["bg_card"], foreground=self.colors["text_light"], font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel", background=self.colors["bg_card"], foreground=self.colors["text_light"], font=("Segoe UI", 11, "bold"))
        style.configure("CardValue.TLabel", background=self.colors["bg_card"], foreground=self.colors["accent_cyan"], font=("Segoe UI", 14, "bold"))
        style.configure("CardSub.TLabel", background=self.colors["bg_card"], foreground=self.colors["text_dim"], font=("Segoe UI", 8))

        style.configure("TNotebook", background=self.colors["bg_dark"], tabmargins=[2, 5, 2, 0], borderwidth=0)
        style.configure("TNotebook.Tab", background=self.colors["bg_card"], foreground=self.colors["text_dim"], padding=[16, 8], font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", self.colors["accent_cyan"]), ("active", self.colors["bg_card_hover"])],
                  foreground=[("selected", "#000000"), ("active", self.colors["text_light"])])

        style.configure("Primary.TButton", background=self.colors["accent_cyan"], foreground="#000000", font=("Segoe UI", 10, "bold"), padding=[12, 6], borderwidth=0)
        style.map("Primary.TButton", background=[("active", "#90e0ef"), ("pressed", "#0077b6")])

        style.configure("TProgressbar", thickness=10, troughcolor=self.colors["bg_header"], background=self.colors["accent_cyan"])

        # Treeview styling
        style.configure("Treeview", background=self.colors["bg_card"], foreground=self.colors["text_light"], fieldbackground=self.colors["bg_card"], rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=self.colors["bg_header"], foreground=self.colors["text_light"], font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", self.colors["accent_blue"])])

    def _build_ui(self):
        # 1. Header Frame (Title, Save Location, Status indicators, Language Toggle)
        header_frame = tk.Frame(self.root, bg=self.colors["bg_header"], padx=16, pady=12)
        header_frame.pack(fill="x", side="top")

        title_box = tk.Frame(header_frame, bg=self.colors["bg_header"])
        title_box.pack(fill="x", side="top")

        self.lbl_title = tk.Label(title_box, text=self.t("title"), bg=self.colors["bg_header"], fg=self.colors["accent_cyan"], font=("Segoe UI", 14, "bold"))
        self.lbl_title.pack(side="left")

        # Right side of title box: Language selector + game status
        right_box = tk.Frame(title_box, bg=self.colors["bg_header"])
        right_box.pack(side="right")

        self.lbl_lang = tk.Label(right_box, text=self.t("lang_label"), bg=self.colors["bg_header"], fg=self.colors["text_dim"], font=("Segoe UI", 9))
        self.lbl_lang.pack(side="left", padx=(0, 4))

        self.lang_var = tk.StringVar(value="English" if self.lang == "en" else "Español")
        self.cb_lang = ttk.Combobox(right_box, textvariable=self.lang_var, values=["English", "Español"], state="readonly", width=9, font=("Segoe UI", 9))
        self.cb_lang.pack(side="left", padx=(0, 12))
        self.cb_lang.bind("<<ComboboxSelected>>", self._on_language_change)

        self.lbl_game_status = tk.Label(right_box, text=self.t("game_checking"), bg=self.colors["bg_header"], fg=self.colors["text_dim"], font=("Segoe UI", 9, "bold"), padx=6, pady=2)
        self.lbl_game_status.pack(side="left")

        # Save path row
        save_box = tk.Frame(header_frame, bg=self.colors["bg_header"], pady=6)
        save_box.pack(fill="x", side="top")

        self.lbl_save_text = tk.Label(save_box, text=self.t("save_label"), bg=self.colors["bg_header"], fg=self.colors["text_dim"], font=("Segoe UI", 9))
        self.lbl_save_text.pack(side="left", padx=(0, 8))

        self.save_entry_var = tk.StringVar(value=str(self.save_path))
        self.save_entry = tk.Entry(save_box, textvariable=self.save_entry_var, bg=self.colors["bg_dark"], fg=self.colors["text_light"], insertbackground=self.colors["text_light"], font=("Segoe UI", 9), relief="flat")
        self.save_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=3)

        self.btn_browse = tk.Button(save_box, text=self.t("btn_browse"), command=self._browse_save, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8, "bold"), padx=8, pady=2)
        self.btn_browse.pack(side="left", padx=2)

        self.btn_default = tk.Button(save_box, text=self.t("btn_default"), command=self._reset_default_save, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8), padx=8, pady=2)
        self.btn_default.pack(side="left", padx=2)

        self.btn_reload = tk.Button(save_box, text=self.t("btn_reload"), command=self.load_save_state, bg=self.colors["accent_blue"], fg="#fff", activebackground=self.colors["accent_cyan"], activeforeground="#000", relief="flat", font=("Segoe UI", 8, "bold"), padx=8, pady=2)
        self.btn_reload.pack(side="left", padx=(4, 0))

        # Warning / Safety banner
        self.banner_frame = tk.Frame(self.root, bg="#2b1e1e", padx=16, pady=6)
        self.banner_frame.pack(fill="x", side="top")

        self.lbl_banner = tk.Label(self.banner_frame, text=self.t("banner_warning"), bg="#2b1e1e", fg="#ff9999", font=("Segoe UI", 8, "bold"))
        self.lbl_banner.pack(side="left")

        # 2. Main Notebook / Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=10)

        # Tabs creation
        self.tab_quick = ttk.Frame(self.notebook)
        self.tab_skulls = ttk.Frame(self.notebook)
        self.tab_laso = ttk.Frame(self.notebook)
        self.tab_debug = ttk.Frame(self.notebook)
        self.tab_logs = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_quick, text=self.t("tab_quick"))
        self.notebook.add(self.tab_skulls, text=self.t("tab_skulls"))
        self.notebook.add(self.tab_laso, text=self.t("tab_laso"))
        self.notebook.add(self.tab_debug, text=self.t("tab_debug"))
        self.notebook.add(self.tab_logs, text=self.t("tab_logs"))

        self._build_tab_quick()
        self._build_tab_skulls()
        self._build_tab_laso()
        self._build_tab_debug()
        self._build_tab_logs()

    # ------------------------------------------------------------- Tab 1: Quick
    def _build_tab_quick(self):
        container = tk.Frame(self.tab_quick, bg=self.colors["bg_dark"], padx=14, pady=14)
        container.pack(fill="both", expand=True)

        cards_grid = tk.Frame(container, bg=self.colors["bg_dark"])
        cards_grid.pack(fill="x", side="top", pady=(0, 14))

        for col in range(4):
            cards_grid.columnconfigure(col, weight=1, uniform="card")

        self.stat_cards = {}
        items = [
            ("skulls", "cat_skulls", "56", 0),
            ("missions", "cat_missions", "11", 1),
            ("difficulties", "cat_difficulties", "91", 2),
            ("rally", "cat_rally", "45", 3),
        ]

        for key, str_key, total, col in items:
            card = tk.Frame(cards_grid, bg=self.colors["bg_card"], padx=12, pady=10, highlightbackground=self.colors["border"], highlightthickness=1)
            card.grid(row=0, column=col, padx=4, sticky="nsew")

            lbl_cat = tk.Label(card, text=self.t(str_key), bg=self.colors["bg_card"], fg=self.colors["text_dim"], font=("Segoe UI", 9, "bold"))
            lbl_cat.pack(anchor="w")

            lbl_val = tk.Label(card, text=f"0 / {total}", bg=self.colors["bg_card"], fg=self.colors["accent_cyan"], font=("Segoe UI", 13, "bold"))
            lbl_val.pack(anchor="w", pady=(2, 4))

            pb = ttk.Progressbar(card, orient="horizontal", mode="determinate", maximum=int(total), style="TProgressbar")
            pb.pack(fill="x", expand=True)

            self.stat_cards[key] = {"lbl_title": lbl_cat, "str_key": str_key, "val": lbl_val, "pb": pb, "total": int(total)}

        # Main Big Action Box (Unlock All)
        hero_box = tk.Frame(container, bg=self.colors["bg_card"], padx=20, pady=16, highlightbackground=self.colors["accent_cyan"], highlightthickness=1)
        hero_box.pack(fill="x", side="top", pady=(0, 14))

        hero_top = tk.Frame(hero_box, bg=self.colors["bg_card"])
        hero_top.pack(fill="x", side="top")

        hero_left = tk.Frame(hero_top, bg=self.colors["bg_card"])
        hero_left.pack(side="left", fill="x", expand=True)

        self.lbl_hero_title = tk.Label(hero_left, text=self.t("hero_title"), bg=self.colors["bg_card"], fg=self.colors["text_light"], font=("Segoe UI", 13, "bold"))
        self.lbl_hero_title.pack(anchor="w")

        self.lbl_hero_desc = tk.Label(hero_left, text=self.t("hero_desc"), bg=self.colors["bg_card"], fg=self.colors["text_dim"], font=("Segoe UI", 9), wraplength=520, justify="left")
        self.lbl_hero_desc.pack(anchor="w", pady=(4, 0))

        self.with_debug_var = tk.BooleanVar(value=True)
        self.cb_debug = tk.Checkbutton(hero_left, text=self.t("cb_debug"), variable=self.with_debug_var, bg=self.colors["bg_card"], fg=self.colors["accent_gold"], selectcolor=self.colors["bg_dark"], activebackground=self.colors["bg_card"], activeforeground=self.colors["accent_gold"], font=("Segoe UI", 9, "bold"))
        self.cb_debug.pack(anchor="w", pady=(8, 0))

        self.btn_unlock_all = tk.Button(hero_top, text=self.t("btn_unlock_all"), command=self._action_unlock_all, bg=self.colors["accent_cyan"], fg="#000000", activebackground="#90e0ef", activeforeground="#000", font=("Segoe UI", 11, "bold"), padx=18, pady=14, relief="flat", cursor="hand2")
        self.btn_unlock_all.pack(side="right", padx=10)

        # Individual Group Unlocks
        grp_box = tk.Frame(container, bg=self.colors["bg_card"], padx=16, pady=12, highlightbackground=self.colors["border"], highlightthickness=1)
        grp_box.pack(fill="both", expand=True)

        self.lbl_grp_box = tk.Label(grp_box, text=self.t("group_box_title"), bg=self.colors["bg_card"], fg=self.colors["text_light"], font=("Segoe UI", 11, "bold"))
        self.lbl_grp_box.pack(anchor="w", pady=(0, 10))

        btn_grid = tk.Frame(grp_box, bg=self.colors["bg_card"])
        btn_grid.pack(fill="x")
        for col in range(2):
            btn_grid.columnconfigure(col, weight=1)

        self.btn_group_skulls = tk.Button(btn_grid, text=self.t("btn_unlock_skulls"), command=lambda: self._action_unlock_group("skulls", self.t("cat_skulls")), bg=self.colors["bg_card_hover"], fg=self.colors["text_light"], activebackground=self.colors["accent_blue"], activeforeground="#fff", font=("Segoe UI", 9, "bold"), padx=12, pady=10, relief="flat", cursor="hand2")
        self.btn_group_skulls.grid(row=0, column=0, padx=6, pady=4, sticky="nsew")

        self.btn_group_missions = tk.Button(btn_grid, text=self.t("btn_unlock_missions"), command=lambda: self._action_unlock_group("missions", self.t("cat_missions")), bg=self.colors["bg_card_hover"], fg=self.colors["text_light"], activebackground=self.colors["accent_blue"], activeforeground="#fff", font=("Segoe UI", 9, "bold"), padx=12, pady=10, relief="flat", cursor="hand2")
        self.btn_group_missions.grid(row=0, column=1, padx=6, pady=4, sticky="nsew")

        self.btn_group_difficulties = tk.Button(btn_grid, text=self.t("btn_unlock_difficulties"), command=lambda: self._action_unlock_group("difficulties", self.t("cat_difficulties")), bg=self.colors["bg_card_hover"], fg=self.colors["text_light"], activebackground=self.colors["accent_blue"], activeforeground="#fff", font=("Segoe UI", 9, "bold"), padx=12, pady=10, relief="flat", cursor="hand2")
        self.btn_group_difficulties.grid(row=1, column=0, padx=6, pady=4, sticky="nsew")

        self.btn_group_rally = tk.Button(btn_grid, text=self.t("btn_unlock_rally"), command=lambda: self._action_unlock_group("rally", self.t("cat_rally")), bg=self.colors["bg_card_hover"], fg=self.colors["text_light"], activebackground=self.colors["accent_blue"], activeforeground="#fff", font=("Segoe UI", 9, "bold"), padx=12, pady=10, relief="flat", cursor="hand2")
        self.btn_group_rally.grid(row=1, column=1, padx=6, pady=4, sticky="nsew")

    # ------------------------------------------------------------ Tab 2: Skulls
    def _build_tab_skulls(self):
        container = tk.Frame(self.tab_skulls, bg=self.colors["bg_dark"], padx=14, pady=14)
        container.pack(fill="both", expand=True)

        # Toolbar (Search, Filter, Actions)
        toolbar = tk.Frame(container, bg=self.colors["bg_dark"])
        toolbar.pack(fill="x", side="top", pady=(0, 10))

        self.lbl_skull_search = tk.Label(toolbar, text=self.t("search_label"), bg=self.colors["bg_dark"], fg=self.colors["text_dim"])
        self.lbl_skull_search.pack(side="left", padx=(0, 4))

        self.skull_search_var = tk.StringVar()
        self.skull_search_var.trace_add("write", lambda *args: self._filter_skulls())
        ent_search = tk.Entry(toolbar, textvariable=self.skull_search_var, bg=self.colors["bg_card"], fg=self.colors["text_light"], insertbackground="#fff", relief="flat", font=("Segoe UI", 9), width=22)
        ent_search.pack(side="left", ipady=3, padx=(0, 12))

        self.lbl_skull_filter = tk.Label(toolbar, text=self.t("filter_label"), bg=self.colors["bg_dark"], fg=self.colors["text_dim"])
        self.lbl_skull_filter.pack(side="left", padx=(0, 4))

        self.skull_filter_var = tk.StringVar(value=self.t("filter_all"))
        self.cb_skull_filter = ttk.Combobox(toolbar, textvariable=self.skull_filter_var, values=[self.t("filter_all"), self.t("filter_locked"), self.t("filter_unlocked"), self.t("filter_hidden")], state="readonly", width=18)
        self.cb_skull_filter.pack(side="left", padx=(0, 12))
        self.cb_skull_filter.bind("<<ComboboxSelected>>", lambda e: self._filter_skulls())

        self.btn_skull_check_all = tk.Button(toolbar, text=self.t("btn_check_all"), command=self._skull_check_all, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8), padx=8, pady=3)
        self.btn_skull_check_all.pack(side="left", padx=2)

        self.btn_skull_uncheck_all = tk.Button(toolbar, text=self.t("btn_uncheck_all"), command=self._skull_uncheck_all, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8), padx=8, pady=3)
        self.btn_skull_uncheck_all.pack(side="left", padx=2)

        self.btn_unlock_selected_skulls = tk.Button(toolbar, text=self.t("btn_unlock_selected_skulls"), command=self._action_unlock_selected_skulls, bg=self.colors["accent_cyan"], fg="#000", activebackground="#90e0ef", activeforeground="#000", font=("Segoe UI", 9, "bold"), padx=12, pady=4, relief="flat", cursor="hand2")
        self.btn_unlock_selected_skulls.pack(side="right")

        # Treeview with checkable items
        tree_frame = tk.Frame(container, bg=self.colors["bg_card"], highlightbackground=self.colors["border"], highlightthickness=1)
        tree_frame.pack(fill="both", expand=True)

        cols = ("check", "name", "tag", "status", "hidden")
        self.skull_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.skull_tree.heading("check", text=self.t("col_sel"))
        self.skull_tree.heading("name", text=self.t("col_skull_name"))
        self.skull_tree.heading("tag", text=self.t("col_tag"))
        self.skull_tree.heading("status", text=self.t("col_status"))
        self.skull_tree.heading("hidden", text=self.t("col_details"))

        self.skull_tree.column("check", width=45, anchor="center")
        self.skull_tree.column("name", width=220)
        self.skull_tree.column("tag", width=260)
        self.skull_tree.column("status", width=140, anchor="center")
        self.skull_tree.column("hidden", width=180)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.skull_tree.yview)
        self.skull_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.skull_tree.pack(side="left", fill="both", expand=True)

        self.skull_tree.bind("<Button-1>", self._on_skull_click)
        self.skull_tree.bind("<space>", self._on_skull_space)

    # -------------------------------------------------------------- Tab 3: LASO
    def _build_tab_laso(self):
        container = tk.Frame(self.tab_laso, bg=self.colors["bg_dark"], padx=14, pady=14)
        container.pack(fill="both", expand=True)

        # LASO Info Card
        info_card = tk.Frame(container, bg=self.colors["bg_card"], padx=16, pady=12, highlightbackground=self.colors["accent_gold"], highlightthickness=1)
        info_card.pack(fill="x", side="top", pady=(0, 12))

        info_top = tk.Frame(info_card, bg=self.colors["bg_card"])
        info_top.pack(fill="x")

        info_left = tk.Frame(info_top, bg=self.colors["bg_card"])
        info_left.pack(side="left", fill="x", expand=True)

        self.lbl_laso_title = tk.Label(info_left, text=self.t("laso_title"), bg=self.colors["bg_card"], fg=self.colors["accent_gold"], font=("Segoe UI", 13, "bold"))
        self.lbl_laso_title.pack(anchor="w")

        self.lbl_laso_desc = tk.Label(info_left, text=self.t("laso_desc"), bg=self.colors["bg_card"], fg=self.colors["text_dim"], font=("Segoe UI", 9), wraplength=540, justify="left")
        self.lbl_laso_desc.pack(anchor="w", pady=(2, 4))

        self.lbl_laso_count = tk.Label(info_left, text=self.t("laso_progress", unlocked=0, total=13), bg=self.colors["bg_card"], fg=self.colors["accent_cyan"], font=("Segoe UI", 10, "bold"))
        self.lbl_laso_count.pack(anchor="w", pady=(2, 0))

        self.pb_laso = ttk.Progressbar(info_left, orient="horizontal", mode="determinate", maximum=13, style="TProgressbar")
        self.pb_laso.pack(fill="x", expand=True, pady=(4, 0))

        self.btn_unlock_all_laso = tk.Button(info_top, text=self.t("btn_unlock_all_laso"), command=self._action_unlock_all_laso, bg=self.colors["accent_gold"], fg="#000000", activebackground="#ffd166", activeforeground="#000", font=("Segoe UI", 10, "bold"), padx=14, pady=10, relief="flat", cursor="hand2")
        self.btn_unlock_all_laso.pack(side="right", padx=(10, 0))

        # LASO Missions Toolbar & Table
        toolbar = tk.Frame(container, bg=self.colors["bg_dark"])
        toolbar.pack(fill="x", side="top", pady=(0, 6))

        self.lbl_laso_table = tk.Label(toolbar, text=self.t("laso_table_title"), bg=self.colors["bg_dark"], fg=self.colors["text_light"], font=("Segoe UI", 10, "bold"))
        self.lbl_laso_table.pack(side="left")

        self.btn_laso_check_all = tk.Button(toolbar, text=self.t("btn_check_all"), command=self._laso_check_all, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8), padx=8, pady=2)
        self.btn_laso_check_all.pack(side="left", padx=(12, 2))

        self.btn_laso_uncheck_all = tk.Button(toolbar, text=self.t("btn_uncheck_all"), command=self._laso_uncheck_all, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8), padx=8, pady=2)
        self.btn_laso_uncheck_all.pack(side="left", padx=2)

        self.btn_unlock_selected_laso = tk.Button(toolbar, text=self.t("btn_unlock_selected_laso"), command=self._action_unlock_selected_laso, bg=self.colors["accent_cyan"], fg="#000", activebackground="#90e0ef", activeforeground="#000", font=("Segoe UI", 9, "bold"), padx=10, pady=3, relief="flat", cursor="hand2")
        self.btn_unlock_selected_laso.pack(side="right")

        tree_frame = tk.Frame(container, bg=self.colors["bg_card"], highlightbackground=self.colors["border"], highlightthickness=1)
        tree_frame.pack(fill="both", expand=True)

        cols = ("check", "mid", "name", "tag", "status")
        self.laso_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        self.laso_tree.heading("check", text=self.t("col_sel"))
        self.laso_tree.heading("mid", text=self.t("col_laso_id"))
        self.laso_tree.heading("name", text=self.t("col_laso_mission"))
        self.laso_tree.heading("tag", text=self.t("col_laso_tag"))
        self.laso_tree.heading("status", text=self.t("col_status"))

        self.laso_tree.column("check", width=45, anchor="center")
        self.laso_tree.column("mid", width=60, anchor="center")
        self.laso_tree.column("name", width=250)
        self.laso_tree.column("tag", width=330)
        self.laso_tree.column("status", width=140, anchor="center")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.laso_tree.yview)
        self.laso_tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.laso_tree.pack(side="left", fill="both", expand=True)

        self.laso_tree.bind("<Button-1>", self._on_laso_click)
        self.laso_tree.bind("<space>", self._on_laso_space)

    # ------------------------------------------------------------- Tab 4: Debug
    def _build_tab_debug(self):
        container = tk.Frame(self.tab_debug, bg=self.colors["bg_dark"], padx=16, pady=16)
        container.pack(fill="both", expand=True)

        # Status & Toggle Card
        status_card = tk.Frame(container, bg=self.colors["bg_card"], padx=20, pady=18, highlightbackground=self.colors["border"], highlightthickness=1)
        status_card.pack(fill="x", side="top", pady=(0, 14))

        self.lbl_debug_box_title = tk.Label(status_card, text=self.t("debug_box_title"), bg=self.colors["bg_card"], fg=self.colors["text_light"], font=("Segoe UI", 12, "bold"))
        self.lbl_debug_box_title.pack(anchor="w")

        self.lbl_debug_status = tk.Label(status_card, text="Status: ...", bg=self.colors["bg_card"], fg=self.colors["accent_gold"], font=("Segoe UI", 13, "bold"))
        self.lbl_debug_status.pack(anchor="w", pady=(8, 4))

        self.lbl_debug_path = tk.Label(status_card, text=f"File: {self.game_ini_path}", bg=self.colors["bg_card"], fg=self.colors["text_dim"], font=("Segoe UI", 8))
        self.lbl_debug_path.pack(anchor="w", pady=(0, 12))

        btn_row = tk.Frame(status_card, bg=self.colors["bg_card"])
        btn_row.pack(fill="x")

        self.btn_debug_on = tk.Button(btn_row, text=self.t("btn_debug_on"), command=self._action_debug_on, bg=self.colors["success"], fg="#ffffff", activebackground="#52b788", activeforeground="#fff", font=("Segoe UI", 10, "bold"), padx=14, pady=8, relief="flat", cursor="hand2")
        self.btn_debug_on.pack(side="left", padx=(0, 8))

        self.btn_debug_off = tk.Button(btn_row, text=self.t("btn_debug_off"), command=self._action_debug_off, bg=self.colors["accent_red"], fg="#ffffff", activebackground="#ff4d6d", activeforeground="#fff", font=("Segoe UI", 10, "bold"), padx=14, pady=8, relief="flat", cursor="hand2")
        self.btn_debug_off.pack(side="left", padx=4)

        # Instructions Card
        instr_card = tk.Frame(container, bg=self.colors["bg_card"], padx=20, pady=16, highlightbackground=self.colors["border"], highlightthickness=1)
        instr_card.pack(fill="both", expand=True)

        self.lbl_debug_how_to = tk.Label(instr_card, text=self.t("debug_how_to"), bg=self.colors["bg_card"], fg=self.colors["accent_cyan"], font=("Segoe UI", 11, "bold"))
        self.lbl_debug_how_to.pack(anchor="w", pady=(0, 8))

        self.lbl_debug_guide = tk.Label(instr_card, text=self.t("debug_guide"), bg=self.colors["bg_card"], fg=self.colors["text_dim"], font=("Segoe UI", 9), justify="left")
        self.lbl_debug_guide.pack(anchor="w")

    # -------------------------------------------------------------- Tab 5: Logs
    def _build_tab_logs(self):
        container = tk.Frame(self.tab_logs, bg=self.colors["bg_dark"], padx=14, pady=14)
        container.pack(fill="both", expand=True)

        top_bar = tk.Frame(container, bg=self.colors["bg_dark"])
        top_bar.pack(fill="x", side="top", pady=(0, 8))

        self.lbl_backups_title = tk.Label(top_bar, text=self.t("backups_title"), bg=self.colors["bg_dark"], fg=self.colors["text_light"], font=("Segoe UI", 10, "bold"))
        self.lbl_backups_title.pack(side="left")

        self.btn_open_folder = tk.Button(top_bar, text=self.t("btn_open_folder"), command=self._open_save_folder, bg=self.colors["bg_card"], fg=self.colors["text_light"], activebackground=self.colors["bg_card_hover"], activeforeground="#fff", relief="flat", font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        self.btn_open_folder.pack(side="right")

        # Backups listbox
        bk_frame = tk.Frame(container, bg=self.colors["bg_card"], height=120, highlightbackground=self.colors["border"], highlightthickness=1)
        bk_frame.pack(fill="x", side="top", pady=(0, 10))

        self.bk_listbox = tk.Listbox(bk_frame, bg=self.colors["bg_card"], fg=self.colors["text_light"], selectbackground=self.colors["accent_blue"], height=5, relief="flat", font=("Consolas", 8))
        bk_scroll = ttk.Scrollbar(bk_frame, orient="vertical", command=self.bk_listbox.yview)
        self.bk_listbox.configure(yscrollcommand=bk_scroll.set)
        bk_scroll.pack(side="right", fill="y")
        self.bk_listbox.pack(side="left", fill="both", expand=True)

        # Log Console
        self.lbl_logs_title = tk.Label(container, text=self.t("logs_title"), bg=self.colors["bg_dark"], fg=self.colors["text_light"], font=("Segoe UI", 10, "bold"))
        self.lbl_logs_title.pack(anchor="w", pady=(0, 4))

        log_frame = tk.Frame(container, bg=self.colors["bg_card"], highlightbackground=self.colors["border"], highlightthickness=1)
        log_frame.pack(fill="both", expand=True)

        self.txt_log = tk.Text(log_frame, bg=self.colors["bg_card"], fg=self.colors["text_light"], insertbackground="#fff", relief="flat", font=("Consolas", 9), wrap="word")
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=log_scroll.set)
        log_scroll.pack(side="right", fill="y")
        self.txt_log.pack(side="left", fill="both", expand=True)

    # ------------------------------------------------------------- Language Handling
    def _on_language_change(self, event=None):
        val = self.lang_var.get()
        self.lang = "es" if "Español" in val else "en"
        self._apply_language()

    def _apply_language(self):
        # Header & Banner
        self.lbl_title.config(text=self.t("title"))
        self.lbl_lang.config(text=self.t("lang_label"))
        self.lbl_save_text.config(text=self.t("save_label"))
        self.btn_browse.config(text=self.t("btn_browse"))
        self.btn_default.config(text=self.t("btn_default"))
        self.btn_reload.config(text=self.t("btn_reload"))
        self.lbl_banner.config(text=self.t("banner_warning"))

        # Notebook tabs
        self.notebook.tab(0, text=self.t("tab_quick"))
        self.notebook.tab(1, text=self.t("tab_skulls"))
        self.notebook.tab(2, text=self.t("tab_laso"))
        self.notebook.tab(3, text=self.t("tab_debug"))
        self.notebook.tab(4, text=self.t("tab_logs"))

        # Tab 1
        for card in self.stat_cards.values():
            card["lbl_title"].config(text=self.t(card["str_key"]))
        self.lbl_hero_title.config(text=self.t("hero_title"))
        self.lbl_hero_desc.config(text=self.t("hero_desc"))
        self.cb_debug.config(text=self.t("cb_debug"))
        self.btn_unlock_all.config(text=self.t("btn_unlock_all"))
        self.lbl_grp_box.config(text=self.t("group_box_title"))
        self.btn_group_skulls.config(text=self.t("btn_unlock_skulls"))
        self.btn_group_missions.config(text=self.t("btn_unlock_missions"))
        self.btn_group_difficulties.config(text=self.t("btn_unlock_difficulties"))
        self.btn_group_rally.config(text=self.t("btn_unlock_rally"))

        # Tab 2
        self.lbl_skull_search.config(text=self.t("search_label"))
        self.lbl_skull_filter.config(text=self.t("filter_label"))
        filters = [self.t("filter_all"), self.t("filter_locked"), self.t("filter_unlocked"), self.t("filter_hidden")]
        self.cb_skull_filter.config(values=filters)
        self.skull_filter_var.set(filters[0])
        self.btn_skull_check_all.config(text=self.t("btn_check_all"))
        self.btn_skull_uncheck_all.config(text=self.t("btn_uncheck_all"))
        self.btn_unlock_selected_skulls.config(text=self.t("btn_unlock_selected_skulls"))
        self.skull_tree.heading("check", text=self.t("col_sel"))
        self.skull_tree.heading("name", text=self.t("col_skull_name"))
        self.skull_tree.heading("tag", text=self.t("col_tag"))
        self.skull_tree.heading("status", text=self.t("col_status"))
        self.skull_tree.heading("hidden", text=self.t("col_details"))

        # Tab 3
        self.lbl_laso_title.config(text=self.t("laso_title"))
        self.lbl_laso_desc.config(text=self.t("laso_desc"))
        self.btn_unlock_all_laso.config(text=self.t("btn_unlock_all_laso"))
        self.lbl_laso_table.config(text=self.t("laso_table_title"))
        self.btn_laso_check_all.config(text=self.t("btn_check_all"))
        self.btn_laso_uncheck_all.config(text=self.t("btn_uncheck_all"))
        self.btn_unlock_selected_laso.config(text=self.t("btn_unlock_selected_laso"))
        self.laso_tree.heading("check", text=self.t("col_sel"))
        self.laso_tree.heading("mid", text=self.t("col_laso_id"))
        self.laso_tree.heading("name", text=self.t("col_laso_mission"))
        self.laso_tree.heading("tag", text=self.t("col_laso_tag"))
        self.laso_tree.heading("status", text=self.t("col_status"))

        # Tab 4
        self.lbl_debug_box_title.config(text=self.t("debug_box_title"))
        self.btn_debug_on.config(text=self.t("btn_debug_on"))
        self.btn_debug_off.config(text=self.t("btn_debug_off"))
        self.lbl_debug_how_to.config(text=self.t("debug_how_to"))
        self.lbl_debug_guide.config(text=self.t("debug_guide"))

        # Tab 5
        self.lbl_backups_title.config(text=self.t("backups_title"))
        self.btn_open_folder.config(text=self.t("btn_open_folder"))
        self.lbl_logs_title.config(text=self.t("logs_title"))

        self._update_game_status_ui()
        self._update_debug_ui()
        self._update_skulls_tab()
        self._update_laso_tab()
        self._update_backups_list()

    # ---------------------------------------------------------- State & Loading
    def log(self, message: str, level: str = "INFO"):
        stamp = time.strftime("%H:%M:%S")
        prefix = f"[{stamp}] [{level}] "
        self.txt_log.insert("end", prefix + message + "\n")
        self.txt_log.see("end")

    def _browse_save(self):
        file = filedialog.askopenfilename(
            title=self.t("btn_browse"),
            filetypes=[("Save Files (*.sav)", "*.sav"), ("All files", "*.*")],
            initialdir=str(self.save_path.parent) if self.save_path.parent.exists() else None,
        )
        if file:
            self.save_path = Path(file)
            self.save_entry_var.set(str(self.save_path))
            self.load_save_state()

    def _reset_default_save(self):
        self.save_path = pm.DEFAULT_SAVE
        self.save_entry_var.set(str(self.save_path))
        self.load_save_state()

    def _open_save_folder(self):
        folder = self.save_path.parent
        if folder.exists():
            os.startfile(str(folder))
        else:
            messagebox.showwarning("Folder Not Found", f"Directory does not exist yet:\n{folder}")

    def _start_game_monitor(self):
        def monitor():
            while True:
                try:
                    running = pm.game_running()
                    self._game_is_running = bool(running)
                    self._running_procs = running
                    self.root.after(0, self._update_game_status_ui)
                except Exception:
                    pass
                time.sleep(2.5)

        t = threading.Thread(target=monitor, daemon=True)
        t.start()

    def _update_game_status_ui(self):
        if self._game_is_running:
            self.lbl_game_status.config(text=self.t("game_running", procs=', '.join(self._running_procs)), fg=self.colors["accent_red"])
        else:
            self.lbl_game_status.config(text=self.t("game_closed"), fg=self.colors["success"])

    def load_save_state(self):
        self.log(f"Loading save state from: {self.save_path}")
        if not self.save_path.is_file():
            self.save_load_error = f"Save file not found: {self.save_path}"
            self.log(self.save_load_error, "WARNING")
            self._update_ui_empty()
            self._update_debug_ui()
            self._update_backups_list()
            return

        try:
            self.current_save, self.original_bytes = pm.load(self.save_path)
            self.save_load_error = None
            self.log(f"Save loaded successfully ({len(self.original_bytes):,} bytes, SHA: {pm.sha256(self.original_bytes)[:12]}...)")
        except Exception as ex:
            self.save_load_error = str(ex)
            self.log(f"Error reading save: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))
            self._update_ui_empty()
            return

        self._update_quick_tab()
        self._update_skulls_tab()
        self._update_laso_tab()
        self._update_debug_ui()
        self._update_backups_list()

    def _update_ui_empty(self):
        for key, card in self.stat_cards.items():
            card["val"].config(text=f"0 / {card['total']}")
            card["pb"]["value"] = 0
        self.lbl_laso_count.config(text=self.t("laso_progress", unlocked=0, total=13))
        self.pb_laso["value"] = 0

    def _update_quick_tab(self):
        if not self.current_save:
            return
        present = set(pm.container(self.current_save, pm.UNLOCKED_PATH).names)
        for name in ["skulls", "missions", "difficulties", "rally"]:
            tags = registry.group_tags(name)
            unlocked = sum(1 for t, _ in tags if t in present)
            total = len(tags)
            self.stat_cards[name]["val"].config(text=f"{unlocked} / {total}")
            self.stat_cards[name]["pb"]["value"] = unlocked

    def _update_skulls_tab(self):
        if not self.current_save:
            return
        state = pm.skull_state(self.current_save)
        for leaf in registry.SKULLS:
            if leaf not in self.skull_checked:
                self.skull_checked[leaf] = state.get(leaf, False)

        self._filter_skulls()

    def _filter_skulls(self):
        if not self.current_save:
            return
        state = pm.skull_state(self.current_save)
        search = self.skull_search_var.get().strip().lower()
        filter_mode = self.skull_filter_var.get()

        for item in self.skull_tree.get_children():
            self.skull_tree.delete(item)

        for leaf in sorted(registry.SKULLS, key=pm.friendly):
            friendly = pm.friendly(leaf)
            tag = f"{pm.TAG_PREFIX}{leaf}"
            is_unlocked = state.get(leaf, False)
            is_hidden = leaf in registry.HIDDEN_SKULLS

            # Filtering
            if search and (search not in friendly.lower() and search not in tag.lower()):
                continue

            if filter_mode in (self.t("filter_locked"), "Solo Bloqueadas", "Locked Only") and is_unlocked:
                continue
            if filter_mode in (self.t("filter_unlocked"), "Solo Desbloqueadas", "Unlocked Only") and not is_unlocked:
                continue
            if filter_mode in (self.t("filter_hidden"), "Ocultas de UI", "Hidden from UI") and not is_hidden:
                continue

            check_mark = "☑" if self.skull_checked.get(leaf, False) else "☐"
            status_text = self.t("status_unlocked") if is_unlocked else self.t("status_locked")
            details = self.t("detail_hidden") if is_hidden else self.t("detail_standard")

            self.skull_tree.insert("", "end", iid=leaf, values=(check_mark, friendly, tag, status_text, details))

    def _on_skull_click(self, event):
        item = self.skull_tree.identify_row(event.y)
        column = self.skull_tree.identify_column(event.x)
        if item and column == "#1":  # Clicked check column
            self.skull_checked[item] = not self.skull_checked.get(item, False)
            mark = "☑" if self.skull_checked[item] else "☐"
            vals = list(self.skull_tree.item(item, "values"))
            vals[0] = mark
            self.skull_tree.item(item, values=vals)

    def _on_skull_space(self, event):
        selected = self.skull_tree.selection()
        if selected:
            item = selected[0]
            self.skull_checked[item] = not self.skull_checked.get(item, False)
            mark = "☑" if self.skull_checked[item] else "☐"
            vals = list(self.skull_tree.item(item, "values"))
            vals[0] = mark
            self.skull_tree.item(item, values=vals)

    def _skull_check_all(self):
        for leaf in registry.SKULLS:
            self.skull_checked[leaf] = True
        self._filter_skulls()

    def _skull_uncheck_all(self):
        for leaf in registry.SKULLS:
            self.skull_checked[leaf] = False
        self._filter_skulls()

    def _update_laso_tab(self):
        if not self.current_save:
            return
        present = set(pm.container(self.current_save, pm.UNLOCKED_PATH).names)
        laso_missions = registry_data.DIFFICULTY_TIERS["LASO"]
        completed_count = 0

        for item in self.laso_tree.get_children():
            self.laso_tree.delete(item)

        for mid in laso_missions:
            tag = f"{registry.COMPLETION_PREFIX}LASO.{mid}"
            is_unlocked = tag in present
            if is_unlocked:
                completed_count += 1

            if mid not in self.laso_checked:
                self.laso_checked[mid] = not is_unlocked  # default check if not completed

            check_mark = "☑" if self.laso_checked.get(mid, False) else "☐"
            name = registry._MISSION_NAMES.get(mid, (mid, ""))[0]
            status_text = self.t("status_completed") if is_unlocked else self.t("status_pending")

            self.laso_tree.insert("", "end", iid=mid, values=(check_mark, mid, name, tag, status_text))

        self.lbl_laso_count.config(text=self.t("laso_progress", unlocked=completed_count, total=len(laso_missions)))
        self.pb_laso["value"] = completed_count

    def _on_laso_click(self, event):
        item = self.laso_tree.identify_row(event.y)
        column = self.laso_tree.identify_column(event.x)
        if item and column == "#1":
            self.laso_checked[item] = not self.laso_checked.get(item, False)
            mark = "☑" if self.laso_checked[item] else "☐"
            vals = list(self.laso_tree.item(item, "values"))
            vals[0] = mark
            self.laso_tree.item(item, values=vals)

    def _on_laso_space(self, event):
        selected = self.laso_tree.selection()
        if selected:
            item = selected[0]
            self.laso_checked[item] = not self.laso_checked.get(item, False)
            mark = "☑" if self.laso_checked[item] else "☐"
            vals = list(self.laso_tree.item(item, "values"))
            vals[0] = mark
            self.laso_tree.item(item, values=vals)

    def _laso_check_all(self):
        for mid in registry_data.DIFFICULTY_TIERS["LASO"]:
            self.laso_checked[mid] = True
        self._update_laso_tab()

    def _laso_uncheck_all(self):
        for mid in registry_data.DIFFICULTY_TIERS["LASO"]:
            self.laso_checked[mid] = False
        self._update_laso_tab()

    def _update_debug_ui(self):
        state = debugmenu.read_state(self.game_ini_path)
        desc = debugmenu.describe(self.game_ini_path)
        if state == debugmenu.ON:
            self.lbl_debug_status.config(text=self.t("debug_status_on"), fg=self.colors["success"])
        elif state == debugmenu.OFF:
            self.lbl_debug_status.config(text=self.t("debug_status_off", desc=desc), fg=self.colors["text_dim"])
        else:
            self.lbl_debug_status.config(text=self.t("debug_status_missing", desc=desc), fg=self.colors["text_dim"])

    def _update_backups_list(self):
        self.bk_listbox.delete(0, "end")
        if not self.save_path.parent.exists():
            return
        backups = sorted(self.save_path.parent.glob(self.save_path.name + ".bak.*"), reverse=True)
        if not backups:
            self.bk_listbox.insert("end", self.t("no_backups"))
            return
        for b in backups:
            sz = b.stat().st_size
            self.bk_listbox.insert("end", f"  {b.name}  ({sz:,} bytes)")

    # ------------------------------------------------------------- Write Safety
    def _confirm_safety(self, action_title: str, details_msg: str) -> bool:
        if self._game_is_running:
            messagebox.showerror(
                self.t("msg_game_running_title"),
                self.t("msg_game_running_desc", procs=', '.join(self._running_procs)),
            )
            return False

        msg = self.t("msg_confirm_warning", details=details_msg)
        return messagebox.askyesno(action_title, msg, icon="warning")

    # ---------------------------------------------------------- Actions / Writes
    def _action_unlock_all(self):
        if not self.current_save or not self.original_bytes:
            messagebox.showerror("Error", self.t("msg_no_save"))
            return

        if not self._confirm_safety(self.t("msg_confirm_title"), self.t("hero_desc")):
            return

        try:
            unlocked = pm.container(self.current_save, pm.UNLOCKED_PATH)
            notified = pm.container(self.current_save, pm.NOTIFIED_PATH)
            present = set(unlocked.names)

            to_add = []
            for group in ["skulls", "missions", "difficulties", "rally"]:
                for tag, conf in registry.group_tags(group):
                    if tag not in present:
                        to_add.append(tag)
                        present.add(tag)

            if not to_add:
                messagebox.showinfo("Info", self.t("msg_no_changes"))
                return

            for tag in to_add:
                unlocked.tags.append(FStr.of(tag))
                notified.tags.append(FStr.of(tag))

            pm.write_save(self.save_path, self.current_save, self.original_bytes, force=False)
            self.log(f"Success! Added {len(to_add)} gameplay tags.")

            if self.with_debug_var.get():
                res = debugmenu.set_state(True, self.game_ini_path)
                self.log(f"Debug menu enabled at {res['path']}.")

            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_done_desc", count=len(to_add)))
            self.load_save_state()

        except Exception as ex:
            self.log(f"Error writing save: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_unlock_group(self, group_name: str, display_name: str):
        if not self.current_save or not self.original_bytes:
            messagebox.showerror("Error", self.t("msg_no_save"))
            return

        if not self._confirm_safety(self.t("msg_confirm_title"), f"Unlock all items in '{display_name}'?"):
            return

        try:
            unlocked = pm.container(self.current_save, pm.UNLOCKED_PATH)
            notified = pm.container(self.current_save, pm.NOTIFIED_PATH)
            present = set(unlocked.names)

            to_add = []
            for tag, _ in registry.group_tags(group_name):
                if tag not in present:
                    to_add.append(tag)
                    present.add(tag)

            if not to_add:
                messagebox.showinfo("Info", self.t("msg_no_changes"))
                return

            for tag in to_add:
                unlocked.tags.append(FStr.of(tag))
                notified.tags.append(FStr.of(tag))

            pm.write_save(self.save_path, self.current_save, self.original_bytes, force=False)
            self.log(f"Unlocked {len(to_add)} tags in {display_name}.")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_done_desc", count=len(to_add)))
            self.load_save_state()

        except Exception as ex:
            self.log(f"Error: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_unlock_selected_skulls(self):
        if not self.current_save or not self.original_bytes:
            messagebox.showerror("Error", self.t("msg_no_save"))
            return

        selected_leaves = [leaf for leaf, chk in self.skull_checked.items() if chk]
        if not selected_leaves:
            messagebox.showwarning("Warning", self.t("msg_none_selected"))
            return

        state = pm.skull_state(self.current_save)
        to_enable = [leaf for leaf in selected_leaves if not state.get(leaf, False)]

        if not to_enable:
            messagebox.showinfo("Info", self.t("msg_no_changes"))
            return

        if not self._confirm_safety(self.t("msg_confirm_title"), f"Unlock {len(to_enable)} selected skull(s)?"):
            return

        try:
            pm.apply_toggle(self.current_save, to_enable, enable=True, notify=False)
            pm.write_save(self.save_path, self.current_save, self.original_bytes, force=False)
            self.log(f"Unlocked {len(to_enable)} selected skulls.")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_skulls_done", count=len(to_enable)))
            self.load_save_state()
        except Exception as ex:
            self.log(f"Error unlocking skulls: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_unlock_all_laso(self):
        if not self.current_save or not self.original_bytes:
            messagebox.showerror("Error", self.t("msg_no_save"))
            return

        tags = registry.laso_completion_tags()
        present = set(pm.container(self.current_save, pm.UNLOCKED_PATH).names)
        to_add = [tag for tag, _ in tags if tag not in present]

        if not to_add:
            messagebox.showinfo("Info", self.t("msg_no_changes"))
            return

        if not self._confirm_safety(self.t("msg_confirm_title"), f"Unlock LASO completion for all {len(to_add)} remaining mission(s)?"):
            return

        try:
            unlocked = pm.container(self.current_save, pm.UNLOCKED_PATH)
            notified = pm.container(self.current_save, pm.NOTIFIED_PATH)
            for tag in to_add:
                unlocked.tags.append(FStr.of(tag))
                notified.tags.append(FStr.of(tag))

            pm.write_save(self.save_path, self.current_save, self.original_bytes, force=False)
            self.log(f"Added {len(to_add)} LASO completion tags.")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_laso_done", count=len(to_add)))
            self.load_save_state()
        except Exception as ex:
            self.log(f"Error LASO: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_unlock_selected_laso(self):
        if not self.current_save or not self.original_bytes:
            messagebox.showerror("Error", self.t("msg_no_save"))
            return

        selected_mids = [mid for mid, chk in self.laso_checked.items() if chk]
        if not selected_mids:
            messagebox.showwarning("Warning", self.t("msg_none_selected"))
            return

        present = set(pm.container(self.current_save, pm.UNLOCKED_PATH).names)
        to_add = []
        for mid in selected_mids:
            tag = f"{registry.COMPLETION_PREFIX}LASO.{mid}"
            if tag not in present:
                to_add.append(tag)

        if not to_add:
            messagebox.showinfo("Info", self.t("msg_no_changes"))
            return

        if not self._confirm_safety(self.t("msg_confirm_title"), f"Unlock LASO completion for {len(to_add)} selected mission(s)?"):
            return

        try:
            unlocked = pm.container(self.current_save, pm.UNLOCKED_PATH)
            notified = pm.container(self.current_save, pm.NOTIFIED_PATH)
            for tag in to_add:
                unlocked.tags.append(FStr.of(tag))
                notified.tags.append(FStr.of(tag))

            pm.write_save(self.save_path, self.current_save, self.original_bytes, force=False)
            self.log(f"Unlocked {len(to_add)} selected LASO completions.")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_laso_done", count=len(to_add)))
            self.load_save_state()
        except Exception as ex:
            self.log(f"Error LASO: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_debug_on(self):
        if self._game_is_running:
            messagebox.showerror(self.t("msg_game_running_title"), self.t("msg_game_running_desc", procs=', '.join(self._running_procs)))
            return

        if not messagebox.askyesno(self.t("msg_confirm_title"), self.t("msg_debug_on_confirm")):
            return

        try:
            res = debugmenu.set_state(True, self.game_ini_path)
            self.log(f"Debug menu enabled: {res['before']} -> {res['after']}")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_debug_on_done"))
            self._update_debug_ui()
        except Exception as ex:
            self.log(f"Error: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))

    def _action_debug_off(self):
        if self._game_is_running:
            messagebox.showerror(self.t("msg_game_running_title"), self.t("msg_game_running_desc", procs=', '.join(self._running_procs)))
            return

        if not messagebox.askyesno(self.t("msg_confirm_title"), self.t("msg_debug_off_confirm")):
            return

        try:
            res = debugmenu.set_state(False, self.game_ini_path)
            self.log(f"Debug menu disabled: {res['before']} -> {res['after']}")
            messagebox.showinfo(self.t("msg_done_title"), self.t("msg_debug_off_done"))
            self._update_debug_ui()
        except Exception as ex:
            self.log(f"Error: {ex}", "ERROR")
            messagebox.showerror("Error", self.t("msg_error", error=str(ex)))


def launch_gui(save_path: Path | None = None, game_ini_path: Path | None = None, lang: str = "en") -> int:
    root = tk.Tk()
    app = HaloUnlockerGUI(root, initial_save=save_path, initial_game_ini=game_ini_path, lang=lang)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(launch_gui())
