#!/usr/bin/env python3
"""Pomodoro Gamification App — Yellow Mode (CustomTkinter)"""

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
import sqlite3
import threading
import math
import os
import json
import platform
import time as _time
import subprocess

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except Exception:
    TkinterDnD = None
    DND_FILES = None
from datetime import datetime, date, timedelta
from PIL import Image

import config
from config import (
    DB_FILE, BADGE_DIR, LEVEL_THRESHOLDS, SKILL_THRESHOLDS, STAT_THRESHOLDS,
    DB_NEWUI, DB_MAIN,
)
from data_manager import (
    calculate_total_time, save_session, initialize_db,
    save_note, get_notes, delete_note, rename_note,
    get_skill_confirmed_levels, confirm_skill_level,
    get_achievements_collected, mark_achievement_collected,
    get_badge_unlock_date, get_badge_unlock_info,
    get_user_skills, add_user_skill, delete_user_skill, get_skill_log,
    get_heatmap_data,
    get_stat_confirmed_levels, confirm_stat_level, get_chart_data,
    get_first_session_date, get_streak,
    get_best_periods, get_all_streaks, get_best_days_for_skill,
    get_last_session_duration,
    get_today_stats,
    get_period_stats, get_period_bounds,
    load_settings, save_settings, study_date,
)
from utils import calculate_level, format_hours
from audio_manager import play_sound, play_main_levelup, play_skill_levelup, play_stat_levelup, play_click
import audio_manager as _audio

# ── Palette ────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

_PALETTES = {
    "yellow": dict(
        BG="#f5d120", PANEL="#f9dc4a", CARD="#fce880", BORDER="#ddc800",
        DARK="#1a1200", DARK2="#3d3000", MUTED="#5c4300", DIM="#7a5f00",
        TEXT="#1a1200", SUCCESS="#14532d", DANGER="#991b1b",
    ),
    "light": dict(
        BG="#f5f5f5", PANEL="#ffffff", CARD="#ececec", BORDER="#d0d0d0",
        DARK="#111111", DARK2="#333333", MUTED="#666666", DIM="#999999",
        TEXT="#111111", SUCCESS="#14532d", DANGER="#991b1b",
    ),
    "dark": dict(
        BG="#141414", PANEL="#1e1e1e", CARD="#272727", BORDER="#333333",
        DARK="#e8e6e1", DARK2="#c0bdb8", MUTED="#888888", DIM="#555555",
        TEXT="#e8e6e1", SUCCESS="#4ade80", DANGER="#f87171",
    ),
    "warm": dict(
        BG="#fcf6e3", PANEL="#f3ecda", CARD="#e6e5e5", BORDER="#d0c8b0",
        DARK="#262626", DARK2="#3d3d3d", MUTED="#595959", DIM="#8b7040",
        TEXT="#262626", SUCCESS="#14532d", DANGER="#991b1b",
    ),
    "twinkle": dict(
        BG="#a2d8f8", PANEL="#b4c4f8", CARD="#ccb8fa", BORDER="#7888e0",
        DARK="#160840", DARK2="#32106e", MUTED="#5828a0", DIM="#7840b8",
        TEXT="#160840", SUCCESS="#0a6e5c", DANGER="#c0134e",
    ),
}
_active_palette = "yellow"

def _grad(c1, c2, t):
    r1,g1,b1 = int(c1[1:3],16),int(c1[3:5],16),int(c1[5:7],16)
    r2,g2,b2 = int(c2[1:3],16),int(c2[3:5],16),int(c2[5:7],16)
    return f"#{round(r1+(r2-r1)*t):02x}{round(g1+(g2-g1)*t):02x}{round(b1+(b2-b1)*t):02x}"

_STAT_CARD_PALETTE: list = []

def _build_stat_palette():
    global _STAT_CARD_PALETTE
    if _active_palette == "dark":
        _STAT_CARD_PALETTE = [
            (_grad("#1e2e1e", "#2a1e38", i / 15),
             _grad("#2e422e", "#3a2a50", i / 15),
             "#c8e8c8" if i < 9 else "#e8d8ff")
            for i in range(16)
        ]
    else:
        _STAT_CARD_PALETTE = [
            (_grad("#e8f4e8", "#9b7eb8", i / 15),
             _grad("#c0d4c0", "#7a5e98", i / 15),
             DARK if i < 9 else "#f0e8ff")
            for i in range(16)
        ]

def _apply_palette(name: str):
    global BG, PANEL, CARD, BORDER, DARK, DARK2, MUTED, DIM, TEXT, SUCCESS, DANGER, _active_palette
    global _ARROW_FG, _ARROW_FG_HOVER
    _active_palette = name
    p = _PALETTES[name]
    BG=p["BG"]; PANEL=p["PANEL"]; CARD=p["CARD"]; BORDER=p["BORDER"]
    DARK=p["DARK"]; DARK2=p["DARK2"]; MUTED=p["MUTED"]; DIM=p["DIM"]
    TEXT=p["TEXT"]; SUCCESS=p["SUCCESS"]; DANGER=p["DANGER"]
    if name == "yellow":
        _ARROW_FG       = "#8a7340"
        _ARROW_FG_HOVER = "#3d3000"
    elif name == "warm":
        _ARROW_FG       = "#7a6830"
        _ARROW_FG_HOVER = "#4b4428"
    elif name == "twinkle":
        _ARROW_FG       = "#5040a0"
        _ARROW_FG_HOVER = "#32106e"
    elif name == "dark":
        _ARROW_FG       = "#666666"
        _ARROW_FG_HOVER = "#cccccc"
    else:
        _ARROW_FG       = "#888888"
        _ARROW_FG_HOVER = "#333333"
    _build_stat_palette()

_ARROW_FG       = "#8a7340"
_ARROW_FG_HOVER = "#3d3000"
_apply_palette("yellow")

# Skill colors — desaturated jewel tones for light/yellow backgrounds
_SKILL_COLORS = {
    "SOZ":     "#c1666b",
    "SUR":     "#9b7eb8",
    "MATH":    "#6b7fa3",
    "JOURNAL": "#c4724a",
    "TECH":    "#4a8b8b",
    "UNI":     "#7a9e7e",
    "DESIGN":  "#b07b8e",
    "ORGA":    "#8a9a5b",
}

# Brighter variants for dark background
_SKILL_COLORS_DARK = {
    "SOZ":     "#e07a80",
    "SUR":     "#b99fd4",
    "MATH":    "#8fa8cc",
    "JOURNAL": "#e0916a",
    "TECH":    "#5eb0b0",
    "UNI":     "#96c49a",
    "DESIGN":  "#d49ab0",
    "ORGA":    "#aac070",
}

def _skill_color(sk: str) -> str:
    if _active_palette == "dark":
        return _SKILL_COLORS_DARK.get(sk, "#aaaaaa")
    return _SKILL_COLORS.get(sk, DARK)

# (bg, border, text) — level 0-15, warm yellow → dark gold, no hue drift
_SKILL_CARD_PALETTE = [
    ("#fefce8", "#e8e4d0", "#1a1200"),        # 0  — near-white cream
    ("#fef9c3", "#ddd89e", "#1a1200"),        # 1
    ("#fef08a", "#d4cc6a", "#1a1200"),        # 2
    ("#fde047", "#cab83c", "#1a1200"),        # 3
    ("#facc15", "#c09a10", "#1a1200"),        # 4
    ("#eab308", "#b08600", "#1a1200"),        # 5  — golden yellow
    ("#d4a000", "#a07800", "#1a1200"),        # 6
    ("#bc8e00", "#8c6800", "#1a1200"),        # 7
    ("#a07800", "#785800", "#fef9c3"),        # 8  — text flips light
    ("#886400", "#604800", "#fef9c3"),        # 9
    ("#6f5200", "#4e3a00", "#fef9c3"),        # 10
    ("#5a4200", "#3c2c00", "#fef9c3"),        # 11
    ("#473400", "#2e2000", "#fef9c3"),        # 12
    ("#362800", "#201600", "#fef9c3"),        # 13
    ("#281e00", "#160e00", "#fef9c3"),        # 14
    ("#1a1400", "#0a0600", "#fef9c3"),        # 15 — near-black warm
]

_SKILL_CARD_PALETTE_DARK = [
    ("#242420", "#383830", "#d4d0b8"),        # 0
    ("#2a2810", "#3a3818", "#d4d0b8"),        # 1
    ("#313010", "#424020", "#d8d4bc"),        # 2
    ("#3a3812", "#4e4c22", "#dcd8c0"),        # 3
    ("#454214", "#5c5824", "#e0dcc4"),        # 4
    ("#504e16", "#6a6628", "#e8e4cc"),        # 5
    ("#5a5618", "#78742c", "#eee9d2"),        # 6
    ("#665e1a", "#88802e", "#f4f0d8"),        # 7
    ("#726820", "#968e38", "#fefce8"),        # 8
    ("#7e7428", "#a89e44", "#fefce8"),        # 9
    ("#8a8030", "#b4aa50", "#fefce8"),        # 10
    ("#968c38", "#c0b65c", "#fefce8"),        # 11
    ("#a29840", "#ccc268", "#1a1200"),        # 12 — text flips dark
    ("#b0a84c", "#d8d074", "#1a1200"),        # 13
    ("#beb858", "#e4dc80", "#1a1200"),        # 14
    ("#ccc864", "#f0ec8c", "#1a1200"),        # 15 — bright gold on dark
]


def _skill_card_color(lvl: int):
    palette = _SKILL_CARD_PALETTE_DARK if _active_palette == "dark" else _SKILL_CARD_PALETTE
    idx = max(0, min(lvl, len(palette) - 1))
    return palette[idx]




def _stat_card_color(lvl: int):
    idx = max(0, min(lvl, len(_STAT_CARD_PALETTE) - 1))
    return _STAT_CARD_PALETTE[idx]


def _fix_scroll(sf):
    """bind_all so wheel events always reach the scroll canvas regardless of child widgets."""
    try:
        canvas = sf._parent_canvas
    except AttributeError:
        return
    def _on_wheel(event):
        lo, hi = canvas.yview()
        if (event.delta < 0 and hi >= 1.0) or (event.delta > 0 and lo <= 0.0):
            return
        canvas.yview_scroll(int(-event.delta) or (-1 if event.delta < 0 else 1), "units")
    sf.bind_all("<MouseWheel>", _on_wheel)


_STAT_RANK_HISTORY_FILE  = os.path.expanduser("~/Desktop/Pomodoro/stat_rank_history.json")
_SKILL_RANK_HISTORY_FILE = os.path.expanduser("~/Desktop/Pomodoro/skill_rank_history.json")

def _load_rank_history(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}

def _save_rank_history(path: str, today_str: str, positions: dict):
    h = _load_rank_history(path)
    h[today_str] = positions
    cutoff = (date.today() - timedelta(days=7)).isoformat()
    h = {k: v for k, v in h.items() if k >= cutoff}
    try:
        with open(path, "w") as f:
            json.dump(h, f)
    except Exception:
        pass

def _get_rank_changes(path: str, current: dict) -> dict:
    """Returns {key: (arrow, date_str)} for positions that changed in last 3 days."""
    h = _load_rank_history(path)
    today = study_date()
    changes = {}
    for days_ago in range(1, 4):
        day_str = (today - timedelta(days=days_ago)).isoformat()
        if day_str not in h:
            continue
        old = h[day_str]
        for key, cur_pos in current.items():
            if key in changes:
                continue
            old_pos = old.get(key)
            if old_pos is not None and old_pos != cur_pos:
                changes[key] = ("↑" if cur_pos < old_pos else "↓", day_str)
    return changes


def _heatmap_color(minutes: float) -> str:
    if minutes == 0:   return CARD
    if _active_palette == "dark":
        if minutes < 30:   return "#1e3a2e"
        if minutes < 90:   return "#1e5c3a"
        if minutes < 240:  return "#1a7a48"
        return "#4ade80"
    if minutes < 30:   return "#fbbf24"
    if minutes < 90:   return "#d97706"
    if minutes < 240:  return "#92400e"
    return DARK


# ── Circular Timer Canvas ──────────────────────────────────────────────────────
class RingTimer(tk.Canvas):
    SIZE = 300

    def __init__(self, parent, **kw):
        super().__init__(
            parent, width=self.SIZE, height=self.SIZE,
            bg=BG, highlightthickness=0, **kw,
        )
        self._draw(1.0, "00:00", "")

    DOT_COLOR = "#9a9690"

    def update_ring(self, fraction: float, time_str: str, sub: str = "",
                    arc_color: str = DARK2, dot_color: str | None = None):
        self._draw(fraction, time_str, sub, arc_color, dot_color or self.DOT_COLOR)

    def _draw(self, fraction: float, time_str: str, sub: str,
              arc_color: str = DARK2, dot_color: str | None = None):
        dot_color = dot_color or self.DOT_COLOR
        self.delete("all")
        cx = cy = self.SIZE // 2
        pad, w = 14, 2
        r = (self.SIZE - pad * 2) / 2
        # Thin track ring (full circle in subtle border color)
        self._arc(pad, w, BORDER, 359.99)
        # Depleting arc in dark ink
        if fraction > 0.001:
            self._arc(pad, int(w * 1.5), arc_color, fraction * 359.99)
        # Small dot at current position
        angle = math.radians(90 - fraction * 360)
        dx = cx + r * math.cos(angle)
        dy = cy - r * math.sin(angle)
        dot_r = 5
        self.create_oval(dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r,
                         fill=DARK2, outline="")
        self.create_text(cx, cy - (16 if sub else 0),
                         text=time_str, fill=DARK,
                         font=("Helvetica Neue", 54))
        if sub:
            self.create_text(cx, cy + 32, text=sub,
                             fill=DIM, font=("Helvetica", 13))

    def _arc(self, pad, width, color, extent):
        self.create_arc(
            pad, pad, self.SIZE - pad, self.SIZE - pad,
            start=90, extent=-extent,
            style="arc", outline=color, width=width,
        )


# ── Helpers ────────────────────────────────────────────────────────────────────
def mk_card(parent, bg=None, border=None, **kw) -> ctk.CTkFrame:
    return ctk.CTkFrame(parent, fg_color=bg or PANEL, corner_radius=18,
                        border_width=1, border_color=border or BORDER, **kw)


_font_cache: dict = {}

def mk_label(parent, text, size=13, weight="normal", color=None, **kw) -> ctk.CTkLabel:
    key = (size, weight)
    if key not in _font_cache:
        _font_cache[key] = ctk.CTkFont(size=size, weight=weight)
    return ctk.CTkLabel(parent, text=text, text_color=color or TEXT,
                        font=_font_cache[key], **kw)


def hide_numbers() -> bool:
    """'Hide numbers' setting: hours/percent values stay in the layout but
    get painted the same color as the background, so nothing reflows."""
    return bool(load_settings().get("hide_numbers", False))


def num_color(default, bg=None):
    """Color for a text run that is a number (hours/percent): `default`
    normally, or invisible (blended into `bg`, or BG if not given) when
    hide_numbers() is on."""
    return (bg or BG) if hide_numbers() else default


def mk_split_label(parent, parts, size=13, weight="normal", color=None, bg=None, **kw) -> ctk.CTkFrame:
    """Pack `parts` (list of (text, is_number) tuples) left-to-right as
    separate labels in one row, so a number segment can be hidden via
    num_color() without hiding the word segments beside it. Returns the row
    frame — caller still calls .pack(...)/.grid(...) on it like a label."""
    row = ctk.CTkFrame(parent, fg_color="transparent")
    base = color or TEXT
    for text, is_number in parts:
        c = num_color(base, bg) if is_number else base
        mk_label(row, text, size=size, weight=weight, color=c, **kw).pack(side="left")
    return row


def set_split_text(row: ctk.CTkFrame, parts, size=13, weight="normal", color=None, bg=None, **kw):
    """Rebuild `row` (created by mk_split_label) in place with new `parts` —
    use for a label that gets re-configured repeatedly instead of recreated."""
    for w in row.winfo_children():
        w.destroy()
    base = color or TEXT
    for text, is_number in parts:
        c = num_color(base, bg) if is_number else base
        mk_label(row, text, size=size, weight=weight, color=c, **kw).pack(side="left")


def mk_btn(parent, text, command, width=120, height=40,
           primary=False, danger=False, **kw) -> ctk.CTkButton:
    if primary:
        fg, hover, tc = DARK, DARK2, BG
    elif danger:
        fg, hover, tc = CARD, CARD, DANGER
    else:
        fg, hover, tc = CARD, BORDER, MUTED
    return ctk.CTkButton(
        parent, text=text, command=command,
        width=width, height=height, corner_radius=12,
        fg_color=fg, hover_color=hover, text_color=tc,
        border_width=1, border_color=BORDER,
        font=ctk.CTkFont(size=13, weight="bold"), **kw,
    )


def sec_title(parent, text):
    mk_label(parent, text.upper(), size=10, color=MUTED).pack(
        anchor="w", padx=16, pady=(14, 6))


def box_seg(parent, options, current, on_select, size=11, btn_w=0):
    """Rectangular bordered segmented selector matching the monochrome design."""
    row = ctk.CTkFrame(parent, fg_color="transparent")
    btns = {}
    def _sel(val):
        on_select(val)
        for v, b in btns.items():
            active = v == val
            b.configure(border_color=BORDER if active else PANEL)
    for label, val in options:
        active = val == current
        b = ctk.CTkButton(
            row, text=label, width=btn_w, height=28, corner_radius=4,
            fg_color=PANEL, hover_color=PANEL,
            border_color=BORDER if active else PANEL, border_width=1,
            text_color=MUTED,
            font=ctk.CTkFont(size=size, weight="normal"),
            command=lambda v=val: _sel(v),
        )
        b.pack(side="left", padx=(0, 6))
        btns[val] = b
    return row, btns

def seg_btn(parent, values, variable=None, command=None) -> ctk.CTkSegmentedButton:
    return ctk.CTkSegmentedButton(
        parent, values=values, variable=variable, command=command,
        selected_color=BORDER, selected_hover_color=DARK,
        unselected_color=CARD, unselected_hover_color=BORDER,
        text_color=TEXT, text_color_disabled=MUTED,
        font=ctk.CTkFont(size=12),
    )


def progress_bar(parent, color=None) -> ctk.CTkProgressBar:
    return ctk.CTkProgressBar(parent, height=6, corner_radius=3,
                               progress_color=color or DARK, fg_color=BORDER)


def icon_btn(parent, icon: str, command, size=14, **kw) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent, text=icon, command=command,
        width=30, height=30, corner_radius=8,
        fg_color="transparent", hover_color=BORDER,
        text_color=MUTED, border_width=0,
        font=ctk.CTkFont(size=size), **kw,
    )


# Registry of individually toggleable Stats-tab elements (key, label).
# Adding a new stats element only needs an entry here plus the matching
# `if key not in hidden:` block in `_refresh_stats`.
STATS_ELEMENTS = [
    ("heatmap",      "Activity"),
    ("bar_chart",    "Bar Chart"),
    ("line_chart",   "Progress Chart"),
    ("distribution", "Distribution"),
]

# Tabs that expose a per-element customize screen from Settings → App.
CUSTOMIZABLE_TABS = {"stats": STATS_ELEMENTS}


_ARROW_FG       = "#8a7340"
_ARROW_FG_HOVER = "#3d3000"

def _arrow_btn(parent, direction: str, command,
               bg: str = PANEL, w: int = 32, h: int = 26) -> tk.Canvas:
    """Minimalist 2-stroke arrow button. direction: 'down'=save, 'up'=load."""
    c = tk.Canvas(parent, width=w, height=h,
                  bg=bg, highlightthickness=0)
    cx  = w // 2
    sx  = w / 32
    sy  = h / 26
    ow  = max(3, int(6 * sx))
    kw  = dict(fill=_ARROW_FG, width=max(1, int(2 * min(sx, sy))),
               capstyle="round", joinstyle="round")
    if direction == "down":
        c.create_line(cx, int(5*sy), cx, int(16*sy), **kw)
        c.create_line(cx-ow, int(12*sy), cx, int(20*sy), cx+ow, int(12*sy), **kw)
    else:
        c.create_line(cx-ow, int(14*sy), cx, int(6*sy), cx+ow, int(14*sy), **kw)
        c.create_line(cx, int(10*sy), cx, int(21*sy), **kw)

    def _recolor(col):
        c.itemconfigure("all", fill=col)

    c.bind("<Enter>",    lambda _: _recolor(_ARROW_FG_HOVER))
    c.bind("<Leave>",    lambda _: _recolor(_ARROW_FG))
    c.bind("<Button-1>", lambda _: command())
    return c


# ── Main Application ───────────────────────────────────────────────────────────
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pomodoro")
        self.geometry("1120x740")
        self.minsize(920, 660)
        self.configure(fg_color=BG)
        self.bind("<Control-q>", lambda _: self.destroy())

        # macOS doesn't wire up a minimized Tk window's Dock icon to restore
        # it by default — clicking the icon sends the "Reopen" Apple Event,
        # which Tk otherwise ignores, leaving the window stuck minimized.
        try:
            self.createcommand(
                "::tk::mac::ReopenApplication",
                lambda: (self.deiconify(), self.lift(), self.focus_force()),
            )
        except Exception:
            pass

        self._dnd_ready = False
        if TkinterDnD is not None:
            try:
                TkinterDnD.require(self)
                self._dnd_ready = True
            except Exception:
                self._dnd_ready = False

        _s = load_settings()
        if _s["db"] == "newui":
            config.DB_FILE = DB_NEWUI
        _audio.sound_click_enabled   = _s.get("sound_click",   True)
        _audio.sound_levelup_enabled = _s.get("sound_levelup", True)
        _audio.sound_finish_enabled  = _s.get("sound_finish",  True)
        initialize_db()

        self.running        = False
        self.paused         = False
        self.seconds_left   = 0
        self.total_seconds  = 0
        self.elapsed_secs   = 0
        self.intention_text = ""
        self.selected_skill = _s["selected_skill"]
        self.timer_mode     = _s["timer_mode"]
        self._skill_edit_mode = False

        self._views: dict = {}
        self._active_view = ""
        self._theme = "yellow"
        self._startup_settings = _s
        self._settings_permanent = bool(_s.get("settings_permanent", False))

        self._build_ui()
        self._nav("timer")
        self.after(100, self._refresh_sidebar)

    # ── Layout ────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._sidebar_w = 196
        self.sidebar = ctk.CTkFrame(self, width=self._sidebar_w, fg_color=PANEL,
                                    corner_radius=0, border_width=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Header: title · settings · collapse
        self._sidebar_hdr = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self._sidebar_hdr.pack(fill="x", padx=(20, 10), pady=(28, 30))
        hdr = self._sidebar_hdr
        mk_label(hdr, "Pomodoro", size=18, weight="bold", color=DARK).pack(side="left")
        self._collapse_btn = icon_btn(hdr, "‹", self._collapse_sidebar, size=13)
        self._collapse_btn.pack(side="right")
        self._settings_circle_btn = icon_btn(hdr, "○", self._show_settings, size=13)
        # settings is always in the nav now; circle button hidden

        # Nav buttons in a collapsible sub-frame
        self._nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self._nav_frame.pack(fill="x")
        self._nav_btns: dict = {}
        _nav_items = [
            ("Timer",         "timer"),
            ("Today",         "today"),
            ("Stats",         "stats"),
            ("Skilltree",     "skills"),
            ("Achievements",  "achievements"),
            ("Records",       "records"),
            ("Skill Log",     "skilllog"),
            ("Leaderboard",   "leaderboard"),
            ("Ambience",      "ambience"),
            ("Settings",      "settings"),
        ]

        for text, key in _nav_items:
            b = ctk.CTkButton(
                self._nav_frame, text=text, anchor="w",
                height=42, corner_radius=10,
                fg_color="transparent", hover_color=BORDER,
                text_color=DIM, border_width=0,
                font=ctk.CTkFont(size=14),
                command=lambda k=key: self._nav(k),
            )
            b.pack(padx=10, pady=2, fill="x")
            self._nav_btns[key] = b

        self._apply_tab_visibility()

        # Expand button — only shown when collapsed
        self._expand_btn = icon_btn(self.sidebar, "›", self._expand_sidebar, size=13)

        self._sidebar_footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self._sidebar_footer.pack(side="bottom", fill="x", padx=14, pady=(0, 20))
        footer = self._sidebar_footer

        ctk.CTkFrame(footer, height=1, fg_color=BORDER).pack(fill="x", pady=(0, 16))

        # Hero: total hours big + delta flash
        hero = self._hero_row = ctk.CTkFrame(footer, fg_color="transparent")
        hero.pack(fill="x")
        self._total_lbl = mk_label(hero, "0.0", size=46, weight="bold", color=DARK)
        self._total_lbl.pack(side="left", padx=(4, 0))

        self._last_session_tip = None

        def _show_last_session(e):
            dur = get_last_session_duration()
            if not dur:
                return
            self.sidebar.update_idletasks()
            x = self._delta_lbl.winfo_rootx() - self.sidebar.winfo_rootx()
            y = self._delta_lbl.winfo_rooty() - self.sidebar.winfo_rooty()
            tip = tk.Label(self.sidebar, text=f"+{dur/60:.1f}h",
                           fg="#4ade80", bg=PANEL,
                           font=("Helvetica", 13, "bold"),
                           bd=0, highlightthickness=0, relief="flat")
            tip.place(x=x, y=y)
            self._last_session_tip = tip

        def _hide_last_session(_e=None):
            if self._last_session_tip:
                self._last_session_tip.destroy()
                self._last_session_tip = None

        self._total_lbl.bind("<Enter>", _show_last_session)
        self._total_lbl.bind("<Leave>", _hide_last_session)
        right_col = ctk.CTkFrame(hero, fg_color="transparent")
        right_col.pack(side="left", fill="y", padx=(6, 0), pady=(8, 0))
        mk_label(right_col, "h", size=18, weight="bold", color=DARK).pack(anchor="w")
        self._delta_lbl = mk_label(right_col, "", size=14, color="#4ade80", weight="bold")
        self._delta_lbl.pack(anchor="w", pady=(2, 0))

        self._prev_streak = 0

        # Trophy overlay (placed dynamically over the sidebar footer)
        self._trophy_overlay = None
        self._trophy_after_ids: list = []

        # Badge + level row
        mid = self._mid_row = ctk.CTkFrame(footer, fg_color="transparent")
        mid.pack(fill="x", pady=(10, 2))
        self._badge_lbl = ctk.CTkLabel(mid, text="")
        self._badge_lbl.pack(side="left")
        lvl_col = ctk.CTkFrame(mid, fg_color="transparent")
        lvl_col.pack(side="left", padx=(8, 0), anchor="center")
        self._lvl_row = ctk.CTkFrame(lvl_col, fg_color="transparent")
        self._lvl_row.pack(anchor="w")
        self._level_lbl = mk_label(self._lvl_row, "LVL", size=15, weight="bold", color=DARK)
        self._level_lbl.pack(side="left")
        self._level_num_lbl = mk_label(self._lvl_row, "0", size=15, weight="bold", color=DARK)
        self._level_num_lbl.pack(side="left")
        self._next_lbl = mk_label(lvl_col, "", size=10, color=MUTED)
        self._next_lbl.pack(anchor="w")

        self._lvl_bar = progress_bar(footer)
        self._lvl_bar.pack(fill="x", pady=(2, 0))
        self._lvl_bar.set(0)

        streak_row = self._streak_row = ctk.CTkFrame(footer, fg_color="transparent")
        streak_row.pack(anchor="center", pady=(6, 0))
        _flame_path = os.path.join(os.path.dirname(__file__), "images", "flame.png")
        self._streak_flame_lbl = ctk.CTkLabel(streak_row, text="")
        if os.path.exists(_flame_path):
            try:
                _fi = Image.open(_flame_path).resize((14, 14), Image.Resampling.LANCZOS)
                self._flame_img = ctk.CTkImage(_fi, size=(14, 14))
                self._streak_flame_lbl.configure(image=self._flame_img)
            except Exception:
                self._streak_flame_lbl.configure(text="🔥", font=ctk.CTkFont(size=11))
        else:
            self._streak_flame_lbl.configure(text="🔥", font=ctk.CTkFont(size=11))
        self._streak_flame_lbl.pack(side="left", padx=(0, 3))
        self._streak_lbl = mk_label(streak_row, "", size=11, color=MUTED)
        self._streak_lbl.pack(side="left")
        self._prev_streak = 0

        self._apply_hide_numbers_layout()

        self._prev_total = 0.0  # for delta calculation

        self.content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.content.pack(side="right", fill="both", expand=True)

    def _collapse_sidebar(self):
        # Hide all content first so width change redraws an empty strip
        self._sidebar_hdr.pack_forget()
        self._nav_frame.pack_forget()
        self._sidebar_footer.pack_forget()
        self.sidebar.configure(width=36)
        self._expand_btn.pack(pady=(20, 0), padx=4)

    def _expand_sidebar(self):
        self._expand_btn.pack_forget()
        self.sidebar.configure(width=self._sidebar_w)
        self._sidebar_hdr.pack(fill="x", padx=(20, 10), pady=(28, 30))
        self._nav_frame.pack(fill="x")
        self._sidebar_footer.pack(side="bottom", fill="x", padx=14, pady=(0, 20))

    def _apply_tab_visibility(self):
        # One-time migration: hide tabs that are new since the user's settings
        # were last written (they won't have them in hidden_tabs yet).
        s = load_settings()
        known = set(s.get("known_tabs", []))
        _new_hidden_by_default = {"skilllog"}
        newly_added = _new_hidden_by_default - known
        if newly_added:
            cur_hidden = set(s.get("hidden_tabs", []))
            cur_hidden |= newly_added
            save_settings("hidden_tabs", list(cur_hidden))
            save_settings("known_tabs", list(known | newly_added))
            s = load_settings()

        hidden = set(s.get("hidden_tabs", []))
        for btn in self._nav_btns.values():
            btn.pack_forget()
        for key, btn in self._nav_btns.items():
            if key not in hidden:
                btn.pack(padx=10, pady=2, fill="x")
        if self._active_view in hidden:
            self._nav("timer")

    def _nav(self, key: str):
        hidden = set(load_settings().get("hidden_tabs", []))
        if key in hidden:
            key = "timer"
        play_click()
        for k, b in self._nav_btns.items():
            if k == key:
                b.configure(fg_color=BORDER, text_color=TEXT)
            else:
                b.configure(fg_color="transparent", text_color=DIM)

        if self._active_view and self._active_view in self._views:
            self._views[self._active_view].pack_forget()

        if key not in self._views:
            builders = {
                "timer":        self._build_timer_view,
                "today":        self._build_today_view,
                "skills":       self._build_skills_view,
                "achievements": self._build_achievements_view,
                "stats":        self._build_stats_view,
                "records":      self._build_records_view,
                "leaderboard":  self._build_leaderboard_view,
                "skilllog":     self._build_skilllog_view,
                "ambience":     self._build_ambience_view,
                "settings":     self._build_settings_view,
            }
            self._views[key] = builders[key]()

        self._views[key].pack(fill="both", expand=True)
        self._active_view = key

        if key == "skills":         self._refresh_skills()
        elif key == "achievements": self._refresh_achievements()
        elif key == "today":        self._refresh_today()
        elif key == "stats":        self._refresh_stats()
        elif key == "records":      self._refresh_records()
        elif key == "leaderboard":  self._refresh_leaderboard()
        elif key == "skilllog":     self._refresh_skilllog()

        _scroll_frames = {
            "skills":       "_sk_scroll",
            "achievements": "_ach_scroll",
            "today":        "_today_scroll",
            "stats":        "_stats_scroll",
            "records":      "_rec_scroll",
            "leaderboard":  "_lb_scroll",
        }
        sf_attr = _scroll_frames.get(key)
        if sf_attr and hasattr(self, sf_attr):
            _fix_scroll(getattr(self, sf_attr))

    # ── Settings ──────────────────────────────────────────────────────────────
    def _show_settings(self):
        self._nav("settings")

    def _close_settings_tab(self):
        self._nav("timer")

    def _old_settings_popup(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Settings")
        dlg.geometry("280x820")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()

        # ── Max pomo duration ──────────────────────────────────────────────────
        mk_label(dlg, "Max Pomo Duration", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(16, 0))

        presets = [25, 45, 60, 90, 120]
        pill_w  = 44
        pill_container = ctk.CTkFrame(
            dlg, fg_color=CARD, corner_radius=14,
            height=32, width=len(presets) * pill_w + 4,
        )
        pill_container.pack(pady=(6, 0))
        pill_container.pack_propagate(False)

        preset_btns = {}

        def _flash():
            pill_container.configure(fg_color=BORDER)
            dlg.after(180, lambda: pill_container.configure(fg_color=CARD))

        def _select_preset(v, deselect_custom=True):
            self._pomo_max_mins = float(v)
            save_settings("pomo_max_mins", float(v))
            for val, btn in preset_btns.items():
                btn.configure(
                    fg_color=DARK if val == v else "transparent",
                    text_color=BG  if val == v else MUTED,
                )
            if deselect_custom:
                custom_entry.configure(border_color=BORDER)
            _flash()
            if not self.running:
                self._pomo_mins = min(self._pomo_mins, self._pomo_max_mins)
                total_s = int(self._pomo_mins * 60)
                m, s = divmod(total_s, 60)
                self.ring.update_ring(self._pomo_mins / self._pomo_max_mins, f"{m:02d}:{s:02d}")

        current = int(self._pomo_max_mins)
        for i, p in enumerate(presets):
            px = (2, 0) if i == 0 else (0, 2) if i == len(presets)-1 else (0, 0)
            b = ctk.CTkButton(
                pill_container, text=f"{p}", width=pill_w, height=32,
                corner_radius=12,
                fg_color=DARK if p == current else "transparent",
                hover_color=DARK2,
                text_color=BG if p == current else MUTED,
                font=ctk.CTkFont(size=11, weight="bold"),
                border_width=0,
                command=lambda v=p: _select_preset(v),
            )
            b.pack(side="left", padx=px, pady=2)
            preset_btns[p] = b

        # Custom entry row
        custom_row = ctk.CTkFrame(dlg, fg_color="transparent")
        custom_row.pack(pady=(10, 0))
        custom_entry = ctk.CTkEntry(
            custom_row, width=72, height=30, placeholder_text="custom",
            corner_radius=10, fg_color=CARD, border_color=BORDER,
            text_color=TEXT, placeholder_text_color=DIM,
            font=ctk.CTkFont(size=12), justify="center",
        )
        custom_entry.pack(side="left", padx=(0, 8))
        if current not in presets:
            custom_entry.insert(0, str(current))

        def _apply_custom(*_):
            val = custom_entry.get().strip()
            try:
                v = float(val)
                if v > 0:
                    for btn in preset_btns.values():
                        btn.configure(fg_color="transparent", text_color=MUTED)
                    custom_entry.configure(border_color=DARK)
                    _select_preset(v, deselect_custom=False)
                else:
                    raise ValueError
            except ValueError:
                custom_entry.configure(border_color=DANGER)
                dlg.after(1200, lambda: custom_entry.configure(border_color=BORDER))

        confirm_btn = ctk.CTkButton(
            custom_row, text="✓", width=30, height=30, corner_radius=10,
            fg_color=DARK, hover_color=DARK2, text_color=BG,
            font=ctk.CTkFont(size=13, weight="bold"),
            border_width=0, command=_apply_custom,
        )
        confirm_btn.pack(side="left")
        custom_entry.bind("<Return>", _apply_custom)

        # ── Timer direction ────────────────────────────────────────────────────
        mk_label(dlg, "Timer Direction", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(14, 0))

        dir_pill = ctk.CTkFrame(dlg, fg_color=CARD, corner_radius=14, height=32, width=176)
        dir_pill.pack(pady=(6, 0))
        dir_pill.pack_propagate(False)

        def _set_dir(fills: bool):
            self._timer_fills = fills
            save_settings("timer_fills", fills)
            fill_btn.configure(fg_color=DARK if fills  else "transparent",
                               text_color=BG  if fills  else MUTED)
            emp_btn.configure( fg_color=DARK if not fills else "transparent",
                               text_color=BG  if not fills else MUTED)
            dir_pill.configure(fg_color=BORDER)
            dlg.after(180, lambda: dir_pill.configure(fg_color=CARD))

        fill_btn = ctk.CTkButton(
            dir_pill, text="Fill", width=86, height=32, corner_radius=12,
            fg_color=DARK if self._timer_fills else "transparent",
            hover_color=DARK2,
            text_color=BG if self._timer_fills else MUTED,
            font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
            command=lambda: _set_dir(True),
        )
        fill_btn.pack(side="left", padx=(2, 0), pady=2)

        emp_btn = ctk.CTkButton(
            dir_pill, text="Empty", width=86, height=32, corner_radius=12,
            fg_color=DARK if not self._timer_fills else "transparent",
            hover_color=DARK2,
            text_color=BG if not self._timer_fills else MUTED,
            font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
            command=lambda: _set_dir(False),
        )
        emp_btn.pack(side="left", padx=(0, 2), pady=2)

        # ── Theme ─────────────────────────────────────────────────────────────
        mk_label(dlg, "Theme", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(14, 0))

        theme_pill = ctk.CTkFrame(dlg, fg_color=CARD, corner_radius=14, height=32, width=264)
        theme_pill.pack(pady=(6, 0))
        theme_pill.pack_propagate(False)

        yellow_btn = ctk.CTkButton(
            theme_pill, text="Yellow", width=86, height=32, corner_radius=12,
            fg_color=DARK if self._theme == "yellow" else "transparent",
            hover_color=DARK2,
            text_color=BG if self._theme == "yellow" else MUTED,
            font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
            command=lambda: self._switch_theme("yellow"),
        )
        yellow_btn.pack(side="left", padx=(2, 0), pady=2)

        light_btn = ctk.CTkButton(
            theme_pill, text="White", width=86, height=32, corner_radius=12,
            fg_color=DARK if self._theme == "light" else "transparent",
            hover_color=DARK2,
            text_color=BG if self._theme == "light" else MUTED,
            font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
            command=lambda: self._switch_theme("light"),
        )
        light_btn.pack(side="left", padx=0, pady=2)

        dark_btn = ctk.CTkButton(
            theme_pill, text="Dark", width=86, height=32, corner_radius=12,
            fg_color=DARK if self._theme == "dark" else "transparent",
            hover_color=DARK2,
            text_color=BG if self._theme == "dark" else MUTED,
            font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
            command=lambda: self._switch_theme("dark"),
        )
        dark_btn.pack(side="left", padx=(0, 2), pady=2)

        # ── DB selector ───────────────────────────────────────────────────────
        mk_label(dlg, "Database", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(16, 0))
        db_pill = ctk.CTkFrame(dlg, fg_color=CARD, corner_radius=14, height=32, width=220)
        db_pill.pack(pady=(6, 0))
        db_pill.pack_propagate(False)
        db_btns = {}

        def _select_db(key):
            config.DB_FILE  # read to avoid import issues
            for k, b in db_btns.items():
                b.configure(
                    fg_color=DARK if k == key else "transparent",
                    text_color=BG if k == key else MUTED,
                )
            self._switch_db(key)

        _cur_db = "newui" if config.DB_FILE == DB_NEWUI else "main"
        for key, label in [("newui", "DB New UI"), ("main", "DB Main")]:
            b = ctk.CTkButton(
                db_pill, text=label, width=106, height=28, corner_radius=12,
                fg_color=DARK if _cur_db == key else "transparent",
                hover_color=DARK2,
                text_color=BG if _cur_db == key else MUTED,
                font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
                command=lambda k=key: _select_db(k),
            )
            b.pack(side="left", padx=2, pady=2)
            db_btns[key] = b

        # ── Sounds ────────────────────────────────────────────────────────────
        mk_label(dlg, "Sounds", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(14, 0))
        snd_row = ctk.CTkFrame(dlg, fg_color="transparent")
        snd_row.pack(anchor="w", padx=20, pady=(6, 0))

        _snd_cfg = [
            ("element click", "sound_click",   "sound_click_enabled",   _audio.play_click),
            ("level up",      "sound_levelup",  "sound_levelup_enabled", _audio.play_main_levelup),
            ("finish",        "sound_finish",   "sound_finish_enabled",  _audio.play_sound),
        ]
        for label, setting_key, attr, preview_fn in _snd_cfg:
            cell = ctk.CTkFrame(snd_row, fg_color="transparent")
            cell.pack(side="left", padx=(0, 14))

            sq = tk.Canvas(cell, width=11, height=11, highlightthickness=0,
                           bg=PANEL)
            sq.pack(side="left", padx=(0, 5))

            lbl = mk_label(cell, label, size=12, color=MUTED)
            lbl.pack(side="left")

            def _draw(c=sq, a=attr):
                c.delete("all")
                val = getattr(_audio, a)
                fill = DARK if val else PANEL
                c.create_rectangle(0, 0, 11, 11, fill=fill,
                                   outline=DARK, width=1)

            _draw()

            def _toggle(_, a=attr, sk=setting_key, d=_draw, fn=preview_fn):
                setattr(_audio, a, not getattr(_audio, a))
                save_settings(sk, getattr(_audio, a))
                d()
                if getattr(_audio, a):
                    fn()

            sq.bind("<Button-1>", _toggle)
            lbl.bind("<Button-1>", _toggle)

        # ── Day ends at ───────────────────────────────────────────────────────
        mk_label(dlg, "Day ends at", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(14, 0))

        _end_hours = [22, 23, 0, 1, 2, 3, 4, 5]
        _eh_pill_w = 36
        end_pill = ctk.CTkFrame(
            dlg, fg_color=CARD, corner_radius=14,
            height=32, width=len(_end_hours) * _eh_pill_w + 4,
        )
        end_pill.pack(pady=(6, 0))
        end_pill.pack_propagate(False)

        _cur_end_h = load_settings().get("day_end_hour", 3)
        _eh_btns: dict = {}

        def _set_end_hour(h):
            save_settings("day_end_hour", h)
            for hh, bb in _eh_btns.items():
                bb.configure(
                    fg_color=DARK if hh == h else "transparent",
                    text_color=BG if hh == h else MUTED,
                )
            end_pill.configure(fg_color=BORDER)
            dlg.after(180, lambda: end_pill.configure(fg_color=CARD))

        for i, h in enumerate(_end_hours):
            px = (2, 0) if i == 0 else (0, 2) if i == len(_end_hours) - 1 else (0, 0)
            b = ctk.CTkButton(
                end_pill, text=str(h), width=_eh_pill_w, height=32,
                corner_radius=12,
                fg_color=DARK if h == _cur_end_h else "transparent",
                hover_color=DARK2,
                text_color=BG if h == _cur_end_h else MUTED,
                font=ctk.CTkFont(size=11, weight="bold"),
                border_width=0,
                command=lambda hh=h: _set_end_hour(hh),
            )
            b.pack(side="left", padx=px, pady=2)
            _eh_btns[h] = b

        # ── Visible tabs ──────────────────────────────────────────────────────
        mk_label(dlg, "Visible tabs", size=11, color=MUTED).pack(anchor="w", padx=20, pady=(14, 0))

        _TAB_LABELS = [
            ("Today",        "today"),
            ("Stats",        "stats"),
            ("Skilltree",    "skills"),
            ("Achievements", "achievements"),
            ("Records",      "records"),
            ("Skill Log",    "skilllog"),
            ("Leaderboard",  "leaderboard"),
        ]

        tabs_row1 = ctk.CTkFrame(dlg, fg_color="transparent")
        tabs_row1.pack(anchor="w", padx=20, pady=(6, 0))
        tabs_row2 = ctk.CTkFrame(dlg, fg_color="transparent")
        tabs_row2.pack(anchor="w", padx=20, pady=(4, 0))
        tabs_row3 = ctk.CTkFrame(dlg, fg_color="transparent")
        tabs_row3.pack(anchor="w", padx=20, pady=(4, 0))

        def _redraw_tab_sq(c, key):
            c.delete("all")
            _h = set(load_settings().get("hidden_tabs", []))
            fill = PANEL if key in _h else DARK
            c.create_rectangle(0, 0, 11, 11, fill=fill, outline=DARK, width=1)

        for i, (label, key) in enumerate(_TAB_LABELS):
            row = tabs_row1 if i < 3 else tabs_row2 if i < 6 else tabs_row3
            cell = ctk.CTkFrame(row, fg_color="transparent")
            cell.pack(side="left", padx=(0, 14))

            sq = tk.Canvas(cell, width=11, height=11, highlightthickness=0, bg=PANEL)
            sq.pack(side="left", padx=(0, 5))

            lbl = mk_label(cell, label, size=12, color=MUTED)
            lbl.pack(side="left")

            _redraw_tab_sq(sq, key)

            def _toggle_tab(_, k=key, c=sq):
                cur = set(load_settings().get("hidden_tabs", []))
                if k in cur:
                    cur.discard(k)
                else:
                    cur.add(k)
                save_settings("hidden_tabs", list(cur))
                _redraw_tab_sq(c, k)
                self._apply_tab_visibility()

            sq.bind("<Button-1>", _toggle_tab)
            lbl.bind("<Button-1>", _toggle_tab)

        log_row = ctk.CTkFrame(dlg, fg_color="transparent")
        log_row.pack(padx=20, pady=(16, 0))
        mk_btn(log_row, "Open Log", lambda: (self._open_log(), dlg.destroy()),
               width=200, height=36).pack(side="left")

        info_lbl = ctk.CTkLabel(
            log_row, text="ⓘ", width=20, height=20,
            fg_color="transparent", text_color=DIM,
            font=ctk.CTkFont(size=12),
        )
        info_lbl.pack(side="left", padx=(6, 0))

        tip_lbl = mk_label(dlg, "", size=10, color=DIM)
        tip_lbl.pack(anchor="w", padx=20)

        info_lbl.bind("<Enter>", lambda _: tip_lbl.configure(text="You need a SQLite reader to open the log"))
        info_lbl.bind("<Leave>", lambda _: tip_lbl.configure(text=""))

    # ── Settings Tab View ─────────────────────────────────────────────────────
    def _build_settings_view(self):
        outer = ctk.CTkFrame(self.content, fg_color=BG, corner_radius=0)

        # Nav column — packs first so it sits left; scroll fills the rest
        nav_col = ctk.CTkFrame(outer, fg_color=BG, width=100)
        nav_col.pack(side="left", fill="y", padx=(12, 0), pady=(16, 16))
        nav_col.pack_propagate(False)

        # Close button at bottom of nav (temp/non-permanent mode only)
        if not self._settings_permanent:
            ctk.CTkButton(
                nav_col, text="×", width=28, height=28, corner_radius=6,
                fg_color="transparent", hover_color=CARD,
                text_color=MUTED, border_width=0,
                font=ctk.CTkFont(size=14),
                command=self._close_settings_tab,
            ).pack(side="bottom", pady=(0, 4))

        scroll = ctk.CTkScrollableFrame(
            outer, fg_color=BG, corner_radius=0,
            scrollbar_button_color=BG, scrollbar_button_hover_color=BG,
        )
        scroll.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=(16, 16))
        _fix_scroll(scroll)

        _subtabs    = [("Timer","timer"),("Appearance","appearance"),
                       ("Sound","sound"),("Data","data"),("App","app")]
        _active_sub = {"key": None}
        _built      = {}
        sub_btns    = {}

        # ── Helpers ────────────────────────────────────────────────────────────
        def _section(parent, title):
            mk_label(parent, title, size=11, color=MUTED).pack(anchor="w", pady=(20, 6))

        def _seg(parent, options, current, on_select):
            row, _ = box_seg(parent, options, current, on_select, size=13)
            row.pack(anchor="w", pady=(2, 6))
            return row

        # ── Lazy builders ──────────────────────────────────────────────────────
        def _build_timer(parent):
            f = ctk.CTkFrame(parent, fg_color="transparent")

            _section(f, "Max Pomo Duration")
            preset_vals = [25, 45, 60, 90, 120]
            preset_btns = {}

            def _select_preset(v, reset_custom=True):
                self._pomo_max_mins = float(v)
                save_settings("pomo_max_mins", float(v))
                for pv, pb in preset_btns.items():
                    active = pv == v
                    pb.configure(
                        text_color=DARK if active else MUTED,
                        font=ctk.CTkFont(size=12, weight="bold" if active else "normal"),
                    )
                if reset_custom:
                    custom_entry.configure(border_color=BORDER)
                if not self.running:
                    self._pomo_mins = min(self._pomo_mins, self._pomo_max_mins)
                    total_s = int(self._pomo_mins * 60)
                    m, s = divmod(total_s, 60)
                    self.ring.update_ring(self._pomo_mins / self._pomo_max_mins, f"{m:02d}:{s:02d}")

            current_pomo = int(self._pomo_max_mins)
            preset_row = ctk.CTkFrame(f, fg_color="transparent")
            preset_row.pack(anchor="w")
            for p in preset_vals:
                active = p == current_pomo
                b = ctk.CTkButton(
                    preset_row, text=str(p), width=0, height=32,
                    fg_color="transparent", hover_color=BG,
                    text_color=DARK if active else MUTED, border_width=0,
                    font=ctk.CTkFont(size=14, weight="bold" if active else "normal"),
                    command=lambda v=p: _select_preset(v),
                )
                b.pack(side="left", padx=(0, 16))
                preset_btns[p] = b

            custom_row = ctk.CTkFrame(f, fg_color="transparent")
            custom_row.pack(anchor="w", pady=(6, 0))
            custom_entry = ctk.CTkEntry(
                custom_row, width=70, height=32, placeholder_text="min",
                corner_radius=8, fg_color=CARD, border_color=BORDER,
                text_color=TEXT, placeholder_text_color=DIM,
                font=ctk.CTkFont(size=13), justify="center",
            )
            custom_entry.pack(side="left", padx=(0, 6))
            if current_pomo not in preset_vals:
                custom_entry.insert(0, str(current_pomo))

            def _apply_custom(*_):
                val = custom_entry.get().strip()
                try:
                    v = float(val)
                    if v > 0:
                        for pb in preset_btns.values():
                            pb.configure(text_color=MUTED,
                                         font=ctk.CTkFont(size=12, weight="normal"))
                        custom_entry.configure(border_color=DARK)
                        _select_preset(v, reset_custom=False)
                    else:
                        raise ValueError
                except ValueError:
                    custom_entry.configure(border_color=DANGER)
                    outer.after(1200, lambda: custom_entry.configure(border_color=BORDER))

            ctk.CTkButton(
                custom_row, text="✓", width=32, height=32, corner_radius=8,
                fg_color=CARD, hover_color=DARK2, text_color=DARK,
                font=ctk.CTkFont(size=13, weight="bold"), border_width=0,
                command=_apply_custom,
            ).pack(side="left")
            custom_entry.bind("<Return>", _apply_custom)

            _section(f, "Timer Direction")
            _seg(f, [("Fill", True), ("Empty", False)], self._timer_fills,
                 lambda v: (setattr(self, "_timer_fills", v),
                            save_settings("timer_fills", v)))

            _section(f, "Day ends at")
            _seg(f,
                 [(str(h), h) for h in [22, 23, 0, 1, 2, 3, 4, 5]],
                 load_settings().get("day_end_hour", 3),
                 lambda v: save_settings("day_end_hour", v))

            return f

        def _build_appearance(parent):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            _section(f, "Theme")
            _seg(f, [("Yellow","yellow"),("Warm Yel","warm"),("White","light"),("Dark","dark"),("Twinkle Ocean","twinkle")],
                 self._theme, lambda k: self._switch_theme(k))
            return f

        def _build_sound(parent):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            _section(f, "Sounds")
            for label, setting_key, attr, preview_fn in [
                ("element click", "sound_click",   "sound_click_enabled",   _audio.play_click),
                ("level up",      "sound_levelup",  "sound_levelup_enabled", _audio.play_main_levelup),
                ("finish",        "sound_finish",   "sound_finish_enabled",  _audio.play_sound),
            ]:
                row = ctk.CTkFrame(f, fg_color="transparent")
                row.pack(anchor="w", pady=5)
                sq = tk.Canvas(row, width=13, height=13, highlightthickness=0, bg=BG)
                sq.pack(side="left", padx=(0, 10))
                lbl = mk_label(row, label, size=13, color=TEXT)
                lbl.pack(side="left")

                def _draw(c=sq, a=attr):
                    c.delete("all")
                    c.create_rectangle(0, 0, 13, 13,
                                       fill=DARK if getattr(_audio, a) else BG,
                                       outline=MUTED, width=1)
                _draw()

                def _toggle(_, a=attr, sk=setting_key, d=_draw, fn=preview_fn):
                    setattr(_audio, a, not getattr(_audio, a))
                    save_settings(sk, getattr(_audio, a))
                    d()
                    if getattr(_audio, a):
                        fn()

                sq.bind("<Button-1>", _toggle)
                lbl.bind("<Button-1>", _toggle)
            return f

        def _build_data(parent):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            _section(f, "Database")
            _cur_db = "newui" if config.DB_FILE == DB_NEWUI else "main"
            db_btns = _seg(f, [("DB New UI","newui"),("DB Main","main")], _cur_db,
                           lambda k: self._switch_db(k))

            _section(f, "Log")
            log_row = ctk.CTkFrame(f, fg_color="transparent")
            log_row.pack(anchor="w")
            mk_btn(log_row, "Open Log", self._open_log, width=90, height=26).pack(side="left")
            info_lbl = ctk.CTkLabel(log_row, text="ⓘ", width=18, height=18,
                                    fg_color="transparent", text_color=DIM,
                                    font=ctk.CTkFont(size=11))
            info_lbl.pack(side="left", padx=(6, 0))
            tip_lbl = mk_label(f, "", size=10, color=DIM)
            tip_lbl.pack(anchor="w")
            info_lbl.bind("<Enter>", lambda _: tip_lbl.configure(text="needs a SQLite reader"))
            info_lbl.bind("<Leave>", lambda _: tip_lbl.configure(text=""))
            return f

        def _build_app(parent):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            _section(f, "Settings Tab")

            perm_row = ctk.CTkFrame(f, fg_color="transparent")
            perm_row.pack(anchor="w", pady=5)
            perm_sq = tk.Canvas(perm_row, width=13, height=13, highlightthickness=0, bg=BG)
            perm_sq.pack(side="left", padx=(0, 10))
            mk_label(perm_row, "Always show in sidebar", size=13, color=TEXT).pack(side="left")

            def _draw_perm():
                perm_sq.delete("all")
                perm_sq.create_rectangle(0, 0, 13, 13,
                                         fill=DARK if self._settings_permanent else BG,
                                         outline=MUTED, width=1)
            _draw_perm()

            def _toggle_perm(_):
                self._settings_permanent = not self._settings_permanent
                save_settings("settings_permanent", self._settings_permanent)
                _draw_perm()
                self._rebuild_ui()

            perm_sq.bind("<Button-1>", _toggle_perm)

            _section(f, "Display")

            hide_badge_row = ctk.CTkFrame(f, fg_color="transparent")
            hide_badge_row.pack(anchor="w", pady=5)
            hide_badge_sq = tk.Canvas(hide_badge_row, width=13, height=13, highlightthickness=0, bg=BG)
            hide_badge_sq.pack(side="left", padx=(0, 10))
            mk_label(hide_badge_row, "Hide badge feature", size=13, color=TEXT).pack(side="left")

            def _draw_hide_badge():
                hide_badge_sq.delete("all")
                hide_badge_sq.create_rectangle(0, 0, 13, 13,
                    fill=DARK if load_settings().get("hide_badges") else BG,
                    outline=MUTED, width=1)
            _draw_hide_badge()

            def _toggle_hide_badge(_):
                cur = load_settings().get("hide_badges", False)
                save_settings("hide_badges", not cur)
                _draw_hide_badge()
                self._refresh_sidebar_level()
                if self._active_view == "achievements":
                    self._refresh_achievements()

            hide_badge_sq.bind("<Button-1>", _toggle_hide_badge)
            hide_badge_row.winfo_children()[-1].bind("<Button-1>", _toggle_hide_badge)

            hide_num_row = ctk.CTkFrame(f, fg_color="transparent")
            hide_num_row.pack(anchor="w", pady=5)
            hide_num_sq = tk.Canvas(hide_num_row, width=13, height=13, highlightthickness=0, bg=BG)
            hide_num_sq.pack(side="left", padx=(0, 10))
            mk_label(hide_num_row, "Hide numbers (hours & percentages)", size=13, color=TEXT).pack(side="left")

            def _draw_hide_num():
                hide_num_sq.delete("all")
                hide_num_sq.create_rectangle(0, 0, 13, 13,
                    fill=DARK if load_settings().get("hide_numbers") else BG,
                    outline=MUTED, width=1)
            _draw_hide_num()

            def _toggle_hide_num(_):
                cur = load_settings().get("hide_numbers", False)
                save_settings("hide_numbers", not cur)
                _draw_hide_num()
                # Repaint the sidebar total/level numbers in place, without
                # going through _refresh_sidebar (that would also fire the
                # delta/trophy animation for a settings toggle).
                _total = calculate_total_time()
                _level = calculate_level(_total)
                self._total_lbl.configure(text=f"{_total:.1f}", text_color=num_color(DARK, PANEL))
                self._level_num_lbl.configure(text=f"{_level}", text_color=DARK)
                if _level >= len(LEVEL_THRESHOLDS):
                    self._next_lbl.configure(text="MAX LEVEL ⭐", text_color=MUTED)
                else:
                    _upper = LEVEL_THRESHOLDS[_level]
                    self._next_lbl.configure(
                        text=f"{format_hours(_upper - _total)}", text_color=num_color(MUTED, PANEL))
                self._refresh_sidebar_level()
                self._apply_hide_numbers_layout()
                if self._active_view == "skills":
                    self._refresh_skills()
                elif self._active_view == "stats":
                    self._refresh_stats()
                elif self._active_view == "records":
                    self._refresh_records()
                elif self._active_view == "achievements":
                    self._refresh_achievements()
                elif self._active_view == "today":
                    self._refresh_today()

            hide_num_sq.bind("<Button-1>", _toggle_hide_num)
            hide_num_row.winfo_children()[-1].bind("<Button-1>", _toggle_hide_num)

            _section(f, "Visible tabs")
            _TAB_LABELS = [
                ("Today","today"),("Stats","stats"),("Skilltree","skills"),
                ("Achievements","achievements"),("Records","records"),
                ("Skill Log","skilllog"),("Leaderboard","leaderboard"),
                ("Ambience","ambience"),
            ]

            def _redraw_sq(c, key):
                c.delete("all")
                _h = set(load_settings().get("hidden_tabs", []))
                c.create_rectangle(0, 0, 13, 13,
                                   fill=BG if key in _h else DARK,
                                   outline=MUTED, width=1)

            for label, key in _TAB_LABELS:
                row = ctk.CTkFrame(f, fg_color="transparent")
                row.pack(anchor="w", pady=5)
                sq = tk.Canvas(row, width=13, height=13, highlightthickness=0, bg=BG)
                sq.pack(side="left", padx=(0, 10))
                lbl = mk_label(row, label, size=13, color=TEXT)
                lbl.pack(side="left")
                _redraw_sq(sq, key)

                def _toggle_tab(_, k=key, c=sq):
                    cur = set(load_settings().get("hidden_tabs", []))
                    cur.discard(k) if k in cur else cur.add(k)
                    save_settings("hidden_tabs", list(cur))
                    _redraw_sq(c, k)
                    self._apply_tab_visibility()

                sq.bind("<Button-1>", _toggle_tab)
                lbl.bind("<Button-1>", _toggle_tab)

                if key in CUSTOMIZABLE_TABS:
                    ctk.CTkButton(
                        row, text="⚙", command=lambda k=key: _open_customize(k),
                        width=22, height=22, corner_radius=8,
                        fg_color="transparent", hover_color=BG,
                        text_color=MUTED, border_width=0,
                        font=ctk.CTkFont(size=12),
                    ).pack(side="left", padx=(2, 0))
            return f

        def _build_customize(parent, tab_key):
            f = ctk.CTkFrame(parent, fg_color="transparent")
            icon_btn(f, "‹", lambda: _switch_sub("app"),
                     size=13).pack(anchor="w", pady=(0, 10))

            def _redraw_elem_sq(c, key):
                c.delete("all")
                _h = set(load_settings().get("hidden_stats_elements", []))
                c.create_rectangle(0, 0, 13, 13,
                                   fill=BG if key in _h else DARK,
                                   outline=MUTED, width=1)

            for elem_key, elem_label in CUSTOMIZABLE_TABS[tab_key]:
                row = ctk.CTkFrame(f, fg_color="transparent")
                row.pack(anchor="w", pady=5)
                sq = tk.Canvas(row, width=13, height=13, highlightthickness=0, bg=BG)
                sq.pack(side="left", padx=(0, 10))
                lbl = mk_label(row, elem_label, size=13, color=TEXT)
                lbl.pack(side="left")
                _redraw_elem_sq(sq, elem_key)

                def _toggle_elem(_, k=elem_key, c=sq):
                    cur = set(load_settings().get("hidden_stats_elements", []))
                    cur.discard(k) if k in cur else cur.add(k)
                    save_settings("hidden_stats_elements", list(cur))
                    _redraw_elem_sq(c, k)
                    if hasattr(self, "_stats_scroll"):
                        self._refresh_stats()

                sq.bind("<Button-1>", _toggle_elem)
                lbl.bind("<Button-1>", _toggle_elem)
            return f

        _builders = {
            "timer":      _build_timer,
            "appearance": _build_appearance,
            "sound":      _build_sound,
            "data":       _build_data,
            "app":        _build_app,
        }

        def _switch_sub(key):
            prev = _active_sub["key"]
            if prev and prev in _built:
                _built[prev].pack_forget()
            _active_sub["key"] = key
            for k, b in sub_btns.items():
                b.configure(
                    fg_color=CARD   if k==key else "transparent",
                    text_color=DARK if k==key else MUTED,
                )
            if key not in _built:
                _built[key] = _builders[key](scroll)
            _built[key].pack(fill="x", padx=28, pady=(6, 20))

        def _open_customize(tab_key):
            prev = _active_sub["key"]
            if prev and prev in _built:
                _built[prev].pack_forget()
            cache_key = ("customize", tab_key)
            _active_sub["key"] = cache_key
            for k, b in sub_btns.items():
                b.configure(
                    fg_color=CARD   if k == "app" else "transparent",
                    text_color=DARK if k == "app" else MUTED,
                )
            if cache_key not in _built:
                _built[cache_key] = _build_customize(scroll, tab_key)
            _built[cache_key].pack(fill="x", padx=28, pady=(6, 20))

        for label, key in _subtabs:
            b = ctk.CTkButton(
                nav_col, text=label, anchor="w",
                height=36, corner_radius=6,
                fg_color="transparent", hover_color=CARD,
                text_color=MUTED, border_width=0,
                font=ctk.CTkFont(size=13),
                command=lambda k=key: _switch_sub(k),
            )
            b.pack(fill="x", padx=2, pady=2)
            sub_btns[key] = b

        _switch_sub("timer")
        return outer

    def _refresh_sidebar(self):
        total = calculate_total_time()
        level = calculate_level(total)
        self._level_num_lbl.configure(text=f"{level}", text_color=DARK)

        if level >= len(LEVEL_THRESHOLDS):
            self._lvl_bar.set(1)
            self._next_lbl.configure(text="MAX LEVEL ⭐", text_color=MUTED)
        else:
            lower = LEVEL_THRESHOLDS[level - 1] if level > 0 else 0
            upper = LEVEL_THRESHOLDS[level]
            frac  = max(0.0, min((total - lower) / (upper - lower), 1.0))
            self._lvl_bar.set(frac)
            self._next_lbl.configure(
                text=f"{format_hours(upper - total)}", text_color=num_color(MUTED, PANEL))

        badge_path = os.path.join(BADGE_DIR, f"p{level}.png")
        if os.path.exists(badge_path):
            try:
                img = Image.open(badge_path).resize((48, 48), Image.Resampling.LANCZOS)
                self._badge_img = ctk.CTkImage(img, size=(48, 48))
                self._badge_lbl.configure(image=self._badge_img, text="")
            except Exception:
                pass
        self._refresh_sidebar_level()

        # Odometer + delta animation
        prev = getattr(self, "_prev_total", total)
        delta = total - prev
        if delta >= 0 and prev > 0:
            delta_mins = round(delta * 60)
            if delta_mins >= 1:
                delta_str = f"+{delta_mins} min"
            elif delta > 0:
                delta_str = f"+{delta:.2f}h"
            else:
                delta_str = "+0 min"
            self._animate_odometer(prev, total, steps=24, delay=35)
            self._show_trophy(delta_str)
            self._flash_delta(delta_str)
        else:
            self._total_lbl.configure(text=f"{total:.1f}", text_color=num_color(DARK, PANEL))
        self._prev_total = total

        # Streak
        streak = get_streak()
        prev_streak = getattr(self, "_prev_streak", streak)
        self._streak_lbl.configure(text=f"{streak}d streak")
        if streak > prev_streak and prev_streak > 0:
            self._animate_streak_bump()
        self._prev_streak = streak
        if self._active_view == "today":
            self._refresh_today()

    def _apply_hide_numbers_layout(self):
        """Hide the (now-invisible-anyway) hour hero row and the streak row
        in the sidebar footer when numbers are off, and tighten the
        remaining LVL/progress-bar block into the freed space."""
        # winfo_ismapped() is unreliable right after construction (a widget
        # stays unmapped until the next idle/event-loop cycle even though it
        # is already packed) — winfo_manager() reflects the pack registration
        # itself, so it is correct immediately.
        hide = hide_numbers()
        if hide:
            if self._hero_row.winfo_manager():
                self._hero_row.pack_forget()
            if self._streak_row.winfo_manager():
                self._streak_row.pack_forget()
            self._mid_row.pack_configure(pady=(16, 2))
        else:
            if not self._hero_row.winfo_manager():
                self._hero_row.pack(fill="x", before=self._mid_row)
            if not self._streak_row.winfo_manager():
                self._streak_row.pack(anchor="center", pady=(6, 0))
            self._mid_row.pack_configure(pady=(10, 2))

    def _refresh_sidebar_level(self):
        hide = load_settings().get("hide_badges", False)
        lvl_row = self._lvl_row
        lvl_col = lvl_row.master
        mid = lvl_col.master
        if hide:
            self._badge_lbl.pack_forget()
            # unpack lvl_col, repack it filling the full mid width so it centers
            lvl_col.pack_forget()
            lvl_col.pack(fill="x", expand=True)
            f = ctk.CTkFont(size=19, weight="bold")
            self._level_lbl.configure(font=f)
            self._level_num_lbl.configure(font=f)
            self._next_lbl.configure(font=ctk.CTkFont(size=11), anchor="center")
            lvl_row.pack_configure(anchor="center")
            self._next_lbl.pack_configure(anchor="center")
        else:
            self._badge_lbl.pack_forget()
            self._badge_lbl.pack(side="left")
            lvl_col.pack_forget()
            lvl_col.pack(side="left", padx=(8, 0), anchor="center")
            f = ctk.CTkFont(size=15, weight="bold")
            self._level_lbl.configure(font=f)
            self._level_num_lbl.configure(font=f)
            self._next_lbl.configure(font=ctk.CTkFont(size=10), anchor="w")
            lvl_row.pack_configure(anchor="w")
            self._next_lbl.pack_configure(anchor="w")

    def _animate_streak_bump(self, step=0, steps=10):
        if step > steps:
            self._streak_lbl.configure(text_color=MUTED)
            return
        t = step / steps
        # pulse: bright orange → MUTED
        r = int(0xf9 - (0xf9 - 0x5c) * t)
        g = int(0x73 - (0x73 - 0x43) * t)
        b = int(0x10 - (0x10 - 0x00) * t)
        self._streak_lbl.configure(text_color=f"#{r:02x}{g:02x}{b:02x}")
        self.after(40, lambda: self._animate_streak_bump(step + 1, steps))

    def _flash_delta(self, text: str):
        if getattr(self, "_last_session_tip", None):
            self._last_session_tip.destroy()
            self._last_session_tip = None
        self.sidebar.update_idletasks()
        x = self._delta_lbl.winfo_rootx() - self.sidebar.winfo_rootx()
        y = self._delta_lbl.winfo_rooty() - self.sidebar.winfo_rooty()
        tip = tk.Label(self.sidebar, text=text,
                       fg="#4ade80", bg=PANEL,
                       font=("Helvetica", 13, "bold"),
                       bd=0, highlightthickness=0, relief="flat")
        tip.place(x=x, y=y)
        self._last_session_tip = tip
        self.after(3000, lambda: tip.destroy() if tip.winfo_exists() else None)

    def _show_trophy(self, delta_str: str):
        # Cancel any previous trophy
        for aid in getattr(self, "_trophy_after_ids", []):
            try:
                self.after_cancel(aid)
            except Exception:
                pass
        self._trophy_after_ids = []
        if self._trophy_overlay:
            try:
                self._trophy_overlay.destroy()
            except Exception:
                pass
            self._trophy_overlay = None

        sidebar = self.sidebar
        sidebar.update_idletasks()
        sw = sidebar.winfo_width()
        sh = sidebar.winfo_height()

        # Build overlay on the sidebar
        ov = tk.Frame(sidebar, bg=DARK, bd=0, highlightthickness=0)
        # Place it at the bottom, full width, tall enough for big text
        ov_h = 110
        ov.place(x=0, y=sh, width=sw, height=ov_h)
        self._trophy_overlay = ov

        ov_inner = DARK2 if _active_palette == "yellow" else "#222222"
        ov_accent = "#fbbf24" if _active_palette == "yellow" else "#3b82f6"
        # Inner glow ring (subtle border)
        inner = tk.Frame(ov, bg=ov_inner, bd=0)
        inner.place(x=4, y=4, width=sw - 8, height=ov_h - 8)

        # Big delta text
        big = tk.Label(
            inner, text=delta_str,
            font=("", 34, "bold"),
            fg=ov_accent, bg=ov_inner,
            anchor="center",
        )
        big.place(relx=0.5, rely=0.38, anchor="center")

        sub = tk.Label(
            inner, text="saved ✓",
            font=("", 11),
            fg="#86efac", bg=ov_inner,
            anchor="center",
        )
        sub.place(relx=0.5, rely=0.74, anchor="center")

        # Slide in from bottom (ease-out)
        target_y = sh - ov_h - 8

        def _slide_in(step=0, steps=12):
            t = step / steps
            t_ease = 1 - (1 - t) ** 3
            y = sh + (target_y - sh) * t_ease
            if ov.winfo_exists():
                ov.place(x=0, y=int(y), width=sw, height=ov_h)
            if step < steps:
                aid = self.after(18, lambda: _slide_in(step + 1, steps))
                self._trophy_after_ids.append(aid)
            else:
                # Schedule slide out after hold
                aid2 = self.after(1200, _slide_out)
                self._trophy_after_ids.append(aid2)

        def _slide_out(step=0, steps=10):
            t = step / steps
            t_ease = t ** 2
            y = target_y + (sh - target_y) * t_ease
            if ov.winfo_exists():
                ov.place(x=0, y=int(y), width=sw, height=ov_h)
            if step < steps:
                aid = self.after(22, lambda: _slide_out(step + 1, steps))
                self._trophy_after_ids.append(aid)
            else:
                if ov.winfo_exists():
                    ov.destroy()
                self._trophy_overlay = None

        _slide_in()

    def _animate_odometer(self, start: float, end: float, steps: int, delay: int, step: int = 0):
        if hide_numbers():
            self._total_lbl.configure(text=f"{end:.1f}", text_color=PANEL)
            return
        if step > steps:
            self._total_lbl.configure(text=f"{end:.1f}", text_color=DARK)
            return
        t = step / steps
        t_ease = 1 - (1 - t) ** 3
        val = start + (end - start) * t_ease
        # bright golden burst at start → settle to DARK
        brightness = max(0, 1 - t * 1.6)
        r = int(0x1a + (0xff - 0x1a) * brightness)
        g = int(0x12 + (0xbb - 0x12) * brightness)
        col = f"#{r:02x}{g:02x}00"
        self._total_lbl.configure(text=f"{val:.1f}", text_color=col)
        self.after(delay, lambda: self._animate_odometer(start, end, steps, delay, step + 1))

    # ── Theme switch ─────────────────────────────────────────────────────────
    def _rebuild_ui(self):
        prev_view = self._active_view
        self.running = False
        for v in self._views.values():
            v.destroy()
        self._views = {}
        self.sidebar.destroy()
        self.content.destroy()
        self.configure(fg_color=BG)
        self._build_ui()
        self._nav("settings")
        self.after(100, self._refresh_sidebar)

    def _switch_theme(self, name: str):
        if name == self._theme:
            return
        self._theme = name
        _apply_palette(name)
        ctk.set_appearance_mode("dark" if name == "dark" else "light")
        # Stop any running timer to avoid dangling callbacks
        was_running = self.running
        self.running = False
        prev_view = self._active_view
        # Destroy all built views and sidebar
        for v in self._views.values():
            v.destroy()
        self._views = {}
        self.sidebar.destroy()
        self.content.destroy()
        self.configure(fg_color=BG)
        self._build_ui()
        self._nav(prev_view or "timer")
        self.after(100, self._refresh_sidebar)

    # ── DB switch ─────────────────────────────────────────────────────────────
    def _switch_db(self, db_key: str):
        new_path = DB_NEWUI if db_key == "newui" else DB_MAIN
        if config.DB_FILE == new_path:
            return
        config.DB_FILE = new_path
        save_settings("db", "newui" if new_path == DB_NEWUI else "main")
        from data_manager import initialize_db as _init
        _init()
        prev_view = self._active_view
        self.running = False
        for v in self._views.values():
            v.destroy()
        self._views = {}
        self.sidebar.destroy()
        self.content.destroy()
        self.configure(fg_color=BG)
        self._build_ui()
        self._nav(prev_view or "timer")
        self.after(100, self._refresh_sidebar)

    # ── Timer View ────────────────────────────────────────────────────────────
    def _build_timer_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)

        body = ctk.CTkFrame(view, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=(22, 18))

        # ── Left ─────────────────────────────────────────────────────────────
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=(8, 10))

        self._mode_state = "Pomodoro"
        # True while viewing the *other* mode than the one with the
        # running/paused session — the ring shows "ERROR" instead of a
        # fresh timer, so switching never discards or resets that session.
        self._mode_away = False
        self._auto_paused_for_switch = False

        def _set_mode(mode):
            if self.running and mode != self.timer_mode:
                # Leaving the session's own mode: pause it (unless the user
                # had already paused it themselves) and show a placeholder
                # instead of a fresh/reset timer for the other mode.
                if not self.paused:
                    self._on_pause()
                    self._auto_paused_for_switch = True
                self._mode_away = True
                self._mode_state = mode
                _refresh_mode_btns()
                self.ring.update_ring(0, "ERROR")
                self._lap_lbl.place_forget()
                self.pause_btn.configure(state="disabled")
                self.stop_btn.configure(state="disabled")
                return
            if self._mode_away and mode == self.timer_mode:
                # Back on the session's own mode: resume right where it was.
                self._mode_away = False
                self._mode_state = mode
                _refresh_mode_btns()
                if self._auto_paused_for_switch and self.paused:
                    self._on_pause()
                self._auto_paused_for_switch = False
                self.pause_btn.configure(state="normal")
                self.stop_btn.configure(state="normal")
                return
            if self.running:
                return  # already on the running session's own mode
            self._mode_state = mode
            _refresh_mode_btns()
            self._on_mode_change(mode)

        def _refresh_mode_btns():
            m = self._mode_state
            self._mode_btn_pomo.configure(
                border_color=DARK if m == "Pomodoro" else BORDER,
                text_color=DARK if m == "Pomodoro" else MUTED,
            )
            self._mode_btn_open.configure(
                border_color=DARK if m == "Open Timer" else BORDER,
                text_color=DARK if m == "Open Timer" else MUTED,
            )

        _mode_row = ctk.CTkFrame(left, fg_color="transparent")
        _mode_row.pack(pady=(16, 0))
        self._mode_btn_pomo = ctk.CTkButton(
            _mode_row, text="POMO", width=80, height=30, corner_radius=0,
            fg_color="transparent", hover_color=BG,
            border_width=1, border_color=DARK,
            text_color=DARK, font=ctk.CTkFont(size=11),
            command=lambda: _set_mode("Pomodoro"),
        )
        self._mode_btn_pomo.pack(side="left")
        self._mode_btn_open = ctk.CTkButton(
            _mode_row, text="OPEN", width=80, height=30, corner_radius=0,
            fg_color="transparent", hover_color=BG,
            border_width=1, border_color=BORDER,
            text_color=MUTED, font=ctk.CTkFont(size=11),
            command=lambda: _set_mode("Open Timer"),
        )
        self._mode_btn_open.pack(side="left")

        # keep a dummy .set() / .get() interface so _on_mode_change still works
        class _FakeSeg:
            def __init__(self, ref): self._ref = ref
            def set(self, v): pass
            def get(self): return self._ref._mode_state
        self.mode_seg = _FakeSeg(self)

        self.ring = RingTimer(left)
        self.ring.pack(pady=(8, 8))

        # Lap multiplier badge (shown in open mode when elapsed > 1 revolution)
        self._lap_lbl = ctk.CTkLabel(
            self.ring, text="", width=34, height=22,
            corner_radius=8, fg_color=DARK, text_color=BG,
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        # placed at top-right of the ring canvas; shown/hidden dynamically

        self._pomo_mins     = 25.0
        self._pomo_max_mins = self._startup_settings.get("pomo_max_mins", 90.0)
        self._timer_fills   = self._startup_settings.get("timer_fills", False)
        self._dragging      = False

        def _angle_to_mins(e):
            # 12 o'clock = 0 min, clockwise; full circle = _pomo_max_mins
            cx = cy = RingTimer.SIZE // 2
            a    = math.degrees(math.atan2(e.x - cx, cy - e.y)) % 360
            mins = a / 360.0 * self._pomo_max_mins
            # clamp at max: if already near max and angle wraps near 0, hold at max
            thresh = self._pomo_max_mins * 0.12
            if self._pomo_mins >= self._pomo_max_mins - thresh and mins < thresh:
                return self._pomo_max_mins
            # clamp at min: if already near 0 and angle wraps near max, hold at min
            if self._pomo_mins <= thresh and mins > self._pomo_max_mins - thresh:
                return 0.25
            return max(0.25, min(self._pomo_max_mins, mins))

        def _update_ring(mins):
            total_s = int(mins * 60)
            m, s = divmod(total_s, 60)
            self.ring.update_ring(mins / self._pomo_max_mins, f"{m:02d}:{s:02d}")

        def _ring_press(e):
            if self.timer_mode != "Pomodoro" or self.running:
                return
            self._dragging = True
            self._pomo_mins = _angle_to_mins(e)
            _update_ring(self._pomo_mins)
            

        def _ring_drag(e):
            if not self._dragging:
                return
            self._pomo_mins = _angle_to_mins(e)
            _update_ring(self._pomo_mins)

        def _ring_release(e):
            if not self._dragging:
                return
            self._dragging = False
            self._pomo_mins = round(_angle_to_mins(e) * 4) / 4  # snap to 15s
            _update_ring(self._pomo_mins)
            

        self.ring.bind("<ButtonPress-1>",   _ring_press)
        self.ring.bind("<B1-Motion>",       _ring_drag)
        self.ring.bind("<ButtonRelease-1>", _ring_release)

        self._brow = ctk.CTkFrame(left, fg_color="transparent")
        self._brow.pack(pady=(20, 28))

        self.start_btn = ctk.CTkButton(
            self._brow, text="▶", width=52, height=52, corner_radius=26,
            fg_color="transparent", hover_color=PANEL, text_color=DARK,
            border_width=1, border_color=DARK2,
            font=ctk.CTkFont(size=18),
            command=self._on_start,
        )
        self.start_btn.pack(side="left", padx=8)

        self.pause_btn = ctk.CTkButton(
            self._brow, text="⏸", width=52, height=52, corner_radius=26,
            fg_color="transparent", hover_color=PANEL, text_color=DARK,
            border_width=1, border_color=DARK2,
            font=ctk.CTkFont(size=17), state="disabled",
            command=self._on_pause,
        )
        self.pause_btn.pack(side="left", padx=8)

        self.stop_btn = ctk.CTkButton(
            self._brow, text="⏹", width=52, height=52, corner_radius=26,
            fg_color="transparent", hover_color=PANEL, text_color=DARK,
            border_width=1, border_color=DARK2,
            font=ctk.CTkFont(size=17), state="disabled",
            command=self._on_stop,
        )
        self.stop_btn.pack(side="left", padx=8)

        # ── Right ─────────────────────────────────────────────────────────────
        right = ctk.CTkFrame(body, fg_color=PANEL, width=300)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        # Inner pad for right panel (matches design's padding:40px 28px)
        right_inner = ctk.CTkFrame(right, fg_color="transparent")
        right_inner.pack(fill="both", expand=True, padx=20, pady=28)

        # Redirect all children to right_inner
        right = right_inner

        # Skill section
        self._sk_card = ctk.CTkFrame(right, fg_color="transparent")
        self._sk_card.pack(fill="x", pady=(0, 12))

        sk_hdr = ctk.CTkFrame(self._sk_card, fg_color="transparent")
        sk_hdr.pack(fill="x", pady=(0, 6))
        mk_label(sk_hdr, "SKILL", size=10, color=MUTED).pack(side="left")
        icon_btn(sk_hdr, "○", self._toggle_skill_edit, size=13).pack(side="right")

        self._sk_grid_frame = ctk.CTkFrame(self._sk_card, fg_color="transparent")
        self._sk_grid_frame.pack(fill="x")
        self._skill_btns: dict = {}
        self._build_skill_grid()

        # Intention
        int_card = ctk.CTkFrame(right, fg_color="transparent")
        int_card.pack(fill="x", pady=(0, 20))
        mk_label(int_card, "INTENTION", size=10, color=MUTED).pack(anchor="w", pady=(0, 6))
        self.intention_entry = ctk.CTkEntry(
            int_card, height=30, placeholder_text="",
            corner_radius=0, fg_color="transparent", border_width=0,
            text_color=TEXT, placeholder_text_color=DIM,
            font=ctk.CTkFont(size=13),
        )
        self.intention_entry.pack(fill="x", pady=(0, 0))
        ctk.CTkFrame(int_card, height=1, fg_color=BORDER).pack(fill="x")

        # Notes
        notes_card = ctk.CTkFrame(right, fg_color="transparent")
        notes_card.pack(fill="both", expand=True)
        mk_label(notes_card, "NOTES", size=10, color=MUTED).pack(anchor="w", pady=(0, 6))
        self.notes_box = ctk.CTkTextbox(
            notes_card, corner_radius=4, fg_color="transparent",
            text_color=TEXT, font=ctk.CTkFont(size=13),
            border_color=BORDER, border_width=1,
        )
        self.notes_box.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        note_btns = ctk.CTkFrame(notes_card, fg_color="transparent")
        note_btns.pack(fill="x", padx=12, pady=(0, 12))
        _arrow_btn(note_btns, "up",   self._load_notes_dialog, bg=BG).pack(side="left")
        _arrow_btn(note_btns, "down", self._save_note,         bg=BG).pack(side="right")

        return view

    # ── Skill grid (normal + edit mode) ──────────────────────────────────────
    def _build_skill_grid(self):
        for w in self._sk_grid_frame.winfo_children():
            w.destroy()
        self._skill_btns = {}

        skills = get_user_skills()
        if not skills:
            return

        if self._skill_edit_mode:
            # Edit mode: list with × delete buttons + add button
            for name, emoji in skills:
                row = ctk.CTkFrame(self._sk_grid_frame, fg_color="transparent")
                row.pack(fill="x", pady=2)
                ctk.CTkButton(
                    row, text=name, height=30, corner_radius=8,
                    fg_color=PANEL, hover_color=BORDER, text_color=MUTED,
                    border_width=1, border_color=BORDER, font=ctk.CTkFont(size=12),
                    command=lambda s=name: self._pick_skill(s),
                ).pack(side="left", fill="x", expand=True)
                ctk.CTkButton(
                    row, text="×", width=30, height=30, corner_radius=8,
                    fg_color="transparent", hover_color=CARD, text_color=MUTED,
                    border_width=0, font=ctk.CTkFont(size=16),
                    command=lambda n=name: self._remove_skill(n),
                ).pack(side="right", padx=(4, 0))

            # Add skill row
            add_row = ctk.CTkFrame(self._sk_grid_frame, fg_color="transparent")
            add_row.pack(fill="x", pady=(6, 0))
            self._new_name = ctk.CTkEntry(
                add_row, height=28, placeholder_text="New Skill",
                corner_radius=8, fg_color=PANEL, border_color=BORDER,
                text_color=TEXT, placeholder_text_color=DIM,
                font=ctk.CTkFont(size=12),
            )
            self._new_name.pack(side="left", fill="x", expand=True, padx=(0, 6))
            plus_btn = ctk.CTkButton(
                add_row, text="+", width=28, height=28, corner_radius=8,
                fg_color="transparent", hover_color=BORDER, text_color=MUTED,
                border_width=0, font=ctk.CTkFont(size=18, weight="bold"),
                command=self._add_skill,
            )
            plus_btn.pack(side="right")
            self._new_name.bind("<Return>", lambda _: self._add_skill())
        else:
            # Normal mode: 3-col grid
            for i, (name, emoji) in enumerate(skills):
                b = ctk.CTkButton(
                    self._sk_grid_frame,
                    text=name, width=82, height=28, corner_radius=0,
                    fg_color="transparent", hover_color=BG, text_color=MUTED,
                    border_width=1, border_color=BORDER, font=ctk.CTkFont(size=11),
                    command=lambda s=name: self._pick_skill(s),
                )
                b.grid(row=i // 3, column=i % 3, padx=1, pady=1, sticky="ew")
                self._sk_grid_frame.columnconfigure(i % 3, weight=1)
                self._skill_btns[name] = b

            # Re-highlight selected skill (no toggle — this is a programmatic restore)
            if self.selected_skill in self._skill_btns:
                self._pick_skill(self.selected_skill, toggle=False)
            elif skills and self.selected_skill:
                # Only auto-select first skill if a skill was previously set
                # (not when user has explicitly deselected)
                self._pick_skill(skills[0][0], toggle=False)

    def _toggle_skill_edit(self):
        self._skill_edit_mode = not self._skill_edit_mode
        self._build_skill_grid()

    def _add_skill(self):
        name = self._new_name.get().strip()
        if name:
            add_user_skill(name, "")
            self._build_skill_grid()
            self._new_name.focus_set()

    def _remove_skill(self, name: str):
        delete_user_skill(name)
        if self.selected_skill == name:
            skills = get_user_skills()
            self.selected_skill = skills[0][0] if skills else "TECH"
        self._build_skill_grid()

    def _pick_skill(self, skill: str, toggle: bool = True):
        if toggle and skill == self.selected_skill:
            # Clicking the active skill deselects it; session will be saved as POMO
            self.selected_skill = ""
            save_settings("selected_skill", "")
            for b in self._skill_btns.values():
                b.configure(fg_color="transparent", text_color=MUTED, border_color=BORDER)
            return
        self.selected_skill = skill
        save_settings("selected_skill", skill)
        for sk, b in self._skill_btns.items():
            if sk == skill:
                b.configure(fg_color="transparent", text_color=DARK, border_color=DARK)
            else:
                b.configure(fg_color="transparent", text_color=MUTED, border_color=BORDER)

    def _on_mode_change(self, mode: str):
        self.timer_mode = mode
        save_settings("timer_mode", mode)
        self._reset_timer()

    # ── Notes ─────────────────────────────────────────────────────────────────
    def _save_note(self):
        content = self.notes_box.get("1.0", "end").strip()
        if not content:
            self.notes_box.configure(border_color=DANGER)
            self.after(900, lambda: self.notes_box.configure(border_color=BORDER))
            return

        auto_title = f"Note {len(get_notes(limit=10000)) + 1}"

        dlg = ctk.CTkToplevel(self)
        dlg.title("Save")
        dlg.geometry("360x156")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()
        dlg.resizable(False, False)

        mk_label(dlg, "Title", size=12, color=MUTED).pack(
            padx=22, pady=(20, 4), anchor="w")
        entry = ctk.CTkEntry(
            dlg, height=38, fg_color=CARD, border_color=BORDER,
            text_color=TEXT, font=ctk.CTkFont(size=13),
        )
        entry.insert(0, auto_title)
        entry.pack(fill="x", padx=22, pady=(0, 14))
        entry.focus_set()
        entry.select_range(0, "end")

        def _do_save():
            title = entry.get().strip() or auto_title
            save_note(title, content)
            dlg.destroy()
            self.notes_box.configure(border_color=SUCCESS)
            self.after(900, lambda: self.notes_box.configure(border_color=BORDER))

        dlg.bind("<Return>", lambda _: _do_save())
        dlg.bind("<Escape>", lambda _: dlg.destroy())
        mk_btn(dlg, "Save", _do_save, height=36, primary=True).pack(
            fill="x", padx=22)

    def _load_notes_dialog(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Notes")
        dlg.geometry("460x520")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()
        dlg.resizable(False, True)
        dlg.bind("<Escape>", lambda _: dlg.destroy())

        notes = get_notes(limit=200)

        if not notes:
            mk_label(dlg, "Nothing saved yet.", size=13,
                     color=MUTED).pack(pady=60)
            return

        scroll = ctk.CTkScrollableFrame(
            dlg, fg_color="transparent",
            scrollbar_button_color=PANEL,
            scrollbar_button_hover_color=PANEL,
            scrollbar_fg_color=PANEL,
        )
        scroll.pack(fill="both", expand=True, padx=10, pady=(0, 14))

        _NOTE_HDR = BORDER  # adapts to current palette

        def _build_card(nid, date_s, time_s, title, content):
            # ── Outer row: card (left, expands) + side buttons (right) ──────
            outer = ctk.CTkFrame(scroll, fg_color="transparent")
            outer.pack(fill="x", pady=4, padx=2)

            # Card bg = header colour; content sits in a lighter inset frame
            card = ctk.CTkFrame(
                outer, fg_color=_NOTE_HDR, corner_radius=14,
                border_width=1, border_color=BORDER,
            )
            card.pack(side="left", fill="x", expand=True)

            # ── Title (sits on card's header bg) ─────────────────────────────
            title_lbl = mk_label(card, title, size=13, weight="bold", color=TEXT)
            title_lbl.pack(anchor="w", padx=12, pady=(7, 6))

            # ── Content inset (lighter, rounded) ─────────────────────────────
            body = ctk.CTkFrame(card, fg_color=CARD, corner_radius=10, height=100)
            body.pack(fill="x", padx=12, pady=(0, 12))
            body.pack_propagate(False)
            lines   = content.splitlines()
            preview = "\n".join(lines[:5]) + ("…" if len(lines) > 5 else "")
            prev_lbl = mk_label(body, preview, size=12, color=DIM,
                                wraplength=340, anchor="nw", justify="left")
            prev_lbl.pack(anchor="nw", padx=10, pady=(8, 0))

            # ── Side buttons (outside the card, to the right) ────────────────
            side = ctk.CTkFrame(outer, fg_color="transparent")
            side.pack(side="right", padx=(6, 0))

            def _rename(note_id=nid, lbl=title_lbl):
                rd = ctk.CTkToplevel(dlg)
                rd.title("Umbenennen")
                rd.geometry("340x128")
                rd.configure(fg_color=PANEL)
                rd.grab_set()
                rd.lift()
                rd.resizable(False, False)
                e = ctk.CTkEntry(rd, height=38, fg_color=CARD, border_color=BORDER,
                                 text_color=TEXT, font=ctk.CTkFont(size=13))
                e.insert(0, lbl.cget("text"))
                e.pack(fill="x", padx=20, pady=(20, 12))
                e.focus_set()
                e.select_range(0, "end")
                def _ok():
                    t = e.get().strip()
                    if t:
                        rename_note(note_id, t)
                        lbl.configure(text=t)
                    rd.destroy()
                e.bind("<Return>", lambda _: _ok())
                e.bind("<Escape>", lambda _: rd.destroy())
                mk_btn(rd, "OK", _ok, primary=True, height=34).pack(
                    fill="x", padx=20)

            o_lbl = mk_label(side, "○", size=13, color=MUTED)
            o_lbl.pack(pady=(4, 10))
            o_lbl.bind("<Button-1>", lambda _: _rename())
            o_lbl.bind("<Enter>", lambda _, l=o_lbl: l.configure(text_color=DARK))
            o_lbl.bind("<Leave>", lambda _, l=o_lbl: l.configure(text_color=MUTED))

            x_lbl = mk_label(side, "✕", size=12, color=MUTED)
            x_lbl.pack(pady=(0, 10))
            x_lbl.bind("<Button-1>", lambda _, o=outer, i=nid: (
                delete_note(i), o.destroy()))
            x_lbl.bind("<Enter>", lambda _, l=x_lbl: l.configure(text_color=DARK))
            x_lbl.bind("<Leave>", lambda _, l=x_lbl: l.configure(text_color=MUTED))

            def _load(c=content):
                self.notes_box.delete("1.0", "end")
                self.notes_box.insert("1.0", c)
                dlg.destroy()

            _arrow_btn(side, "up", _load, bg=PANEL, w=18, h=16).pack()

        for nid, date_s, time_s, title, content in notes:
            _build_card(nid, date_s, time_s, title, content)

    # ── Timer logic ───────────────────────────────────────────────────────────
    def _on_start(self):
        if self.running:
            return
        intention = self.intention_entry.get().strip()
        if not intention:
            self.intention_entry.configure(border_color=DANGER)
            self.after(1800, lambda: self.intention_entry.configure(border_color=BORDER))
            return
        self.intention_text = intention

        from datetime import datetime as _dt_now
        self._session_wall_start = _dt_now.now()
        self._session_pauses: list = []

        if self.timer_mode == "Pomodoro":
            self.total_seconds  = int(self._pomo_mins * 60)
            self.seconds_left   = self.total_seconds
            self._pomo_start_t  = _time.monotonic()
            self._pomo_pause_t  = 0.0
            self.running = True
            self.paused  = False
            self._btns_running()
            self._tick_pomodoro()
        else:
            self.elapsed_secs  = 0
            self._open_start_t = _time.monotonic()
            self._open_pause_t = 0.0
            self.running = True
            self.paused  = False
            self._btns_running()
            self._tick_open()

    def _on_pause(self):
        if not self.running:
            return
        from datetime import datetime as _dt_now
        if not self.paused:
            # going into pause: record monotonic + wall-clock start of pause
            self._pause_started    = _time.monotonic()
            self._pause_wall_start = _dt_now.now()
        else:
            # resuming: accumulate pause duration into timer accounting
            pause_dur = _time.monotonic() - self._pause_started
            if self.timer_mode == "Pomodoro":
                self._pomo_pause_t += pause_dur
            else:
                self._open_pause_t += pause_dur
            # Record in session pauses list if pause lasted > 3 min
            wall_start = getattr(self, "_session_wall_start", None)
            if wall_start is not None:
                pause_wall_dur = (_dt_now.now() - self._pause_wall_start).total_seconds()
                if pause_wall_dur > 180:
                    offset_secs = (self._pause_wall_start - wall_start).total_seconds()
                    self._session_pauses.append({
                        "offset": int(offset_secs),
                        "dur":    int(pause_wall_dur),
                    })
        self.paused = not self.paused
        self.pause_btn.configure(text="▶" if self.paused else "⏸")
        if not self.paused:
            if self.timer_mode == "Pomodoro":
                self._tick_pomodoro()
            else:
                self._tick_open()

    def _on_stop(self):
        if not self.running:
            return
        self.running = False
        if self.timer_mode == "Pomodoro":
            elapsed = (_time.monotonic() - self._pomo_start_t - self._pomo_pause_t) / 60
        else:
            elapsed = (_time.monotonic() - self._open_start_t - self._open_pause_t) / 60
        self._btns_idle()
        if elapsed >= (1/60):
            self._result_dialog(elapsed)
        else:
            self._reset_timer()

    def _tick_pomodoro(self):
        if not self.running or self.paused:
            return
        elapsed   = _time.monotonic() - self._pomo_start_t - self._pomo_pause_t
        remaining = self.total_seconds - elapsed
        if remaining > 0:
            elapsed_frac = elapsed / self.total_seconds
            frac = elapsed_frac if self._timer_fills else (remaining / self.total_seconds)
            m, s = divmod(max(0, int(remaining)), 60)
            # last 10 s: pulse between DARK and a warm amber for drama
            if remaining <= 10:
                t = 0.5 + 0.5 * math.sin(elapsed * math.pi)  # ~0.5 Hz slow pulse
                r1, g1, b1 = 0x1a, 0x12, 0x00   # DARK
                r2, g2, b2 = 0x86, 0xef, 0xac   # pastel green
                rc = int(r1 + (r2 - r1) * t)
                gc = int(g1 + (g2 - g1) * t)
                bc = int(b1 + (b2 - b1) * t)
                col = f"#{rc:02x}{gc:02x}{bc:02x}"
                # dot pulses between its grey and near-white
                dr1, dg1, db1 = 0x9a, 0x96, 0x90  # DOT_COLOR grey
                dr2, dg2, db2 = 0xe8, 0xe6, 0xe3  # light grey / near-white
                drc = int(dr1 + (dr2 - dr1) * t)
                dgc = int(dg1 + (dg2 - dg1) * t)
                dbc = int(db1 + (db2 - db1) * t)
                dot_col = f"#{drc:02x}{dgc:02x}{dbc:02x}"
                self.ring.update_ring(frac, f"{m:02d}:{s:02d}",
                                      arc_color=col, dot_color=dot_col)
            else:
                self.ring.update_ring(frac, f"{m:02d}:{s:02d}")
            self.after(50, self._tick_pomodoro)
        else:
            self.ring.update_ring(0.0, "00:00")
            self.running = False
            self._btns_idle()
            threading.Thread(target=play_sound, daemon=True).start()
            self._result_dialog(self.total_seconds / 60)

    def _tick_open(self):
        if not self.running or self.paused:
            return
        elapsed = _time.monotonic() - self._open_start_t - self._open_pause_t
        total_s = int(elapsed)
        m, s = divmod(total_s, 60)
        h, m = divmod(m, 60)
        ts = f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
        max_s = self._pomo_max_mins * 60
        laps  = int(elapsed / max_s)
        pos   = (elapsed % max_s) / max_s  # position within current lap 0→1
        frac  = pos  # Open Timer always fills
        self.ring.update_ring(frac, ts)
        # Lap badge
        if laps >= 1:
            self._lap_lbl.configure(text=f"×{laps + 1}")
            rs = RingTimer.SIZE
            self._lap_lbl.place(x=rs - 38, y=6)
        else:
            self._lap_lbl.place_forget()
        self.after(50, self._tick_open)

    def _btns_running(self):
        self.start_btn.configure(state="disabled", fg_color="transparent", text_color=BORDER,
                                  border_color=BORDER)
        self.pause_btn.configure(state="normal", text_color=DARK, border_color=DARK2, text="⏸")
        self.stop_btn.configure(state="normal", fg_color="transparent", text_color=DARK,
                                border_color=DARK2)

    def _btns_idle(self):
        self.start_btn.configure(state="normal", fg_color="transparent", text_color=DARK,
                                  border_color=DARK2)
        self.pause_btn.configure(state="disabled", text_color=BORDER, border_color=BORDER, text="⏸")
        self.stop_btn.configure(state="disabled", fg_color="transparent", text_color=BORDER,
                                border_color=BORDER)

    def _reset_timer(self):
        self.running = False
        self.paused  = False
        self._session_pauses = []
        if self.timer_mode == "Pomodoro":
            total_s = int(self._pomo_mins * 60)
            m, s = divmod(total_s, 60)
            self.ring.update_ring(self._pomo_mins / self._pomo_max_mins, f"{m:02d}:{s:02d}")
        else:
            self.ring.update_ring(0, "00:00")
            self._lap_lbl.place_forget()
        self._btns_idle()

    # ── Result dialog ─────────────────────────────────────────────────────────
    def _result_dialog(self, duration: float):
        # duration = this chunk only; _ext_accum carries previous chunks
        total_so_far = getattr(self, "_ext_accum", 0.0) + duration

        dlg = ctk.CTkToplevel(self)
        dlg.title("")
        dlg.geometry("360x220")
        dlg.resizable(False, False)
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()

        hdr = ctk.CTkFrame(dlg, fg_color="transparent")
        hdr.pack(pady=(16, 4))
        mk_label(hdr, f"{total_so_far:.0f} min  · ", size=15, weight="bold", color=DARK).pack(side="left")
        mk_label(hdr, self.selected_skill or "POMO", size=15, color=DARK).pack(side="left")

        ctk.CTkFrame(dlg, height=1, fg_color=BORDER).pack(
            fill="x", padx=22, pady=(0, 6))

        res = ctk.CTkEntry(
            dlg, height=34, placeholder_text="result…",
            corner_radius=10, fg_color=CARD, border_color=BORDER,
            text_color=TEXT, placeholder_text_color=DIM,
            font=ctk.CTkFont(size=13),
        )
        res.pack(fill="x", padx=22, pady=(0, 6))
        prior_result = getattr(self, "_ext_result", "")
        if prior_result:
            res.insert(0, prior_result)
        res.focus()

        ext_row = ctk.CTkFrame(dlg, fg_color="transparent")
        ext_row.pack(fill="x", padx=22, pady=(0, 8))
        mk_label(ext_row, "+", size=13, color=DIM).pack(side="left", padx=(0, 6))
        ext = ctk.CTkEntry(
            ext_row, width=60, height=28, placeholder_text="0",
            corner_radius=8, fg_color=CARD, border_color=BORDER,
            text_color=TEXT, placeholder_text_color=DIM,
            font=ctk.CTkFont(size=13),
        )
        ext.pack(side="left")
        mk_label(ext_row, "min", size=13, color=DIM).pack(side="left", padx=(6, 0))

        _discard_armed = [False]
        _discard_reset_id = [None]

        def _discard():
            if not _discard_armed[0]:
                _discard_armed[0] = True
                discard_btn.configure(text="✕ sure?", text_color=DANGER)
                if _discard_reset_id[0]:
                    dlg.after_cancel(_discard_reset_id[0])
                def _reset_arm():
                    _discard_armed[0] = False
                    discard_btn.configure(text="✕", text_color=DIM)
                _discard_reset_id[0] = dlg.after(2500, _reset_arm)
            else:
                self._ext_accum = 0.0
                self._ext_result = ""
                dlg.destroy()
                self._reset_timer()

        def _extend():
            try:
                extra = max(0, int(ext.get().strip() or "0"))
            except ValueError:
                extra = 0
            if extra <= 0:
                ext.configure(border_color=DANGER)
                self.after(1400, lambda: ext.configure(border_color=BORDER))
                return
            self._ext_accum = total_so_far
            self._ext_result = getattr(self, "_ext_result", "")
            dlg.destroy()
            self._start_extension(extra)

        def _save():
            result = res.get().strip()
            if not result:
                res.configure(border_color=DANGER)
                self.after(1400, lambda: res.configure(border_color=BORDER))
                return
            self._ext_accum = 0.0
            self._ext_result = ""
            old_lvl = calculate_level(calculate_total_time())
            save_session(total_so_far, self.intention_text, result,
                         skill=self.selected_skill or "POMO",
                         pauses=self._session_pauses or None)
            new_lvl = calculate_level(calculate_total_time())
            dlg.destroy()
            self._reset_timer()
            self.intention_entry.delete(0, "end")
            self._refresh_sidebar()
            if new_lvl > old_lvl:
                play_main_levelup()
                self._levelup_dialog(new_lvl)

        icon_btn(ext_row, "○", _extend, size=13).pack(side="left", padx=(8, 0))

        res.bind("<Return>", lambda _: _save())
        dlg.bind("<Escape>", lambda _: _discard())

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(fill="x", padx=32, pady=(0, 12))

        discard_btn = ctk.CTkButton(
            btn_row, text="✕", command=_discard,
            width=64, height=32, corner_radius=0,
            fg_color=PANEL, hover_color=PANEL,
            text_color=DIM, border_width=0,
            font=ctk.CTkFont(size=18),
        )
        discard_btn.pack(side="left")

        ctk.CTkButton(
            btn_row, text="✓", command=_save,
            width=32, height=32, corner_radius=0,
            fg_color=PANEL, hover_color=PANEL,
            text_color=DARK, border_width=0,
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="right")

    def _start_extension(self, extra_mins: int):
        self.total_seconds = extra_mins * 60
        self.seconds_left  = self.total_seconds
        self._pomo_start_t = _time.monotonic()
        self._pomo_pause_t = 0.0
        self.running = True
        self.paused  = False
        self._btns_running()
        self._tick_pomodoro()

    def _levelup_dialog(self, level: int):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Level Up!")
        dlg.geometry("360x230")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()
        mk_label(dlg, "✨ ⭐ ✨", size=32, color=DARK).pack(pady=(30, 4))
        mk_label(dlg, f"Level {level} erreicht!", size=18, weight="bold",
                 color=DARK).pack()
        mk_btn(dlg, "✨  Continue", dlg.destroy,
               width=180, height=44, primary=True).pack(pady=24)

    def _skill_levelup_dialog(self, skill: str, level: int):
        nature = ["🌸", "🌿", "🌱", "⭐", "🌟", "✨", "🍀", "🌈", "💫", "🌺"]
        pick = nature[level % len(nature)]
        skills = {name: emoji for name, emoji in get_user_skills()}
        emoji = skills.get(skill, "")

        dlg = ctk.CTkToplevel(self)
        dlg.title("Skill Level Up!")
        dlg.geometry("340x230")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()
        mk_label(dlg, f"{pick}  {pick}  {pick}", size=30, color=DARK).pack(pady=(26, 4))
        mk_label(dlg, f"{emoji}  {skill}", size=18, weight="bold", color=DARK).pack()
        mk_label(dlg, f"Level {level}!", size=14, color=MUTED).pack(pady=(2, 8))
        mk_btn(dlg, f"{pick}  Super!", dlg.destroy,
               width=160, height=40, primary=True).pack(pady=12)

    # ── Open log ──────────────────────────────────────────────────────────────
    def _open_log(self):
        path = config.DB_FILE
        if not os.path.exists(path):
            return
        try:
            plat = platform.system()
            if plat == "Darwin":
                subprocess.call(("open", path))
            elif plat == "Windows":
                os.startfile(path)
            else:
                subprocess.call(("xdg-open", path))
        except Exception:
            pass

    # ── Collect animation ─────────────────────────────────────────────────────
    def _animate_collect(self, card: ctk.CTkFrame):
        orig = card.cget("fg_color")
        for i, col in enumerate([DARK, BORDER, DARK, BORDER, orig]):
            self.after(i * 110, lambda c=col: card.configure(fg_color=c))

    # ── Skills View ───────────────────────────────────────────────────────────
    def _build_skills_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._sk_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._sk_scroll.pack(fill="both", expand=True, padx=18, pady=(22, 18))
        return view

    def _refresh_skills(self):
        if not hasattr(self, "_sk_scroll"):
            return
        for w in self._sk_scroll.winfo_children():
            w.destroy()

        active = {name: emoji for name, emoji in get_user_skills()}
        skill_hours: dict = {name: 0.0 for name in active}
        total_all = 0.0
        last      = None
        try:
            conn = sqlite3.connect(config.DB_FILE)
            cur = conn.cursor()
            cur.execute(
                "SELECT skill, SUM(duration) FROM pomodoro_session GROUP BY skill")
            for sk, mins in cur.fetchall():
                if sk in skill_hours and mins:
                    skill_hours[sk] = mins / 60.0
            cur.execute("SELECT SUM(duration) FROM pomodoro_session")
            r = cur.fetchone()[0] or 0
            total_all = r / 60.0
            cur.execute(
                "SELECT duration, skill FROM pomodoro_session "
                "ORDER BY sessions DESC LIMIT 1")
            last = cur.fetchone()
            cur.execute("SELECT skill, confirmed_level FROM skill_confirmed_levels")
            confirmed = {sk: lv for sk, lv in cur.fetchall()}
            conn.close()
        except Exception:
            confirmed = {}

        def lvl_prog(hours):
            for i, t in enumerate(SKILL_THRESHOLDS):
                if hours < t:
                    lo = 0 if i == 0 else SKILL_THRESHOLDS[i - 1]
                    return i, (hours - lo) / (t - lo), t
            return len(SKILL_THRESHOLDS), 1.0, SKILL_THRESHOLDS[-1]

        _sk_sorted = sorted(skill_hours.items(),
                            key=lambda x: lvl_prog(x[1])[:2], reverse=True)
        _sk_positions = {sk: i for i, (sk, _) in enumerate(_sk_sorted)}
        _sk_changes = _get_rank_changes(_SKILL_RANK_HISTORY_FILE, _sk_positions)
        _save_rank_history(_SKILL_RANK_HISTORY_FILE, study_date().isoformat(), _sk_positions)

        for skill, hours in _sk_sorted:
            lvl, frac, next_t = lvl_prog(hours)
            emoji    = active.get(skill, "")
            at_cap   = lvl >= len(SKILL_THRESHOLDS)
            conf_lvl = confirmed.get(skill, 0)
            next_collect = conf_lvl + 1
            has_uncollected = lvl >= next_collect and not at_cap

            card_bg, card_border, card_text = _skill_card_color(conf_lvl)
            c = mk_card(self._sk_scroll, bg=card_bg, border=card_border)
            c.pack(fill="x", pady=5, padx=6)
            inner = ctk.CTkFrame(c, fg_color="transparent")
            inner.pack(fill="x", padx=16, pady=14)

            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            name_row = ctk.CTkFrame(top, fg_color="transparent")
            name_row.pack(side="left")
            mk_label(name_row, skill, size=15, weight="bold",
                     color=card_text).pack(side="left")
            sk_change = _sk_changes.get(skill)
            if sk_change:
                _arr, _day = sk_change
                _arr_color = SUCCESS if _arr == "↑" else DANGER
                try:
                    _day_fmt = datetime.strptime(_day, "%Y-%m-%d").strftime("%d-%m-%y")
                except Exception:
                    _day_fmt = _day
                arr_lbl = ctk.CTkLabel(name_row, text=_arr, text_color=_arr_color,
                                       font=ctk.CTkFont(size=10), fg_color="transparent")
                arr_lbl.pack(side="left", padx=(5, 0))
                date_lbl = ctk.CTkLabel(name_row, text="", text_color=DIM,
                                        font=ctk.CTkFont(size=11), fg_color="transparent")
                date_lbl.pack(side="left", padx=(4, 0))
                arr_lbl.bind("<Enter>", lambda e, d=date_lbl, t=_day_fmt: d.configure(text=t))
                arr_lbl.bind("<Leave>", lambda e, d=date_lbl: d.configure(text=""))
            if at_cap:
                mk_label(top, "MAX ⭐", size=14, weight="bold",
                         color=card_text).pack(side="right")
            else:
                mk_label(top, f"LVL {lvl}", size=14, weight="bold",
                         color=card_text).pack(side="right")

            bar = ctk.CTkProgressBar(inner, height=6, corner_radius=3,
                                     progress_color=card_text, fg_color=card_border)
            bar.pack(fill="x", pady=(8, 4))
            bar.set(1.0 if at_cap else max(0.0, frac))

            stat = ctk.CTkFrame(inner, fg_color="transparent")
            stat.pack(fill="x")
            mk_label(stat, f"{hours:.1f}h", color=num_color(card_text, card_bg),
                     size=12).pack(side="left")
            if not at_cap:
                mk_split_label(stat, [("→ ", False), (f"{next_t}h", True),
                                       (f" LVL {lvl + 1}", False)],
                                size=12, color=card_text, bg=card_bg).pack(side="right", padx=(0, 4))

            if has_uncollected:
                pending = lvl - conf_lvl
                if pending > 1:
                    btn_text = f"⭐  collect LVL {next_collect}–{lvl} ({pending}x)"
                else:
                    btn_text = f"⭐  collect LVL {next_collect}"

                def _collect(sk=skill, lv=lvl, card=c):
                    play_skill_levelup()
                    self._animate_collect(card)
                    confirm_skill_level(sk, lv)
                    self.after(600, self._refresh_skills)
                    self.after(650, lambda s=sk, l=lv: self._skill_levelup_dialog(s, l))

                ctk.CTkButton(
                    inner, text=btn_text,
                    height=36, corner_radius=10,
                    fg_color=DARK, hover_color=DARK2, text_color=BG,
                    font=ctk.CTkFont(size=13, weight="bold"),
                    command=_collect,
                ).pack(fill="x", pady=(10, 0))

        ctk.CTkFrame(self._sk_scroll, height=1, fg_color=BORDER).pack(
            fill="x", padx=6, pady=14)

        # ── Level colour legend ───────────────────────────────────────────────
        SQ, GAP = 16, 3
        n = len(_SKILL_CARD_PALETTE)
        cw = n * (SQ + GAP) - GAP
        ch = SQ + 14  # squares + number row below
        leg_cv = tk.Canvas(self._sk_scroll, width=cw, height=ch,
                           bg=BG, highlightthickness=0)
        leg_cv.pack(pady=(12, 8))
        for i, (col, border, _tc) in enumerate(_SKILL_CARD_PALETTE):
            x0 = i * (SQ + GAP)
            leg_cv.create_rectangle(x0, 0, x0 + SQ, SQ,
                                    fill=col, outline=border, width=1)
            if i % 3 == 0:
                leg_cv.create_text(x0 + SQ // 2, SQ + 7, text=str(i),
                                   fill=MUTED, font=("Helvetica", 8))
        if last:
            dur_min, sk = last
            mk_label(self._sk_scroll, f"most recent  ·  {sk}  ·  +{dur_min:.0f}m",
                     color=DIM, size=11).pack(pady=(0, 6))

    # ── Stats View (was Achievements) ─────────────────────────────────────────
    def _build_achievements_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._ach_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._ach_scroll.pack(fill="both", expand=True, padx=18, pady=(22, 18))
        return view

    def _refresh_achievements(self):
        if not hasattr(self, "_ach_scroll"):
            return
        for w in self._ach_scroll.winfo_children():
            w.destroy()

        total_h = calculate_total_time()
        try:
            conn = sqlite3.connect(config.DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT SUM(duration) FROM pomodoro_session")
            total_min = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM pomodoro_session")
            sessions = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM pomodoro_session WHERE duration > 29.9")
            over30 = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM pomodoro_session WHERE duration > 59.9")
            over60 = cur.fetchone()[0] or 0
            cur.execute("SELECT stat, confirmed_level FROM stat_confirmed_levels")
            stat_confirmed = {s: l for s, l in cur.fetchall()}
            conn.close()
        except Exception:
            total_min = sessions = over30 = over60 = 0
            stat_confirmed = {}
        lvl = calculate_level(total_h)

        # ── Badges ────────────────────────────────────────────────────────────
        if lvl > 0 and not load_settings().get("hide_badges"):
            bc = mk_card(self._ach_scroll)
            bc.pack(fill="x", pady=5, padx=6)
            mk_label(bc, "Unlocked Badges", size=13, weight="bold",
                     color=TEXT).pack(anchor="w", padx=16, pady=(14, 8))
            badge_frame = ctk.CTkFrame(bc, fg_color="transparent")
            badge_frame.pack(padx=14, pady=(0, 14), fill="x")
            self._ach_badge_imgs = []
            badge_btns = []

            for i in range(min(lvl + 1, 20)):
                p = os.path.join(BADGE_DIR, f"p{i}.png")
                if not os.path.exists(p):
                    continue
                try:
                    img = Image.open(p).resize((56, 56), Image.Resampling.LANCZOS)
                    ci  = ctk.CTkImage(img, size=(56, 56))
                    self._ach_badge_imgs.append(ci)

                    def _on_badge(badge_i=i):
                        date_s, _ = get_badge_unlock_info(badge_i)
                        d = ctk.CTkToplevel(self)
                        d.title(f"Badge {badge_i}")
                        d.geometry("320x210")
                        d.configure(fg_color=PANEL)
                        d.grab_set()
                        d.lift()
                        mk_label(d, f"Badge {badge_i}", size=18,
                                 weight="bold", color=DARK).pack(pady=(28, 6))
                        if date_s and date_s != "Von Anfang an":
                            try:
                                from datetime import datetime as _dt
                                fmt = _dt.strptime(date_s, "%Y-%m-%d").strftime("%d-%m-%y")
                            except Exception:
                                fmt = date_s
                            mk_label(d, f"unlocked on {fmt}",
                                     size=13, color=MUTED).pack()
                        else:
                            mk_label(d, date_s or "Datum unbekannt",
                                     size=13, color=MUTED).pack()
                        if badge_i > 0 and badge_i <= len(LEVEL_THRESHOLDS):
                            threshold_h = LEVEL_THRESHOLDS[badge_i - 1]
                            mk_label(d, f"≥{threshold_h}h",
                                     size=12, color=num_color(MUTED, PANEL)).pack(pady=(2, 0))
                        arrow_lbl = ctk.CTkLabel(d, text="⌄", font=("Helvetica", 28),
                                                 text_color="#888880", fg_color="transparent",
                                                 cursor="")
                        arrow_lbl.pack(pady=(12, 18))
                        arrow_lbl.bind("<Button-1>", lambda e: d.destroy())
                        arrow_lbl.bind("<Enter>", lambda e: arrow_lbl.configure(text_color="#555550"))
                        arrow_lbl.bind("<Leave>", lambda e: arrow_lbl.configure(text_color="#888880"))

                    btn = ctk.CTkButton(
                        badge_frame, image=ci, text="", width=64, height=64,
                        corner_radius=12, fg_color=CARD, hover_color=BORDER,
                        border_width=1, border_color=BORDER, command=_on_badge,
                    )
                    badge_btns.append(btn)
                except Exception:
                    pass

            for j, b in enumerate(badge_btns):
                b.grid(row=j // 9, column=j % 9, padx=4, pady=4)

        # ── Stat level bars ───────────────────────────────────────────────────
        def _lvl_prog_stat(val, thresholds):
            for i, t in enumerate(thresholds):
                if val < t:
                    lo = 0 if i == 0 else thresholds[i - 1]
                    return i, (val - lo) / (t - lo), t
            return len(thresholds), 1.0, thresholds[-1]

        stats = [
            ("Total Stunden",     "hours",    total_h,   STAT_THRESHOLDS["hours"],    "h"),
            ("Total Minuten",     "minutes",  total_min, STAT_THRESHOLDS["minutes"],  " min"),
            ("Sessions",          "sessions", sessions,  STAT_THRESHOLDS["sessions"], ""),
            ("Sessions > 30 min", "over30",   over30,    STAT_THRESHOLDS["over30"],   ""),
            ("Sessions > 60 min", "over60",   over60,    STAT_THRESHOLDS["over60"],   ""),
        ]
        stats.sort(key=lambda s: _lvl_prog_stat(s[2], s[3])[:2], reverse=True)

        current_positions = {s[1]: i for i, s in enumerate(stats)}

        rank_changes = _get_rank_changes(_STAT_RANK_HISTORY_FILE, current_positions)
        _save_rank_history(_STAT_RANK_HISTORY_FILE, study_date().isoformat(), current_positions)

        for name, key, val, thresholds, unit in stats:
            lvl_s, frac, next_t = _lvl_prog_stat(val, thresholds)
            at_cap          = lvl_s >= len(thresholds)
            conf_lvl        = stat_confirmed.get(key, 0)
            next_collect    = conf_lvl + 1
            has_uncollected = lvl_s >= next_collect and not at_cap

            card_bg, card_border, card_text = _stat_card_color(conf_lvl)
            c = mk_card(self._ach_scroll, bg=card_bg, border=card_border)
            c.pack(fill="x", pady=5, padx=6)
            inner = ctk.CTkFrame(c, fg_color="transparent")
            inner.pack(fill="x", padx=16, pady=14)

            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            name_row = ctk.CTkFrame(top, fg_color="transparent")
            name_row.pack(side="left")
            mk_label(name_row, name, size=14, weight="bold", color=card_text).pack(side="left")
            change = rank_changes.get(key)
            if change:
                _arr, _day = change
                _arr_color = SUCCESS if _arr == "↑" else DANGER
                try:
                    _day_fmt = datetime.strptime(_day, "%Y-%m-%d").strftime("%d-%m-%y")
                except Exception:
                    _day_fmt = _day
                arr_lbl = ctk.CTkLabel(name_row, text=_arr, text_color=_arr_color,
                                       font=ctk.CTkFont(size=10), fg_color="transparent")
                arr_lbl.pack(side="left", padx=(5, 0))
                date_lbl = ctk.CTkLabel(name_row, text="", text_color=DIM,
                                        font=ctk.CTkFont(size=11), fg_color="transparent")
                date_lbl.pack(side="left", padx=(4, 0))
                arr_lbl.bind("<Enter>", lambda e, d=date_lbl, t=_day_fmt: d.configure(text=t))
                arr_lbl.bind("<Leave>", lambda e, d=date_lbl: d.configure(text=""))
            if at_cap:
                mk_label(top, "MAX ⭐", size=14, weight="bold",
                         color=card_text).pack(side="right")
            else:
                mk_label(top, f"LVL {lvl_s}", size=14, weight="bold",
                         color=card_text).pack(side="right")

            bar = progress_bar(inner, color=card_text)
            bar.pack(fill="x", pady=(8, 4))
            bar.set(1.0 if at_cap else max(0.0, frac))

            val_row = ctk.CTkFrame(inner, fg_color="transparent")
            val_row.pack(fill="x")
            val_s = (f"{val:.1f}" if isinstance(val, float) and val != int(val)
                     else str(int(val)))
            # Only hours/% values are number-hidden here; plain counts (Sessions,
            # Sessions > 30/60 min) and the "Total Minuten" unit stay visible.
            _val_is_num = unit in ("h", "%")
            mk_label(val_row, f"{val_s}{unit}",
                     color=num_color(card_text, card_bg) if _val_is_num else card_text,
                     size=12).pack(side="left")
            if not at_cap:
                next_s = str(int(next_t)) if next_t == int(next_t) else f"{next_t:.0f}"
                mk_split_label(val_row, [("→ ", False), (f"{next_s}{unit}", _val_is_num),
                                          (f" LVL {lvl_s + 1}", False)],
                                size=12, color=card_text, bg=card_bg).pack(side="right")

            if has_uncollected:
                pending_s = lvl_s - conf_lvl
                if pending_s > 1:
                    btn_text_s = f"⭐  collect LVL {next_collect}–{lvl_s} ({pending_s}x)"
                else:
                    btn_text_s = f"⭐  collect LVL {next_collect}"

                def _collect_stat(k=key, lv=lvl_s, n=name, card=c):
                    play_stat_levelup()
                    confirm_stat_level(k, lv)
                    self._animate_collect(card)
                    self.after(600, self._refresh_achievements)
                    self.after(650, lambda nn=n, ll=lv: self._stat_levelup_dialog(nn, ll))

                ctk.CTkButton(
                    inner, text=btn_text_s,
                    height=36, corner_radius=10,
                    fg_color=DARK, hover_color=DARK2, text_color=BG,
                    font=ctk.CTkFont(size=13, weight="bold"),
                    command=_collect_stat,
                ).pack(fill="x", pady=(10, 0))

        # ── Level colour legend ───────────────────────────────────────────────
        ctk.CTkFrame(self._ach_scroll, height=1, fg_color=BORDER).pack(
            fill="x", padx=6, pady=14)
        SQ, GAP = 16, 3
        n = len(_STAT_CARD_PALETTE)
        cw = n * (SQ + GAP) - GAP
        ch = SQ + 14
        leg_cv = tk.Canvas(self._ach_scroll, width=cw, height=ch,
                           bg=BG, highlightthickness=0)
        leg_cv.pack(pady=(0, 8))
        for i, (col, border, _tc) in enumerate(_STAT_CARD_PALETTE):
            x0 = i * (SQ + GAP)
            leg_cv.create_rectangle(x0, 0, x0 + SQ, SQ,
                                    fill=col, outline=border, width=1)
            if i % 3 == 0:
                leg_cv.create_text(x0 + SQ // 2, SQ + 7, text=str(i),
                                   fill=MUTED, font=("Helvetica", 8))

    # ── Heatmap ───────────────────────────────────────────────────────────────
    def _draw_heatmap(self, parent):
        CELL, GAP = 11, 2
        STEP = CELL + GAP
        LM, TM = 26, 18

        today_d = study_date()
        past_d  = today_d - timedelta(days=364)
        past_d -= timedelta(days=past_d.weekday())  # snap to Monday

        data = get_heatmap_data()

        # Count columns
        d = past_d
        num_cols = 0
        while d <= today_d:
            d += timedelta(weeks=1)
            num_cols += 1

        canvas_w = LM + num_cols * STEP + CELL + 4
        BM = 16
        canvas_h = TM + 7 * STEP + 4 + BM

        canvas = tk.Canvas(parent, width=canvas_w, height=canvas_h,
                           bg=PANEL, highlightthickness=0)
        canvas.pack(padx=14, pady=(20, 6))

        # Day labels (Mon/Mi/Fr/So)
        for r, label in enumerate(["Mo", "", "Mi", "", "Fr", "", "So"]):
            if label:
                canvas.create_text(
                    LM - 4, TM + r * STEP + CELL // 2,
                    text=label, anchor="e",
                    fill=MUTED, font=("Helvetica", 7),
                )

        # Draw weeks
        d = past_d
        col = 0
        prev_month = None
        cell_map: dict = {}   # (col, row) → (date_str, minutes)

        while d <= today_d:
            month = d.strftime("%b")
            if month != prev_month:
                canvas.create_text(
                    LM + col * STEP, TM - 4,
                    text=month, anchor="sw",
                    fill=MUTED, font=("Helvetica", 7),
                )
                prev_month = month

            for r in range(7):
                cur = d + timedelta(days=r)
                if cur > today_d:
                    break
                ds   = cur.strftime("%Y-%m-%d")
                mins = data.get(ds, 0)
                x0   = LM + col * STEP
                y0   = TM + r * STEP
                canvas.create_rectangle(x0, y0, x0 + CELL, y0 + CELL,
                                        fill=_heatmap_color(mins), outline="")
                cell_map[(col, r)] = (ds, mins)

            d   += timedelta(weeks=1)
            col += 1

        # Hover — tip drawn inside canvas at bottom margin, centered on cursor X
        def _hover(event):
            canvas.delete("tip")
            c = (event.x - LM) // STEP
            r = (event.y - TM) // STEP
            info = cell_map.get((c, r))
            if info:
                ds, mins = info
                dd = datetime.strptime(ds, "%Y-%m-%d").strftime("%d-%m-%y")
                txt = f"{dd}  ·  {mins / 60:.1f}h" if mins else f"{dd}  ·  —"
                tip_x = max(50, min(event.x, canvas_w - 50))
                canvas.create_text(tip_x, canvas_h - 2, text=txt, fill=num_color(TEXT, PANEL),
                                   font=("Helvetica", 10), anchor="s", tags="tip")

        canvas.bind("<Motion>", _hover)
        canvas.bind("<Leave>", lambda _: canvas.delete("tip"))

        # Legend
        leg = ctk.CTkFrame(parent, fg_color="transparent")
        leg.pack(anchor="w", padx=14, pady=(0, 14))
        mk_label(leg, "Less", size=10, color=MUTED).pack(side="left", padx=(0, 4))
        _legend_ranges = ["0", "<30", "<90", "<240", ">240"]
        leg_tip = mk_label(leg, "", size=10, color=MUTED)
        for col_val, rng in zip([CARD, "#fbbf24", "#d97706", "#92400e", DARK], _legend_ranges):
            c = tk.Canvas(leg, width=CELL, height=CELL, bg=col_val,
                          highlightthickness=0)
            c.pack(side="left", padx=1)
            c.bind("<Enter>", lambda _, r=rng: leg_tip.configure(text=r))
            c.bind("<Leave>", lambda _: leg_tip.configure(text=""))
        mk_label(leg, "More", size=10, color=MUTED).pack(side="left", padx=(4, 8))
        leg_tip.pack(side="left")

    # ── Stat level-up dialog ─────────────────────────────────────────────────
    def _stat_levelup_dialog(self, stat_name: str, level: int):
        nature = ["🌸", "🌿", "🌱", "⭐", "🌟", "✨", "🍀", "🌈", "💫", "🌺"]
        pick = nature[level % len(nature)]
        dlg = ctk.CTkToplevel(self)
        dlg.title("Level Up!")
        dlg.geometry("340x230")
        dlg.configure(fg_color=PANEL)
        dlg.grab_set()
        dlg.lift()
        mk_label(dlg, f"{pick}  {pick}  {pick}", size=30, color=DARK).pack(pady=(26, 4))
        mk_label(dlg, stat_name, size=16, weight="bold", color=DARK).pack()
        mk_label(dlg, f"Level {level}!", size=14, color=MUTED).pack(pady=(2, 8))
        mk_btn(dlg, f"{pick}  Super!", dlg.destroy,
               width=160, height=40, primary=True).pack(pady=12)

    # ── Bar chart ─────────────────────────────────────────────────────────────
    def _draw_bar_chart(self, parent):
        ctrl = ctk.CTkFrame(parent, fg_color="transparent")
        ctrl.pack(fill="x", padx=16, pady=(14, 6))

        skills_list = ["All"] + [name for name, _ in get_user_skills()]
        chart_skill  = [ "All"]
        chart_period = ["30d"]

        canvas = tk.Canvas(parent, height=155, bg=PANEL, highlightthickness=0)

        def _redraw(*_):
            w = canvas.winfo_width()
            if w < 50:
                return
            self._draw_bars(canvas, chart_skill[0], chart_period[0], w, None)

        _bar_pending = [None]
        def _redraw_debounced_bar(*_):
            if _bar_pending[0]:
                canvas.after_cancel(_bar_pending[0])
            _bar_pending[0] = canvas.after(80, _redraw)
        canvas.bind("<Configure>", _redraw_debounced_bar)

        def _skill_pick(name):
            chart_skill[0] = name

        skill_btn = self._make_flat_dropdown(
            parent, ctrl, canvas, 130, skills_list,
            is_selected=lambda n: n == chart_skill[0],
            on_pick=_skill_pick,
            label_getter=lambda: chart_skill[0],
            on_change=_redraw,
        )
        skill_btn.pack(side="right", padx=(6, 0))

        def _period_pick(name):
            chart_period[0] = name

        period_btn = self._make_flat_dropdown(
            parent, ctrl, canvas, 90, ["30d", "90d", "1y"],
            is_selected=lambda n: n == chart_period[0],
            on_pick=_period_pick,
            label_getter=lambda: chart_period[0],
            on_change=_redraw,
        )
        period_btn.pack(side="right")

        canvas.pack(fill="x", padx=16, pady=(0, 14))

    def _draw_bars(self, canvas, skill: str, period: str, canvas_w: int, tip_lbl):
        canvas.delete("all")
        canvas_h = 155
        LM, BM, TM, RM = 44, 32, 10, 10
        draw_w = canvas_w - LM - RM
        draw_h = canvas_h - TM - BM

        data = get_chart_data(skill if skill != "All" else None)

        today_d = study_date()
        if period == "30d":
            n_days = 30
        elif period == "90d":
            n_days = 90
        elif period == "1y":
            n_days = 365
        else:  # All time
            first = get_first_session_date()
            n_days = (today_d - first).days + 1 if first else 365

        days   = [(today_d - timedelta(days=n_days - 1 - i)) for i in range(n_days)]
        values = [data.get(d.strftime("%Y-%m-%d"), 0.0) for d in days]

        max_h = max(values) if any(v > 0 for v in values) else 0.0
        if max_h == 0:
            canvas.create_text(canvas_w // 2, canvas_h // 2,
                               text="no data", fill=MUTED,
                               font=("Helvetica", 13))
            return

        # Nice Y-axis ceiling
        if max_h <= 1:   nice_max = 1
        elif max_h <= 2: nice_max = 2
        elif max_h <= 5: nice_max = 5
        elif max_h <= 10: nice_max = 10
        else:            nice_max = math.ceil(max_h / 5) * 5

        # Axes
        canvas.create_line(LM, TM, LM, TM + draw_h, fill=BORDER, width=1)
        canvas.create_line(LM, TM + draw_h, LM + draw_w, TM + draw_h,
                          fill=BORDER, width=1)

        # Y-axis ticks
        for frac in [0.0, 0.5, 1.0]:
            y = TM + draw_h - frac * draw_h
            canvas.create_line(LM - 3, y, LM, y, fill=MUTED, width=1)
            label = f"{nice_max * frac:.0f}h"
            canvas.create_text(LM - 5, y, text=label,
                               anchor="e", fill=MUTED, font=("Helvetica", 8))

        # Bars
        bar_total_w = draw_w / n_days
        bar_w = max(1.5, bar_total_w * 0.75)

        for i, (d, val) in enumerate(zip(days, values)):
            if val <= 0:
                continue
            x_center = LM + (i + 0.5) * bar_total_w
            bar_h = (val / nice_max) * draw_h
            x0 = x_center - bar_w / 2
            y1 = TM + draw_h
            y0 = max(TM + 1.0, y1 - bar_h)
            ratio = val / max_h
            fill = DARK if ratio >= 0.75 else (DARK2 if ratio >= 0.4 else BORDER)
            canvas.create_rectangle(x0, y0, x0 + bar_w, y1, fill=fill, outline="")

        # X-axis date labels: interval scales with range
        label_every = max(1, n_days // 6)
        for i, d in enumerate(days):
            if i % label_every == 0:
                x = LM + (i + 0.5) * bar_total_w
                canvas.create_text(x, TM + draw_h + 6, text=d.strftime("%d.%m"),
                                  fill=MUTED, font=("Helvetica", 8), anchor="n")

        # Hover — tip drawn inside canvas at bottom margin, centered on bar X
        btw = bar_total_w

        def _hover(event):
            canvas.delete("tip")
            idx = int((event.x - LM) / btw)
            if 0 <= idx < n_days:
                d   = days[idx]
                val = values[idx]
                txt = (f"{d.strftime('%d-%m-%y')}  ·  {val:.1f}h" if val > 0
                       else f"{d.strftime('%d-%m-%y')}  ·  —")
                x_ctr = LM + (idx + 0.5) * btw
                tip_x = max(50, min(x_ctr, canvas_w - 50))
                canvas.create_text(tip_x, canvas_h - 4, text=txt, fill=num_color(TEXT, PANEL),
                                   font=("Helvetica", 10), anchor="s", tags="tip")

        canvas.bind("<Motion>", _hover)
        canvas.bind("<Leave>", lambda _: canvas.delete("tip"))

    # ── Stats View ────────────────────────────────────────────────────────────
    def _build_stats_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._stats_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._stats_scroll.pack(fill="both", expand=True, padx=18, pady=(22, 18))
        return view

    def _refresh_stats(self):
        if not hasattr(self, "_stats_scroll"):
            return
        for w in self._stats_scroll.winfo_children():
            w.destroy()

        hidden = set(load_settings().get("hidden_stats_elements", []))

        # ── Heatmap ───────────────────────────────────────────────────────────
        if "heatmap" not in hidden:
            hm_card = mk_card(self._stats_scroll)
            hm_card.pack(fill="x", pady=5, padx=6)
            self._draw_heatmap(hm_card)

        # ── Bar chart (last 60 days) ───────────────────────────────────────────
        if "bar_chart" not in hidden:
            bar_card = mk_card(self._stats_scroll)
            bar_card.pack(fill="x", pady=5, padx=6)
            self._draw_bar_chart(bar_card)

        # ── Line graph (all time) ──────────────────────────────────────────────
        if "line_chart" not in hidden:
            line_card = mk_card(self._stats_scroll)
            line_card.pack(fill="x", pady=5, padx=6)
            self._draw_line_graph(line_card)

        # ── Distribution (sorted daily hours) ───────────────────────────────────
        if "distribution" not in hidden:
            dist_card = mk_card(self._stats_scroll)
            dist_card.pack(fill="x", pady=5, padx=6)
            self._draw_distribution_chart(dist_card)

        if len(hidden) >= len(STATS_ELEMENTS):
            mk_label(self._stats_scroll, "no elements enabled",
                     size=12, color=MUTED).pack(pady=40)

    # ── Line graph ────────────────────────────────────────────────────────────
    def _make_flat_dropdown(self, parent, ctrl, canvas, btn_width, options,
                             is_selected, on_pick, label_getter, on_change,
                             close_on_pick=True):
        """Shared flat-button dropdown: a toggle CTkButton that opens a
        floating CTkFrame of flat option buttons positioned below it.
        Returns the toggle button (caller packs it)."""
        _popup_frame = [None]
        _root_bind_id = [None]

        _btn_var = ctk.StringVar(value=label_getter())
        toggle_btn = ctk.CTkButton(
            ctrl, textvariable=_btn_var, width=btn_width, height=28, corner_radius=8,
            fg_color=CARD, hover_color=BORDER, text_color=TEXT,
            font=ctk.CTkFont(size=12),
        )

        def _update_label():
            _btn_var.set(label_getter())

        def _unbind_root():
            if _root_bind_id[0] is not None:
                try:
                    parent.winfo_toplevel().unbind("<Button-1>", _root_bind_id[0])
                except Exception:
                    pass
                _root_bind_id[0] = None

        def _close_popup(*_):
            _unbind_root()
            if _popup_frame[0]:
                try:
                    _popup_frame[0].place_forget()
                    _popup_frame[0].destroy()
                except Exception:
                    pass
                _popup_frame[0] = None

        def _pick(name, btn):
            on_pick(name)
            _update_label()
            on_change()

        def _open_popup():
            if _popup_frame[0]:
                _close_popup()
                return

            # Float a plain frame over the parent — no Toplevel, no focus stealing
            popup = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=8,
                                 border_width=1, border_color=BORDER)
            _popup_frame[0] = popup

            # Position below toggle button, right-aligned
            ctrl.update_idletasks()
            toggle_btn.update_idletasks()
            tx = ctrl.winfo_x() + toggle_btn.winfo_x()
            ty = ctrl.winfo_y() + ctrl.winfo_height() + 2
            popup_w = btn_width + 6
            popup.place(x=tx + toggle_btn.winfo_width() - popup_w, y=ty)
            popup.lift()

            opt_btns = {}
            for name in options:
                active = is_selected(name)
                b = ctk.CTkButton(
                    popup, text=name, width=popup_w - 8, height=26, corner_radius=0,
                    fg_color="transparent", hover_color=BG,
                    border_width=1,
                    border_color=DARK if active else BORDER,
                    text_color=DARK if active else MUTED,
                    font=ctk.CTkFont(size=11),
                    command=lambda n=name: None,
                )
                b.pack(padx=4, pady=(4 if name == options[0] else 0, 4 if name == options[-1] else 0))
                opt_btns[name] = b

            def _handle_pick(n, btn):
                _pick(n, btn)
                if close_on_pick:
                    _close_popup()
                else:
                    for nm, bb in opt_btns.items():
                        act = is_selected(nm)
                        bb.configure(border_color=DARK if act else BORDER,
                                     text_color=DARK if act else MUTED)

            for name, b in opt_btns.items():
                b.configure(command=lambda n=name, btn=b: _handle_pick(n, btn))

            # Close when clicking outside popup or toggle button
            def _maybe_close(event):
                if not _popup_frame[0]:
                    return
                try:
                    px, py = popup.winfo_rootx(), popup.winfo_rooty()
                    pw, ph = popup.winfo_width(), popup.winfo_height()
                    inside_popup = (px <= event.x_root <= px + pw and py <= event.y_root <= py + ph)
                    tbx, tby = toggle_btn.winfo_rootx(), toggle_btn.winfo_rooty()
                    tbw, tbh = toggle_btn.winfo_width(), toggle_btn.winfo_height()
                    inside_toggle = (tbx <= event.x_root <= tbx + tbw and tby <= event.y_root <= tby + tbh)
                    if not inside_popup and not inside_toggle:
                        _close_popup()
                except Exception:
                    _close_popup()

            # Delay by one tick so the current click doesn't immediately close it
            def _bind_root():
                _root_bind_id[0] = parent.winfo_toplevel().bind("<Button-1>", _maybe_close, add="+")
            parent.after(1, _bind_root)

        toggle_btn.configure(command=_open_popup)
        canvas.bind("<Destroy>", lambda e: _close_popup())
        return toggle_btn

    def _draw_line_graph(self, parent):
        ctrl = ctk.CTkFrame(parent, fg_color="transparent")
        ctrl.pack(fill="x", padx=16, pady=(14, 6))

        skill_names = [name for name, _ in get_user_skills()]
        selected: set = set()  # empty = All

        range_options = ["Total", "1Y", "90D", "30D"]
        selected_range = ["Total"]

        canvas = tk.Canvas(parent, height=165, bg=PANEL, highlightthickness=0)

        def _redraw(*_):
            w = canvas.winfo_width()
            if w < 50:
                return
            self._draw_lines(canvas, list(selected), w, selected_range[0])

        _line_pending = [None]
        def _debounce(*_):
            if _line_pending[0]:
                canvas.after_cancel(_line_pending[0])
            _line_pending[0] = canvas.after(80, _redraw)
        canvas.bind("<Configure>", _debounce)

        # Skill multi-select dropdown (rightmost)
        def _skill_toggle_pick(name):
            if name in selected:
                selected.discard(name)
            else:
                selected.add(name)

        skill_btn = self._make_flat_dropdown(
            parent, ctrl, canvas, 130, skill_names,
            is_selected=lambda n: n in selected,
            on_pick=_skill_toggle_pick,
            label_getter=lambda: (", ".join(sorted(selected)) if selected else "All"),
            on_change=_redraw,
            close_on_pick=False,
        )
        skill_btn.pack(side="right")

        # Range single-select dropdown (left of skill dropdown)
        def _range_pick(name):
            selected_range[0] = name

        range_btn = self._make_flat_dropdown(
            parent, ctrl, canvas, 80, range_options,
            is_selected=lambda n: n == selected_range[0],
            on_pick=_range_pick,
            label_getter=lambda: selected_range[0],
            on_change=_redraw,
        )
        range_btn.pack(side="right", padx=(0, 8))

        canvas.pack(fill="x", padx=16, pady=(0, 14))

    def _draw_lines(self, canvas, skills: list, canvas_w: int, range_key: str = "Total"):
        GREY_PALETTE = ["#1a1200", "#555555", "#888888", "#aaaaaa"]
        canvas.delete("all")
        canvas_h = 165
        LM, BM, TM, RM = 44, 32, 10, 10
        draw_w = canvas_w - LM - RM
        draw_h = canvas_h - TM - BM

        first = get_first_session_date()
        if not first:
            canvas.create_text(canvas_w // 2, canvas_h // 2,
                               text="no data", fill=MUTED,
                               font=("Helvetica", 13))
            return

        start_d = datetime.strptime(first, "%Y-%m-%d").date()
        today_d = study_date()
        full_num_days = (today_d - start_d).days + 1
        if full_num_days < 1:
            full_num_days = 1
        full_days = [start_d + timedelta(days=i) for i in range(full_num_days)]

        # Build full-history series first, so cumulative totals stay correct
        # regardless of the visible window.
        if not skills:
            data = get_chart_data(None)
            cum = []
            running = 0.0
            for d in full_days:
                running += data.get(d.strftime("%Y-%m-%d"), 0.0)
                cum.append(running)
            full_series = [("All", cum, DARK2)]
        else:
            full_series = []
            for i, sk in enumerate(skills):
                data = get_chart_data(sk)
                cum = []
                running = 0.0
                for d in full_days:
                    running += data.get(d.strftime("%Y-%m-%d"), 0.0)
                    cum.append(running)
                color = GREY_PALETTE[i % len(GREY_PALETTE)]
                full_series.append((sk, cum, color))

        # Slice to the requested window (values stay cumulative-from-start)
        RANGE_DAYS = {"1Y": 365, "90D": 90, "30D": 30}
        if range_key in RANGE_DAYS:
            window = RANGE_DAYS[range_key]
            start_idx = max(0, full_num_days - window)
        else:
            start_idx = 0
        days = full_days[start_idx:]
        num_days = len(days)
        series = [(label, cum[start_idx:], color) for label, cum, color in full_series]

        all_totals = [s[1][-1] for s in series if s[1]]
        global_max = max(all_totals) if all_totals and any(t > 0 for t in all_totals) else 0
        if global_max == 0:
            canvas.create_text(canvas_w // 2, canvas_h // 2,
                               text="no data", fill=MUTED,
                               font=("Helvetica", 13))
            return

        # Zoom the Y-axis to the visible window: bound it by the lowest and
        # highest cumulative values actually shown, not by 0..max, so short
        # windows (30D/90D) reveal the slope instead of looking flat against
        # the account's all-time total.
        visible_lows = [s[1][0] for s in series if s[1]]
        visible_highs = [s[1][-1] for s in series if s[1]]
        window_min = min(visible_lows)
        window_max = max(visible_highs)
        span = max(window_max - window_min, 1e-9)

        if span <= 10:    step = 1
        elif span <= 50:  step = 5
        elif span <= 200: step = 10
        elif span <= 500: step = 50
        else:             step = math.ceil(span / 500) * 100

        nice_min = math.floor(window_min / step) * step
        nice_max = math.ceil(window_max / step) * step
        if nice_max == nice_min:
            nice_max = nice_min + step
        nice_span = nice_max - nice_min

        # Axes
        canvas.create_line(LM, TM, LM, TM + draw_h, fill=BORDER, width=1)
        canvas.create_line(LM, TM + draw_h, LM + draw_w, TM + draw_h, fill=BORDER, width=1)

        # Y-axis ticks
        for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
            y = TM + draw_h - frac * draw_h
            canvas.create_line(LM - 3, y, LM, y, fill=MUTED, width=1)
            canvas.create_text(LM - 5, y, text=f"{nice_min + nice_span * frac:.0f}h",
                               anchor="e", fill=MUTED, font=("Helvetica", 8))

        def _x(i):
            if num_days == 1:
                return LM + draw_w // 2
            return LM + i * draw_w / (num_days - 1)

        def _y(val):
            return TM + draw_h - ((val - nice_min) / nice_span) * draw_h

        # Draw each series
        for label, cum, color in series:
            coords = []
            for i, v in enumerate(cum):
                coords.extend([_x(i), _y(v)])
            if len(coords) >= 4:
                canvas.create_line(*coords, fill=color, width=1.5, smooth=False)
            # Inline label at rightmost point (multi-series only)
            if len(series) > 1 and cum:
                rx = _x(num_days - 1) - 2
                ry = _y(cum[-1])
                canvas.create_text(rx, ry, text=label, fill=color,
                                   font=("Helvetica", 7), anchor="e")

        # X-axis month labels
        prev_month = None
        any_month_label = False
        for i, d in enumerate(days):
            if d.day == 1:
                m = d.strftime("%b %y")
                if m != prev_month:
                    canvas.create_text(
                        _x(i), TM + draw_h + 6,
                        text=d.strftime("%b '%y") if d.month == 1 else d.strftime("%b"),
                        fill=MUTED, font=("Helvetica", 8), anchor="n",
                    )
                    prev_month = m
                    any_month_label = True

        # For short windows with no month-start in range, show start/end dates
        if range_key in ("30D", "90D") and not any_month_label and num_days >= 2:
            canvas.create_text(_x(0), TM + draw_h + 6, text=days[0].strftime("%d %b"),
                               fill=MUTED, font=("Helvetica", 8), anchor="n")
            canvas.create_text(_x(num_days - 1), TM + draw_h + 6, text=days[-1].strftime("%d %b"),
                               fill=MUTED, font=("Helvetica", 8), anchor="n")

        # Hover tooltip — same position logic, multi-line when multiple series
        def _hover(event):
            canvas.delete("tip")
            if num_days < 2:
                return
            frac = (event.x - LM) / draw_w
            idx = max(0, min(num_days - 1, round(frac * (num_days - 1))))
            d = days[idx]
            date_str = d.strftime("%d-%m-%y")
            if len(series) == 1:
                txt = f"{date_str}  ·  {series[0][1][idx]:.1f}h"
            else:
                lines = [date_str] + [f"{lbl}  {cum[idx]:.1f}h" for lbl, cum, _ in series]
                txt = "\n".join(lines)
            tip_x = max(50, min(event.x, canvas_w - 50))
            canvas.create_text(tip_x, canvas_h - 1, text=txt, fill=num_color(TEXT, PANEL),
                               font=("Helvetica", 10), anchor="s", tags="tip")

        canvas.bind("<Motion>", _hover)
        canvas.bind("<Leave>", lambda _: canvas.delete("tip"))

    # ── Distribution (sorted daily hours) ────────────────────────────────────
    def _draw_distribution_chart(self, parent):
        canvas = tk.Canvas(parent, height=155, bg=PANEL, highlightthickness=0)

        def _redraw(*_):
            w = canvas.winfo_width()
            if w < 50:
                return
            self._draw_distribution(canvas, w)

        _dist_pending = [None]
        def _redraw_debounced_dist(*_):
            if _dist_pending[0]:
                canvas.after_cancel(_dist_pending[0])
            _dist_pending[0] = canvas.after(80, _redraw)
        canvas.bind("<Configure>", _redraw_debounced_dist)

        canvas.pack(fill="x", padx=16, pady=(14, 14))

    def _draw_distribution(self, canvas, canvas_w: int):
        canvas.delete("all")
        canvas_h = 155
        LM, BM, TM, RM = 44, 32, 10, 10
        draw_w = canvas_w - LM - RM
        draw_h = canvas_h - TM - BM

        data_dict = get_chart_data(None)
        values = list(data_dict.values())
        if not values:
            canvas.create_text(canvas_w // 2, canvas_h // 2,
                               text="no data", fill=MUTED,
                               font=("Helvetica", 13))
            return

        BUCKET = 0.25
        n_buckets = max(1, math.ceil(max(values) / BUCKET))
        counts = [0] * n_buckets
        for v in values:
            idx = min(n_buckets - 1, int(v / BUCKET))
            counts[idx] += 1

        max_count = max(counts)
        if max_count <= 1:    nice_max = 1
        elif max_count <= 2:  nice_max = 2
        elif max_count <= 5:  nice_max = 5
        elif max_count <= 10: nice_max = 10
        else:                 nice_max = math.ceil(max_count / 5) * 5

        # Axes
        canvas.create_line(LM, TM, LM, TM + draw_h, fill=BORDER, width=1)
        canvas.create_line(LM, TM + draw_h, LM + draw_w, TM + draw_h,
                          fill=BORDER, width=1)

        # Y-axis ticks — day counts
        for frac in [0.0, 0.5, 1.0]:
            y = TM + draw_h - frac * draw_h
            canvas.create_line(LM - 3, y, LM, y, fill=MUTED, width=1)
            canvas.create_text(LM - 5, y, text=f"{nice_max * frac:.0f}",
                               anchor="e", fill=MUTED, font=("Helvetica", 8))

        # Bars — one per 0.25h bucket
        bucket_w = draw_w / n_buckets
        bar_w = max(1.5, bucket_w * 0.8)

        for i, cnt in enumerate(counts):
            if cnt <= 0:
                continue
            x_center = LM + (i + 0.5) * bucket_w
            bar_h = (cnt / nice_max) * draw_h
            x0 = x_center - bar_w / 2
            y1 = TM + draw_h
            y0 = max(TM + 1.0, y1 - bar_h)
            ratio = cnt / max_count
            fill = DARK if ratio >= 0.75 else (DARK2 if ratio >= 0.4 else BORDER)
            canvas.create_rectangle(x0, y0, x0 + bar_w, y1, fill=fill, outline="")

        # Minimal dot marking today's bar
        today_str = study_date().strftime("%Y-%m-%d")
        today_val = data_dict.get(today_str)
        if today_val is not None:
            today_idx = min(n_buckets - 1, int(today_val / BUCKET))
            today_cnt = counts[today_idx]
            dot_x = LM + (today_idx + 0.5) * bucket_w
            dot_bar_h = (today_cnt / nice_max) * draw_h
            dot_y0 = max(TM + 1.0, (TM + draw_h) - dot_bar_h)
            dot_y = dot_y0 - 6
            canvas.create_oval(dot_x - 3, dot_y - 3, dot_x + 3, dot_y + 3,
                              fill=DARK, outline="")

        # X-axis hour labels — nice round hour step, ~6-8 labels across the range
        max_h_range = n_buckets * BUCKET
        if max_h_range <= 2:    label_step_h = 0.5
        elif max_h_range <= 4:  label_step_h = 1
        elif max_h_range <= 10: label_step_h = 2
        else:                   label_step_h = math.ceil(max_h_range / 6)
        label_every = max(1, round(label_step_h / BUCKET))
        for i in range(0, n_buckets + 1, label_every):
            x = LM + i * bucket_w
            canvas.create_text(x, TM + draw_h + 6, text=f"{i * BUCKET:g}h",
                              fill=MUTED, font=("Helvetica", 8), anchor="n")

        # Suffix counts so hover can show "% of days beyond this bucket"
        total = len(values)
        suffix_counts = [0] * (n_buckets + 1)
        for i in range(n_buckets - 1, -1, -1):
            suffix_counts[i] = suffix_counts[i + 1] + counts[i]

        # Hover — bucket under cursor -> range + day count + % of days above it
        def _hover(event):
            canvas.delete("tip")
            idx = int((event.x - LM) / bucket_w)
            if 0 <= idx < n_buckets:
                lo, hi = idx * BUCKET, (idx + 1) * BUCKET
                cnt = counts[idx]
                above_cnt = suffix_counts[idx + 1]
                incl_cnt = cnt + above_cnt
                pct_above = (above_cnt / total * 100) if total else 0.0
                txt = f"{lo:.1f}-{hi:.1f}h  ·  {cnt}d  ·  >{pct_above:.1f}% ({incl_cnt}d)"
                x_ctr = LM + (idx + 0.5) * bucket_w
                tip_x = max(50, min(x_ctr, canvas_w - 50))
                tip_id = canvas.create_text(tip_x, canvas_h - 4, text=txt, fill=num_color(TEXT, PANEL),
                                            font=("Helvetica", 10), anchor="s", tags="tip")
                bbox = canvas.bbox(tip_id)
                if bbox:
                    x0, _, x1, _ = bbox
                    if x0 < 2:
                        canvas.move(tip_id, 2 - x0, 0)
                    elif x1 > canvas_w - 2:
                        canvas.move(tip_id, canvas_w - 2 - x1, 0)

        canvas.bind("<Motion>", _hover)
        canvas.bind("<Leave>", lambda _: canvas.delete("tip"))

    # ── Leaderboard View ──────────────────────────────────────────────────────
    # ── Records ───────────────────────────────────────────────────────────────

    def _build_records_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._rec_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._rec_scroll.pack(fill="both", expand=True, padx=0, pady=0)
        return view

    def _refresh_records(self):
        if not hasattr(self, "_rec_scroll"):
            return
        for w in self._rec_scroll.winfo_children():
            w.destroy()
        sc = self._rec_scroll

        def fmt_min(m):
            m = int(m or 0)
            h, mn = divmod(m, 60)
            if h and mn:
                return f"{h}h{mn}m"
            elif h:
                return f"{h}h"
            return f"{mn}m"

        def fmt_min_decimal(m):
            """Compact decimal hours for compact rows: 20.5h"""
            val = (m or 0) / 60
            if val >= 10:
                return f"{val:.0f}h"
            return f"{val:.1f}h"

        def fmt_date_short(label: str) -> str:
            """Convert any date label to compact form.
            'Sat, 14 Mar 2026'      → '14.03.26'
            '09 Mar – 15 Mar 2026'  → '09.03.26 – 15.03.26'
            'March 2026'            → 'Mar 26'
            """
            import re
            from datetime import datetime as _dtt

            # range: "09 Mar – 15 Mar 2026" or "09 Mar – 15 Mar 2026"
            range_m = re.match(
                r"^(\d{1,2} \w{3})\s*[–-]\s*(\d{1,2} \w{3} \d{4})$", label.strip()
            )
            if range_m:
                part1 = range_m.group(1)
                part2 = range_m.group(2)
                # extract year from part2
                year_m = re.search(r"(\d{4})$", part2)
                year = year_m.group(1) if year_m else ""
                try:
                    d1 = _dtt.strptime(f"{part1} {year}", "%d %b %Y").strftime("%d-%m-%y")
                    d2 = _dtt.strptime(part2, "%d %b %Y").strftime("%d-%m-%y")
                    return f"{d1} to {d2}"
                except Exception:
                    pass

            # month label: "March 2026" or "Mar 2026"
            for fmt in ("%B %Y", "%b %Y"):
                try:
                    return _dtt.strptime(label.strip(), fmt).strftime("%b %y")
                except Exception:
                    pass

            # single date: "Sat, 14 Mar 2026" or "14 Mar 2026"
            for fmt in ("%a, %d %b %Y", "%d %b %Y"):
                try:
                    return _dtt.strptime(label.strip(), fmt).strftime("%d-%m-%y")
                except Exception:
                    pass

            # ISO date fallback
            m = re.search(r"(\d{4}-\d{2}-\d{2})", label)
            if m:
                try:
                    from datetime import date as _date
                    return _date.fromisoformat(m.group(1)).strftime("%d-%m-%y")
                except Exception:
                    pass
            return label

        def skill_color(sk):
            return _skill_color(sk)

        def draw_bar(parent, breakdown: dict, total_min: float, height=6,
                     status_lbl=None):
            """Draw a proportional skill-color bar. Hover shows info in status_lbl."""
            bar_host = ctk.CTkFrame(parent, fg_color="transparent", height=height + 4)
            bar_host.pack(fill="x", padx=0, pady=(6, 0))
            bar_host.pack_propagate(False)
            canvas = tk.Canvas(bar_host, height=height, bg=PANEL,
                               highlightthickness=0, bd=0)
            canvas.pack(fill="x", expand=True)

            if not breakdown or total_min <= 0:
                return

            skills_sorted = sorted(breakdown.items(), key=lambda x: -x[1])

            def _redraw(event=None):
                canvas.delete("all")
                W = canvas.winfo_width()
                if W < 2:
                    return
                x = 0
                segments = []
                for sk, mins in skills_sorted:
                    if mins <= 0:
                        continue
                    w = max(1, int(W * mins / total_min))
                    canvas.create_rectangle(x, 0, x + w, height,
                                            fill=skill_color(sk), outline="")
                    segments.append((sk, mins, x, x + w))
                    x += w
                if x < W and segments:
                    canvas.create_rectangle(x, 0, W, height,
                                            fill=skill_color(segments[-1][0]), outline="")

                def on_move(e, segs=segments, tot=total_min, slbl=status_lbl):
                    hit = next(((sk, m) for sk, m, x0, x1 in segs if x0 <= e.x <= x1), None)
                    if hit and slbl is not None:
                        pct = int(hit[1] / tot * 100 + 0.5)
                        h_val = hit[1] / 60
                        h_str = f"{h_val:.1f}h" if h_val < 10 else f"{int(h_val)}h"
                        # hover-only tooltip mixes skill + %/h too tightly to split;
                        # hide it as a whole when numbers are hidden
                        slbl.configure(text=f"{hit[0]}  {pct}%  {h_str}",
                                       text_color=num_color(MUTED, PANEL))
                    elif slbl is not None:
                        slbl.configure(text="")

                def on_leave(e, slbl=status_lbl):
                    if slbl is not None:
                        slbl.configure(text="")

                canvas.bind("<Motion>", on_move)
                canvas.bind("<Leave>", on_leave)

            _redraw_pending = [None]
            def _redraw_debounced(event=None, _cv=canvas, _pend=_redraw_pending):
                if _pend[0]:
                    _cv.after_cancel(_pend[0])
                _pend[0] = _cv.after(60, _redraw)
            canvas.bind("<Configure>", _redraw_debounced)
            canvas.after(50, _redraw)

        def skill_list(parent, breakdown: dict, total_min: float):
            """Compact percentage list: MATH 42%  TECH 31%  ..."""
            if not breakdown or total_min <= 0:
                return
            items = sorted(breakdown.items(), key=lambda x: -x[1])
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", pady=(5, 0))
            for sk, mins in items:
                pct = int(mins / total_min * 100 + 0.5)
                color = skill_color(sk)
                dot = tk.Canvas(row, width=7, height=7, bg=PANEL,
                                highlightthickness=0)
                dot.pack(side="left", padx=(0, 2))
                dot.create_oval(0, 0, 7, 7, fill=color, outline="")
                mk_label(row, f"{sk} {pct}%", size=11, color=MUTED).pack(
                    side="left", padx=(0, 10))

        def section_header(parent, title: str, top_pad=14):
            h = ctk.CTkFrame(parent, fg_color="transparent")
            h.pack(fill="x", padx=28, pady=(top_pad, 6))
            mk_label(h, title.upper(), size=10, weight="bold", color=DIM).pack(side="left")
            ctk.CTkFrame(h, height=1, fg_color=BORDER).pack(
                side="left", fill="x", expand=True, padx=(10, 0), pady=(1, 0))

        def hero_card(parent, record: dict, session_count: int = None,
                      period: str = "day"):
            """Full-detail card for the #1 record."""
            card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=14)
            card.pack(fill="x", padx=28, pady=(0, 4))

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=16)

            # top row: time + date — with numbers hidden, show the date big instead
            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            if hide_numbers():
                mk_label(top, fmt_date_short(record["label"]), size=36,
                         weight="bold", color=DARK).pack(side="left")
            else:
                mk_label(top, fmt_min_decimal(record["total_min"]), size=36,
                         weight="bold", color=DARK).pack(side="left")
                mk_label(top, fmt_date_short(record["label"]), size=13, color=MUTED).pack(
                    side="right", anchor="s", pady=(0, 6))

            # skill breakdown bar + hover status
            hero_status = mk_label(inner, "", size=11, color=MUTED)
            draw_bar(inner, record.get("breakdown", {}), record["total_min"],
                     status_lbl=hero_status)
            hero_status.pack(anchor="w", pady=(4, 0))

            if session_count is not None:
                mk_label(inner, f"{session_count} sessions", size=11,
                         color=DIM).pack(anchor="w", pady=(2, 0))
            return card

        def compact_row(parent, rank: int, record: dict, is_skill=False,
                        single_skill: str = None, max_min: float = None,
                        status_lbl=None):
            """Minimal single-line row for ranks 2+, grid-aligned."""
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=28, pady=1)
            # col 0: rank (fixed), col 1: time (fixed), col 2: bar (expand), col 3: date (fixed)
            row.columnconfigure(2, weight=1)

            mk_label(row, f"#{rank}", size=11, color=DIM,
                     weight="bold", width=32).grid(row=0, column=0, sticky="w", padx=(0, 4))
            mk_label(row, fmt_min_decimal(record["total_min"]), size=13,
                     color=num_color(TEXT), width=60).grid(row=0, column=1, sticky="w")

            lbl_text = fmt_date_short(record.get("label", ""))
            mk_label(row, lbl_text, size=11, color=DIM, width=70).grid(
                row=0, column=3, sticky="e", padx=(12, 0))

            # inline skill bar
            breakdown = record.get("breakdown")
            total_min = record["total_min"]
            if single_skill:
                breakdown = {single_skill: total_min}

            bar_max = max_min if (max_min and max_min > 0) else total_min

            if breakdown and total_min > 0 and bar_max > 0:
                bar_frame = ctk.CTkFrame(row, fg_color="transparent", height=14)
                bar_frame.grid(row=0, column=2, sticky="ew", padx=(12, 0))
                bar_frame.grid_propagate(False)
                bc = tk.Canvas(bar_frame, height=4, bg=BG, highlightthickness=0)
                bc.place(relx=0, rely=0.5, relwidth=1, anchor="w", y=-2)

                skills_sorted = sorted(breakdown.items(), key=lambda x: -x[1])

                def _redraw_inline(event=None, c=bc, sk_list=skills_sorted,
                                   tot=total_min, bmax=bar_max, slbl=status_lbl):
                    c.delete("all")
                    W = c.winfo_width()
                    if W < 2:
                        return
                    bar_w = max(4, int(W * tot / bmax))
                    x = 0
                    segs = []
                    for sk, mins in sk_list:
                        if mins <= 0:
                            continue
                        sw = max(1, int(bar_w * mins / tot))
                        c.create_rectangle(x, 0, x + sw, 4,
                                           fill=skill_color(sk), outline="")
                        segs.append((sk, mins, x, x + sw))
                        x += sw

                    def _on_move(e, c=c, segs=segs, tot=tot, slbl=slbl):
                        hit = next(((sk, m) for sk, m, x0, x1 in segs
                                    if x0 <= e.x <= x1), None)
                        if hit and slbl is not None:
                            pct = int(hit[1] / tot * 100 + 0.5)
                            h_val = hit[1] / 60
                            h_str = f"{h_val:.1f}h" if h_val < 10 else f"{int(h_val)}h"
                            slbl.configure(text=f"{hit[0]}  {pct}%  {h_str}",
                                           text_color=num_color(MUTED))
                        elif slbl is not None:
                            slbl.configure(text="")

                    def _on_leave(e, slbl=slbl):
                        if slbl is not None:
                            slbl.configure(text="")

                    c.bind("<Motion>", _on_move)
                    c.bind("<Leave>", _on_leave)

                _inline_pending = [None]
                def _redraw_inline_debounced(event=None, c=bc, _pend=_inline_pending):
                    if _pend[0]:
                        c.after_cancel(_pend[0])
                    _pend[0] = c.after(60, _redraw_inline)
                bc.bind("<Configure>", _redraw_inline_debounced)
                bc.after(60, _redraw_inline)

        def load_more_btn(parent, callback, anchor="w"):
            b = ctk.CTkButton(
                parent, text="+ 3 more", width=90, height=26,
                fg_color="transparent", hover_color=BORDER,
                text_color=MUTED, border_width=1, border_color=BORDER,
                font=ctk.CTkFont(size=11), corner_radius=8,
                command=callback,
            )
            if anchor == "center":
                b.pack(pady=(4, 0))
            else:
                b.pack(anchor="w", padx=28, pady=(4, 0))
            return b

        def collapse_btn(parent, callback):
            lbl = ctk.CTkLabel(parent, text="⌃", font=("Helvetica", 20),
                               text_color="#888880", fg_color="transparent",
                               cursor="")
            lbl.pack(anchor="w", padx=32, pady=(0, 0))
            lbl.bind("<Button-1>", lambda e: callback())
            lbl.bind("<Enter>", lambda e: lbl.configure(text_color="#555550"))
            lbl.bind("<Leave>", lambda e: lbl.configure(text_color="#888880"))

        def render_period_section(title: str, period: str):
            records = get_best_periods(period)
            if not records:
                return
            section_header(sc, title)
            shown_state = {"n": 1}
            container = ctk.CTkFrame(sc, fg_color="transparent")
            container.pack(fill="x")
            # shared status label — lives outside container so it survives re-renders
            status_lbl = mk_label(sc, "", size=11, color=MUTED)
            status_lbl.pack(anchor="w", padx=28, pady=(0, 6))

            def _render():
                for w in container.winfo_children():
                    w.destroy()
                n = shown_state["n"]
                if not records:
                    return
                r0 = records[0]
                cnt = r0.get("session_count")
                hero_card(container, r0, cnt, period)

                max_m = records[0]["total_min"] if records else 1
                for i in range(1, min(n, len(records))):
                    compact_row(container, i + 1, records[i], max_min=max_m,
                                status_lbl=status_lbl)

                if n < len(records):
                    def _load(s=shown_state):
                        s["n"] = min(s["n"] + 3, len(records))
                        _render()
                    load_more_btn(container, _load)

                if n > 1:
                    def _collapse(s=shown_state):
                        s["n"] = 1
                        _render()
                    collapse_btn(container, _collapse)

            _render()

        # ── Best Day / Week / Month ───────────────────────────────────────────
        _period_list = [("Best Day", "day"), ("Best Week", "week"), ("Best Month", "month")]
        all_period_records = {p: get_best_periods(p) for _, p in _period_list}

        top_row = ctk.CTkFrame(sc, fg_color="transparent")
        top_row.pack(fill="x", padx=28, pady=(22, 0))
        top_row.columnconfigure(0, weight=1)
        top_row.columnconfigure(1, weight=1)
        top_row.columnconfigure(2, weight=1)

        # shared expansion area — shows extras for whichever period was last clicked
        shared_state  = {"period": None, "n": 0}
        shared_area   = ctk.CTkFrame(sc, fg_color="transparent")
        shared_status = mk_label(sc, "", size=11, color=MUTED)

        def _render_shared():
            for w in shared_area.winfo_children():
                w.destroy()
            shared_status.configure(text="")
            period = shared_state["period"]
            n      = shared_state["n"]
            if not period or n == 0:
                shared_area.pack_forget()
                shared_status.pack_forget()
                return
            shared_area.pack(fill="x", after=top_row, pady=(6, 0))
            shared_status.pack(anchor="w", padx=28, pady=(0, 2), after=shared_area)
            records = all_period_records[period]
            max_m   = records[0]["total_min"] if records else 1
            for i in range(1, min(n + 1, len(records))):
                compact_row(shared_area, i + 1, records[i], max_min=max_m,
                            status_lbl=shared_status)
            def _collapse_shared(s=shared_state):
                s["period"] = None
                s["n"] = 0
                _render_shared()
            collapse_btn(shared_area, _collapse_shared)

        def _expand_period(period):
            records = all_period_records[period]
            if not records or len(records) < 2:
                return
            if shared_state["period"] == period:
                shared_state["n"] = min(shared_state["n"] + 3, len(records) - 1)
            else:
                shared_state["period"] = period
                shared_state["n"] = min(3, len(records) - 1)
            _render_shared()

        for col_i, (lbl, period_key) in enumerate(_period_list):
            col = ctk.CTkFrame(top_row, fg_color="transparent")
            col.grid(row=0, column=col_i, sticky="new",
                     padx=(0, 12) if col_i < 2 else 0)

            records = all_period_records[period_key]
            card = ctk.CTkFrame(col, fg_color=PANEL, corner_radius=14)
            card.pack(fill="x")
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=18, pady=16)

            mk_label(inner, lbl.upper(), size=9, weight="bold", color=DIM).pack(anchor="w")
            if records:
                r = records[0]
                if not hide_numbers():
                    mk_label(inner, fmt_min_decimal(r["total_min"]), size=28,
                             weight="bold", color=DARK).pack(anchor="w", pady=(4, 0))
                mk_label(inner, fmt_date_short(r["label"]), size=11, color=MUTED).pack(
                    anchor="w", pady=(10, 0) if hide_numbers() else 0)
                top_status = mk_label(inner, "", size=11, color=MUTED)
                draw_bar(inner, r.get("breakdown", {}), r["total_min"], height=5,
                         status_lbl=top_status)
                top_status.pack(anchor="w", pady=(3, 0))
                if len(records) > 1:
                    load_more_btn(col, lambda p=period_key: _expand_period(p), anchor="center")
            else:
                mk_label(inner, "—", size=22, color=DIM).pack(anchor="w", pady=(4, 0))

        # ── Longest Streak (always visible, right below top-3) ───────────────
        streaks = get_all_streaks()
        if streaks:
            section_header(sc, "Longest Streak")
            s0 = streaks[0]
            streak_hero = ctk.CTkFrame(sc, fg_color=PANEL, corner_radius=14)
            streak_hero.pack(fill="x", padx=28, pady=(0, 4))
            sh_inner = ctk.CTkFrame(streak_hero, fg_color="transparent")
            sh_inner.pack(fill="x", padx=20, pady=16)
            sh_top = ctk.CTkFrame(sh_inner, fg_color="transparent")
            sh_top.pack(fill="x")
            mk_label(sh_top, f"{s0['length']} days", size=36,
                     weight="bold", color=DARK).pack(side="left")
            try:
                from datetime import date as _date
                d1 = _date.fromisoformat(s0["start_date"])
                d2 = _date.fromisoformat(s0["end_date"])
                sh_range = f"{d1.strftime('%d-%m-%y')} to {d2.strftime('%d-%m-%y')}"
            except Exception:
                sh_range = f"{s0['start_date']} to {s0['end_date']}"
            mk_label(sh_top, sh_range, size=13, color=MUTED).pack(
                side="right", anchor="s", pady=(0, 6))
            dot_row = ctk.CTkFrame(sh_inner, fg_color="transparent")
            dot_row.pack(fill="x", pady=(10, 0))
            dot_c = tk.Canvas(dot_row, height=12, bg=PANEL, highlightthickness=0)
            dot_c.pack(fill="x")
            _CIRCLE_CLR = "#5a4800"
            _SEP_CLR    = "#7a6510"
            def _draw_dots(event=None, s=s0):
                dot_c.delete("all")
                W = dot_c.winfo_width()
                length = s["length"]
                if length < 1 or W < 4:
                    return
                sz, gap, sep_w, sep_gap = 8, 4, 1, 6
                circle_step = sz + gap
                avail_w = max(circle_step, W - 20)

                # Every streak day, with a separator tick every 7 days — the
                # full list, never truncated; rows wrap instead of cutting off.
                elements = []
                for di in range(length):
                    elements.append(("circle", circle_step))
                    if (di + 1) % 7 == 0 and di + 1 < length:
                        elements.append(("sep", sep_w + sep_gap * 2))

                rows, cur_row, cur_w = [], [], 0
                for el in elements:
                    el_w = el[1]
                    if cur_row and cur_w + el_w > avail_w:
                        rows.append(cur_row)
                        cur_row, cur_w = [], 0
                    if not cur_row and el[0] == "sep":
                        continue  # no leading separator on a wrapped row
                    cur_row.append(el)
                    cur_w += el_w
                if cur_row:
                    rows.append(cur_row)

                row_h = 16
                dot_c.configure(height=max(12, len(rows) * row_h))
                # Left-aligned, like wrapped text continuing on the next
                # line — not re-centered per row.
                for ri, row in enumerate(rows):
                    x = sz // 2
                    cy = ri * row_h + row_h // 2
                    for el, el_w in row:
                        if el == "circle":
                            dot_c.create_oval(x, cy - sz // 2, x + sz, cy + sz // 2,
                                              fill="", outline=_CIRCLE_CLR, width=1.5)
                            x += el_w
                        else:
                            x += sep_gap
                            dot_c.create_line(x, cy - 4, x, cy + 4,
                                              fill=_SEP_CLR, width=sep_w)
                            x += sep_w + sep_gap
            _dots_pending = [None]
            def _draw_dots_debounced(event=None):
                if _dots_pending[0]:
                    dot_c.after_cancel(_dots_pending[0])
                _dots_pending[0] = dot_c.after(60, _draw_dots)
            dot_c.bind("<Configure>", _draw_dots_debounced)
            dot_c.after(60, _draw_dots)

        # longest streak extras — button visible by default, entries hidden until clicked
        if streaks and len(streaks) > 1:
            streak_state = {"n": 0}
            streak_container = ctk.CTkFrame(sc, fg_color="transparent")
            streak_container.pack(fill="x")

            def _render_streaks():
                for w in streak_container.winfo_children():
                    w.destroy()
                n = streak_state["n"]
                for i in range(0, min(n, len(streaks) - 1)):
                    s = streaks[i + 1]
                    try:
                        from datetime import date as _date
                        d1 = _date.fromisoformat(s["start_date"])
                        d2 = _date.fromisoformat(s["end_date"])
                        range_s = f"{d1.strftime('%d-%m-%y')} to {d2.strftime('%d-%m-%y')}"
                    except Exception:
                        range_s = f"{s['start_date']} to {s['end_date']}"
                    row = ctk.CTkFrame(streak_container, fg_color="transparent")
                    row.pack(fill="x", padx=28, pady=2)
                    row.columnconfigure(2, weight=1)
                    # col0: rank
                    mk_label(row, f"#{i+2}", size=11, color=DIM,
                             weight="bold", width=32).grid(row=0, column=0, sticky="w")
                    # col1: days count
                    mk_label(row, f"{s['length']}d", size=13,
                             color=TEXT, width=44).grid(row=0, column=1, sticky="w")
                    # col2: mini circle strip
                    c = tk.Canvas(row, height=10, bg=BG, highlightthickness=0)
                    c.grid(row=0, column=2, sticky="ew", padx=(8, 8))
                    length_s = s["length"]
                    def _draw_mini(event=None, cv=c, ln=length_s):
                        cv.delete("all")
                        W2 = cv.winfo_width()
                        if W2 < 4:
                            return
                        sz2, gap2, sep_w2, sep_gap2 = 6, 3, 1, 5
                        step2 = sz2 + gap2
                        max_c = min(ln, W2 // step2)
                        elements2 = []
                        for di in range(max_c):
                            elements2.append("c")
                            if (di + 1) % 7 == 0 and di + 1 < max_c:
                                elements2.append("s")
                        total2 = (elements2.count("c") * step2
                                  + elements2.count("s") * (sep_w2 + sep_gap2 * 2))
                        x2 = 0
                        cy2 = 5
                        for el in elements2:
                            if el == "c":
                                cv.create_oval(x2, cy2 - sz2 // 2, x2 + sz2, cy2 + sz2 // 2,
                                               fill="", outline=_CIRCLE_CLR, width=1.2)
                                x2 += step2
                            else:
                                x2 += sep_gap2
                                cv.create_line(x2, cy2 - 3, x2, cy2 + 3,
                                               fill=_SEP_CLR, width=sep_w2)
                                x2 += sep_w2 + sep_gap2
                        remaining2 = ln - elements2.count("c")
                        if remaining2 > 0:
                            cv.create_text(W2 - 2, cy2, anchor="e",
                                           text=f"+{remaining2}",
                                           fill=MUTED, font=("Helvetica", 8))
                    _mini_pending = [None]
                    def _draw_mini_debounced(event=None, cv_ref=c, _pend=_mini_pending):
                        if _pend[0]:
                            cv_ref.after_cancel(_pend[0])
                        _pend[0] = cv_ref.after(60, _draw_mini)
                    c.bind("<Configure>", _draw_mini_debounced)
                    c.after(80, _draw_mini)
                    # col3: date range
                    mk_label(row, range_s, size=11, color=DIM,
                             width=120).grid(row=0, column=3, sticky="e")
                if n < len(streaks) - 1:
                    def _load_s():
                        streak_state["n"] = min(streak_state["n"] + 3, len(streaks) - 1)
                        _render_streaks()
                    load_more_btn(streak_container, _load_s)
                if n > 0:
                    def _collapse_s():
                        streak_state["n"] = 0
                        _render_streaks()
                    collapse_btn(streak_container, _collapse_s)
            _render_streaks()

        # ── Detailed sections ─────────────────────────────────────────────────
        detail_container = ctk.CTkFrame(sc, fg_color="transparent")
        detail_container.pack(fill="x")
        # ── Best Day per Skill — pill selector ───────────────────────────────
        try:
            active_skills = [sk for sk, _ in get_user_skills()]
        except Exception:
            active_skills = []

        all_skill_records = {sk: get_best_days_for_skill(sk)
                             for sk in active_skills}
        active_skills = [sk for sk in active_skills if all_skill_records[sk]]
        # sort pills desc by each skill's best day
        active_skills.sort(key=lambda sk: all_skill_records[sk][0]["total_min"], reverse=True)
        # global max for relative bar scaling across all skills
        global_max_m = max(
            (all_skill_records[sk][0]["total_min"] for sk in active_skills),
            default=1,
        )

        if active_skills:
            section_header(detail_container, "Best Day per Skill")

            # pill bar
            pill_wrap = ctk.CTkFrame(detail_container, fg_color=CARD, corner_radius=14)
            pill_wrap.pack(fill="x", padx=28, pady=(0, 10))

            sk_pill_btns = {}
            sk_sel_state = {"skill": active_skills[0], "n": 1}

            # content area below pills
            sk_content = ctk.CTkFrame(detail_container, fg_color="transparent")
            sk_content.pack(fill="x")
            sk_status_lbl = mk_label(detail_container, "", size=11, color=MUTED)
            sk_status_lbl.pack(anchor="w", padx=28, pady=(0, 6))

            def _render_sk_content():
                for w in sk_content.winfo_children():
                    w.destroy()
                sk_status_lbl.configure(text="")
                skill  = sk_sel_state["skill"]
                n      = sk_sel_state["n"]
                records = all_skill_records[skill]
                if not records:
                    return
                r0 = records[0]

                card = ctk.CTkFrame(sk_content, fg_color=PANEL, corner_radius=14)
                card.pack(fill="x", padx=28, pady=(0, 4))
                inner = ctk.CTkFrame(card, fg_color="transparent")
                inner.pack(fill="x", padx=20, pady=16)
                top = ctk.CTkFrame(inner, fg_color="transparent")
                top.pack(fill="x")
                if hide_numbers():
                    mk_label(top, fmt_date_short(r0["label"]), size=36,
                             weight="bold", color=DARK).pack(side="left")
                else:
                    mk_label(top, fmt_min_decimal(r0["total_min"]), size=36,
                             weight="bold", color=DARK).pack(side="left")
                    mk_label(top, fmt_date_short(r0["label"]), size=13, color=MUTED).pack(
                        side="right", anchor="s", pady=(0, 6))

                bar_host = ctk.CTkFrame(inner, fg_color="transparent", height=10)
                bar_host.pack(fill="x", pady=(8, 0))
                bar_host.pack_propagate(False)
                sk_canvas = tk.Canvas(bar_host, height=6, bg=PANEL, highlightthickness=0)
                sk_canvas.pack(fill="x", expand=True)

                def _draw_sk_bar(event=None, c=sk_canvas, sk=skill,
                                 val=r0["total_min"], gmax=global_max_m):
                    c.delete("all")
                    W = c.winfo_width()
                    if W > 2:
                        bar_w = max(2, int(W * val / gmax))
                        c.create_rectangle(0, 0, bar_w, 6, fill=skill_color(sk), outline="")
                sk_canvas.bind("<Configure>", _draw_sk_bar)
                sk_canvas.after(60, _draw_sk_bar)

                for i in range(1, min(n, len(records))):
                    compact_row(sk_content, i + 1, records[i], is_skill=True,
                                single_skill=skill, max_min=global_max_m,
                                status_lbl=sk_status_lbl)

                if n < len(records):
                    def _load_sk():
                        sk_sel_state["n"] = min(sk_sel_state["n"] + 3, len(records))
                        _render_sk_content()
                    load_more_btn(sk_content, _load_sk)

                if n > 1:
                    def _collapse_sk():
                        sk_sel_state["n"] = 1
                        _render_sk_content()
                    collapse_btn(sk_content, _collapse_sk)

            def _select_skill(skill):
                # reset n so loaded entries are cleared on skill switch
                sk_sel_state["skill"] = skill
                sk_sel_state["n"] = 1
                for sk, btn in sk_pill_btns.items():
                    active = sk == skill
                    btn.configure(
                        fg_color=DARK if active else "transparent",
                        text_color=BG if active else MUTED,
                    )
                _render_sk_content()

            for sk in active_skills:
                is_first = sk == active_skills[0]
                b = ctk.CTkButton(
                    pill_wrap, text=sk, height=28, corner_radius=12,
                    fg_color=DARK if is_first else "transparent",
                    hover_color=DARK2,
                    text_color=BG if is_first else MUTED,
                    font=ctk.CTkFont(size=11, weight="bold"), border_width=0,
                    command=lambda s=sk: _select_skill(s),
                )
                b.pack(side="left", padx=2, pady=2)
                sk_pill_btns[sk] = b

            _render_sk_content()

        ctk.CTkFrame(detail_container, fg_color="transparent", height=40).pack()
        ctk.CTkFrame(sc, fg_color="transparent", height=20).pack()

    def _build_leaderboard_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)

        f = ctk.CTkFrame(view, fg_color="transparent")
        f.pack(padx=28, pady=(22, 8), fill="x")
        self._lb_period_val = "All Time"
        _lb_periods = ["Today", "This Week", "This Month", "This Year", "All Time"]
        def _lb_select(period):
            self._lb_period_val = period
            self._refresh_leaderboard()
        _lb_row, self._lb_btns = box_seg(
            f, [(p, p) for p in _lb_periods], "All Time", _lb_select, size=11,
        )
        _lb_row.pack(anchor="center")
        # compat shim so _refresh_leaderboard can read period
        class _LbPeriod:
            def __init__(self, ref): self._r = ref
            def get(self): return self._r._lb_period_val
        self._lb_period = _LbPeriod(self)

        self._lb_sum = mk_split_label(view, [("", False)], color=MUTED, size=12)
        self._lb_sum.pack(anchor="e", padx=22, pady=(4, 2))

        self._lb_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._lb_scroll.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        return view

    def _refresh_leaderboard(self, shown: int = 10):
        if not hasattr(self, "_lb_scroll"):
            return
        for w in self._lb_scroll.winfo_children():
            w.destroy()

        period = self._lb_period.get() if hasattr(self, "_lb_period") else "All Time"
        now = datetime.now()
        _sd = study_date()
        _end_h = load_settings().get("day_end_hour", 3)
        _end_time_str = f"{_end_h:02d}:00:00" if _end_h else None

        # For Today: fetch wall-clock date AND next calendar day (early-morning overflow)
        if period == "Today":
            _wall_today = _sd.isoformat()
            _next = (_sd + timedelta(days=1)).isoformat()
            date_filter = f"WHERE date = '{_wall_today}' OR date = '{_next}'"
        else:
            # Week/Month/Year need study-date normalization (a session before
            # day_end_hour belongs to the previous day), which a raw SQL date
            # prefilter can't express — filtered in Python below instead.
            date_filter = ""

        try:
            conn = sqlite3.connect(config.DB_FILE)
            cur = conn.cursor()
            cur.execute(
                f"SELECT duration, date, time, skill, intention "
                f"FROM pomodoro_session {date_filter}")
            rows = cur.fetchall()
            conn.close()
        except Exception:
            rows = []

        def _study_d(stored_date, time_s):
            if _end_time_str and time_s < _end_time_str:
                return stored_date - timedelta(days=1)
            return stored_date

        filtered = []
        for dur, date_s, time_s, skill, intention in rows:
            try:
                dur = float(dur)
                dt  = datetime.strptime(f"{date_s} {time_s}", "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            stored_date = dt.date()
            if period == "Today":
                # Include: wall-clock date=_sd AND time>=end_h (genuine today sessions)
                #          wall-clock date=_sd+1 AND time<end_h (early-morning overflow)
                if _end_time_str:
                    if not ((stored_date == _sd and time_s >= _end_time_str) or
                            (stored_date == _sd + timedelta(days=1) and time_s < _end_time_str)):
                        continue
                elif stored_date != _sd:
                    continue
            elif period == "This Week":
                study_d = _study_d(stored_date, time_s)
                _sd_iso = _sd.isocalendar()
                if not (study_d.isocalendar()[1] == _sd_iso[1] and study_d.isocalendar()[0] == _sd_iso[0]):
                    continue
            elif period == "This Month":
                study_d = _study_d(stored_date, time_s)
                if not (study_d.year == _sd.year and study_d.month == _sd.month):
                    continue
            elif period == "This Year":
                study_d = _study_d(stored_date, time_s)
                if study_d.year != _sd.year:
                    continue
            filtered.append((dur, dt, skill or "", intention or ""))

        total = sum(d for d, *_ in filtered)
        set_split_text(self._lb_sum, [
            ("Σ ", False), (f"{total / 60:.1f}h", True), (f" · {len(filtered)} sessions", False),
        ], color=MUTED, size=12)

        filtered.sort(key=lambda x: x[0], reverse=True)
        _medal_files = ["medal_gold.png", "medal_silver.png", "medal_copper.png"]
        _medal_imgs  = []
        _medal_h = 28
        for fn in _medal_files:
            try:
                p = os.path.join(os.path.dirname(__file__), "images", fn)
                raw = Image.open(p)
                w, h = raw.size
                _medal_w = round(_medal_h * w / h)
                img = raw.resize((_medal_w, _medal_h), Image.Resampling.LANCZOS)
                _medal_imgs.append(ctk.CTkImage(img, size=(_medal_w, _medal_h)))
            except Exception:
                _medal_imgs.append(None)
        mcolors = ["#92700a", "#7a5500", "#7a4500"]
        accent_cols = ["#c8960a", "#9e8060", "#b06030"]

        for i, (dur, dt, skill, intention) in enumerate(filtered[:shown]):
            is_top = i < 3
            acc = accent_cols[i] if is_top else BORDER
            rank_c = mcolors[i] if is_top else MUTED

            outer = ctk.CTkFrame(self._lb_scroll, fg_color=CARD, corner_radius=14)
            outer.pack(fill="x", pady=3, padx=4)

            # left accent stripe
            stripe = tk.Frame(outer, bg=acc, width=4)
            stripe.pack(side="left", fill="y")

            inner = ctk.CTkFrame(outer, fg_color="transparent")
            inner.pack(side="left", fill="x", expand=True, padx=(12, 14), pady=10)

            # top row: rank + duration on left, meta on right
            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")

            if is_top and _medal_imgs[i]:
                ctk.CTkLabel(top, text="", image=_medal_imgs[i],
                             fg_color="transparent").pack(side="left", padx=(0, 6))
            else:
                mk_label(top, f"#{i+1}", size=13, color=rank_c).pack(side="left")
            mk_label(top, f"  {dur:.0f} min", size=15, weight="bold",
                     color=rank_c if is_top else TEXT).pack(side="left")

            meta = f"{dt.strftime('%d-%m-%y')}  |  {dt.strftime('%H:%M')}  |  {skill}"
            mk_label(top, meta, size=11, color=DIM).pack(side="right")

            # intention below — max 2 lines (~110 chars)
            if intention:
                _MAX = 110
                txt = (intention[:_MAX].rstrip() + "…") if len(intention) > _MAX else intention
                mk_label(inner, txt, size=12, color=MUTED,
                         wraplength=800, justify="left").pack(anchor="w", pady=(2, 0))

        if not filtered:
            mk_label(self._lb_scroll, "No entries for this period.",
                     color=MUTED, size=14).pack(pady=40)
        elif shown < len(filtered):
            remaining = len(filtered) - shown
            mk_btn(
                self._lb_scroll,
                f"+ 10 more",
                command=lambda: self._refresh_leaderboard(shown + 10),
                width=220, height=36,
            ).pack(pady=14)

    # ── Ambience tab (looping background sound) ─────────────────────────────────
    def _build_ambience_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)

        SLOT_W = 220
        SLOT_H = 150
        GAP = 14

        def _load_slots():
            raw = list(load_settings().get("ambience_slots") or [])
            raw = (raw + [None] * 9)[:9]
            return raw

        def _save_slots(sl):
            save_settings("ambience_slots", sl)

        slots = _load_slots()
        face_state = ["front"] * 9
        amb_state = {"playing_idx": None, "start_ts": None, "busy": False}

        grid_frame = ctk.CTkFrame(view, fg_color="transparent")
        grid_frame.place(relx=0.5, rely=0.08, anchor="n")

        tiles = []
        overlays = []
        for i in range(9):
            t = ctk.CTkFrame(grid_frame, width=SLOT_W, height=SLOT_H, corner_radius=0,
                             fg_color=CARD, border_width=1, border_color=BORDER)
            t.grid(row=i // 3, column=i % 3, padx=GAP // 2, pady=GAP // 2)
            t.grid_propagate(False)
            tiles.append(t)

            # Hover-icon row is built once, eagerly, right here — never
            # destroyed/recreated later. A CTkFrame/CTkButton created and
            # shown on demand during live interaction (e.g. inside a hover
            # handler) can paint one incorrect (white) frame before
            # customtkinter resolves its real color; building it now, during
            # the tab's initial synchronous construction, means it's already
            # fully drawn long before the user can ever hover it.
            overlay = ctk.CTkFrame(t, fg_color=CARD, corner_radius=0, border_width=0)
            btn_kw = dict(
                width=22, height=20, corner_radius=0,
                fg_color=CARD, hover_color=BG,
                border_width=0, text_color=MUTED, font=ctk.CTkFont(size=10),
            )
            o_btn = ctk.CTkButton(overlay, text="o", command=lambda idx=i: _rename_slot(idx), **btn_kw)
            m_btn = ctk.CTkButton(overlay, text="-", command=lambda idx=i: _flip_face(idx), **btn_kw)
            x_btn = ctk.CTkButton(overlay, text="x", command=lambda idx=i: _delete_slot(idx), **btn_kw)
            o_btn.pack(side="left", padx=5)
            m_btn.pack(side="left", padx=5)
            x_btn.pack(side="left", padx=5)
            overlays.append({"frame": overlay, "o": o_btn, "m": m_btn, "x": x_btn})

        def _row_filled(row):
            return all(slots[row * 3 + c] is not None for c in range(3))

        def _row_has_any(row):
            return any(slots[row * 3 + c] is not None for c in range(3))

        def _refresh_rows_visibility():
            show2 = _row_filled(0) or _row_has_any(1)
            show3 = (show2 and _row_filled(1)) or _row_has_any(2)
            for c in range(3):
                (tiles[3 + c].grid() if show2 else tiles[3 + c].grid_remove())
            for c in range(3):
                (tiles[6 + c].grid() if show3 else tiles[6 + c].grid_remove())

        def _pointer_inside(tile):
            try:
                px, py = tile.winfo_pointerxy()
            except Exception:
                return False
            x0, y0 = tile.winfo_rootx(), tile.winfo_rooty()
            x1, y1 = x0 + tile.winfo_width(), y0 + tile.winfo_height()
            return x0 <= px <= x1 and y0 <= py <= y1

        def _slot_display_name(slot):
            lbl = (slot.get("label") or "").strip()
            if lbl:
                return lbl
            return os.path.splitext(os.path.basename(slot.get("path", "")))[0]

        def _assign_file(idx, path):
            slots[idx] = {"path": path, "label": os.path.splitext(os.path.basename(path))[0],
                          "total_seconds": 0.0, "play_count": 0}
            face_state[idx] = "front"
            _save_slots(slots)
            _refresh_rows_visibility()
            _render_tile(idx)

        def _handle_drop(event, idx):
            try:
                paths = view.tk.splitlist(event.data)
            except Exception:
                paths = [event.data] if event.data else []
            if not paths:
                return
            path = paths[0].strip("{}")
            if path:
                _assign_file(idx, path)

        def _register_drop(widget, idx):
            if not self._dnd_ready:
                return
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", lambda e, i=idx: _handle_drop(e, i))
            except Exception:
                pass

        def _flush_playing_time(idx):
            if amb_state["start_ts"] is not None and slots[idx] is not None:
                elapsed = max(0.0, _time.time() - amb_state["start_ts"])
                slots[idx]["total_seconds"] = slots[idx].get("total_seconds", 0.0) + elapsed
            amb_state["start_ts"] = None

        def _toggle_slot_play(idx):
            if amb_state["busy"]:
                return
            slot = slots[idx]
            if not slot or not slot.get("path"):
                return
            amb_state["busy"] = True

            if amb_state["playing_idx"] == idx:
                def _go_stop():
                    _audio.stop_bg_sound()
                    def _done():
                        _flush_playing_time(idx)
                        amb_state["playing_idx"] = None
                        amb_state["busy"] = False
                        _save_slots(slots)
                        _render_tile(idx)
                    self.after(0, _done)
                threading.Thread(target=_go_stop, daemon=True).start()
            else:
                prev_idx = amb_state["playing_idx"]
                def _go_play():
                    if prev_idx is not None:
                        _audio.stop_bg_sound()
                    ok = _audio.play_bg_sound(slot["path"])
                    def _done():
                        if prev_idx is not None:
                            _flush_playing_time(prev_idx)
                        amb_state["busy"] = False
                        if ok:
                            slot["play_count"] = slot.get("play_count", 0) + 1
                            amb_state["playing_idx"] = idx
                            amb_state["start_ts"] = _time.time()
                        else:
                            amb_state["playing_idx"] = None
                        _save_slots(slots)
                        if prev_idx is not None:
                            _render_tile(prev_idx)
                        _render_tile(idx)
                    self.after(0, _done)
                threading.Thread(target=_go_play, daemon=True).start()

        def _rename_slot(idx):
            slot = slots[idx]
            if not slot:
                return
            rd = ctk.CTkToplevel(view)
            rd.title("Rename")
            rd.geometry("300x128")
            rd.configure(fg_color=PANEL)
            rd.grab_set()
            rd.lift()
            rd.resizable(False, False)
            e = ctk.CTkEntry(rd, height=38, fg_color=CARD, border_color=BORDER,
                             text_color=TEXT, font=ctk.CTkFont(size=13))
            e.insert(0, _slot_display_name(slot))
            e.pack(fill="x", padx=20, pady=(20, 12))
            e.focus_set()
            e.select_range(0, "end")
            def _ok():
                t = e.get().strip()
                slot["label"] = t
                _save_slots(slots)
                _render_tile(idx)
                rd.destroy()
            e.bind("<Return>", lambda _: _ok())
            e.bind("<Escape>", lambda _: rd.destroy())
            mk_btn(rd, "OK", _ok, primary=True, height=34).pack(fill="x", padx=20)

        def _delete_slot(idx):
            if amb_state["playing_idx"] == idx:
                _audio.stop_bg_sound()
                amb_state["playing_idx"] = None
                amb_state["start_ts"] = None
            slots[idx] = None
            face_state[idx] = "front"
            _save_slots(slots)
            _refresh_rows_visibility()
            _render_tile(idx)

        def _flip_face(idx):
            face_state[idx] = "stats" if face_state[idx] == "front" else "front"
            _render_tile(idx)

        def _overlay_resting(idx):
            """Baseline (non-hover) visibility: hidden entirely for an empty
            tile or the front face; on the stats face, only '-' shows."""
            ov = overlays[idx]
            slot = slots[idx]
            if slot is None:
                ov["frame"].place_forget()
                return
            if face_state[idx] == "stats":
                ov["o"].pack_forget()
                ov["x"].pack_forget()
                ov["frame"].place(relx=0.5, rely=1.0, anchor="s", y=-8)
            else:
                ov["frame"].place_forget()

        def _overlay_hover_show(idx):
            if slots[idx] is None:
                return
            ov = overlays[idx]
            for b in (ov["o"], ov["m"], ov["x"]):
                b.pack_forget()
            ov["o"].pack(side="left", padx=5)
            ov["m"].pack(side="left", padx=5)
            ov["x"].pack(side="left", padx=5)
            ov["frame"].place(relx=0.5, rely=1.0, anchor="s", y=-8)

        def _bind_tile_hover(tile, idx):
            def _show(_e=None):
                _overlay_hover_show(idx)

            def _maybe_hide():
                if not _pointer_inside(tile):
                    _overlay_resting(idx)

            def _hide(_e=None):
                tile.after(60, _maybe_hide)

            tile.bind("<Enter>", _show)
            tile.bind("<Leave>", _hide)

        for i in range(9):
            _bind_tile_hover(tiles[i], i)

        def _render_tile(idx):
            tile = tiles[idx]
            overlay_frame = overlays[idx]["frame"]
            for w in tile.winfo_children():
                if w is not overlay_frame:
                    w.destroy()
            # Bindings/drop-registration are on the tile frame itself, which
            # survives across re-renders (only its children get destroyed
            # above) — clear them each time so a loaded slot can't still
            # accept a click/drop meant for the empty state.
            tile.unbind("<Button-1>")
            if self._dnd_ready:
                try:
                    tile.drop_target_unregister()
                except Exception:
                    pass
            slot = slots[idx]

            if slot is None:
                plus = mk_label(tile, "+", size=36, color=MUTED)
                plus.place(relx=0.5, rely=0.5, anchor="center")

                def _pick(_e=None, i=idx):
                    path = filedialog.askopenfilename(
                        title="Choose background sound",
                        filetypes=[("Audio files", "*.mp3 *.wav *.ogg *.flac"), ("All files", "*.*")],
                    )
                    if path:
                        _assign_file(i, path)

                tile.bind("<Button-1>", _pick)
                plus.bind("<Button-1>", _pick)
                _register_drop(tile, idx)
                _register_drop(plus, idx)
                _overlay_resting(idx)
                return

            if face_state[idx] == "stats":
                total_h = slot.get("total_seconds", 0.0) / 3600
                plays = slot.get("play_count", 0)
                mk_split_label(tile, [(f"{total_h:.1f}h", True), (" played", False)],
                                size=11, color=MUTED, bg=CARD).place(
                    relx=0.5, rely=0.4, anchor="center")
                mk_label(tile, f"{plays}x listened", size=11, color=MUTED).place(
                    relx=0.5, rely=0.56, anchor="center")
            else:
                is_playing = amb_state["playing_idx"] == idx
                play_btn = ctk.CTkButton(
                    tile, text=("⏹" if is_playing else "▶"),
                    width=56, height=56, corner_radius=0,
                    fg_color="transparent", hover_color=PANEL, text_color=DARK,
                    border_width=1, border_color=DARK2,
                    font=ctk.CTkFont(size=18),
                    command=lambda i=idx: _toggle_slot_play(i),
                )
                play_btn.place(relx=0.5, rely=0.38, anchor="center")
                mk_label(tile, _slot_display_name(slot), size=11, color=MUTED).place(
                    relx=0.5, rely=0.68, anchor="center")

            overlay_frame.lift()
            _overlay_resting(idx)

        _refresh_rows_visibility()
        for i in range(9):
            _render_tile(i)

        return view

    # ── Skill Log tab ─────────────────────────────────────────────────────────
    def _build_skilllog_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._skilllog_view = view
        return view

    def _refresh_skilllog(self):
        if not hasattr(self, "_skilllog_view"):
            return
        for w in self._skilllog_view.winfo_children():
            w.destroy()

        rows = get_skill_log()
        active_skills = {name for name, _ in get_user_skills()}

        ROW_H    = 24
        HDR_H    = 22
        TW       = 320   # fixed table width
        COL_NAME = 160
        COL_SES  = 70
        COL_DAT  = 90
        total_h  = HDR_H + 1 + ROW_H * len(rows) + 4

        cv = tk.Canvas(self._skilllog_view, bg=BG, highlightthickness=0,
                       width=TW, height=total_h)
        cv.place(relx=0.5, rely=0.0, anchor="n", y=28)

        x0 = 0
        x1 = COL_NAME
        x2 = COL_NAME + COL_SES
        x3 = TW

        # Header
        cv.create_text(x0, HDR_H // 2, text="Skill",
                       anchor="w", fill=DIM, font=("Helvetica", 10))
        cv.create_text(x2, HDR_H // 2, text="n",
                       anchor="e", fill=DIM, font=("Helvetica", 10))
        cv.create_text(x3, HDR_H // 2, text="Last used",
                       anchor="e", fill=DIM, font=("Helvetica", 10))
        cv.create_line(x0, HDR_H, x3, HDR_H, fill=BORDER, width=1)

        y = HDR_H + 1
        for skill, cnt, last_date in rows:
            is_active = skill in active_skills
            cy = y + ROW_H // 2

            name_col = TEXT if is_active else MUTED
            tid = cv.create_text(x0, cy, text=skill, anchor="w",
                                 fill=name_col, font=("Helvetica", 13))
            if not is_active:
                bb = cv.bbox(tid)
                if bb:
                    cv.create_oval(bb[2] + 5, cy - 2, bb[2] + 10, cy + 3,
                                   fill=DIM, outline="")

            cv.create_text(x2, cy, text=str(cnt),
                           anchor="e", fill=MUTED, font=("Helvetica", 13))

            if last_date:
                try:
                    d = datetime.strptime(last_date, "%Y-%m-%d")
                    date_str = d.strftime("%d.%m.%y")
                except Exception:
                    date_str = last_date
            else:
                date_str = "—"
            cv.create_text(x3, cy, text=date_str,
                           anchor="e", fill=DIM, font=("Helvetica", 13))

            y += ROW_H

        cv.configure(height=y + 4)

        if not rows:
            cv.create_text(TW // 2, 60, text="No skill data yet.",
                           anchor="center", fill=MUTED, font=("Helvetica", 13))

    # ── Today tab ─────────────────────────────────────────────────────────────
    def _build_today_view(self) -> ctk.CTkFrame:
        self._today_offset = 0
        self._today_unit = "D"
        view = ctk.CTkFrame(self.content, fg_color=BG)
        self._today_scroll = ctk.CTkScrollableFrame(
            view, fg_color=BG,
            scrollbar_button_color=BG,
            scrollbar_button_hover_color=BG,
        )
        self._today_scroll.pack(fill="both", expand=True)
        return view

    def _refresh_today(self):
        if not hasattr(self, "_today_scroll"):
            return
        if not hasattr(self, "_today_offset"):
            self._today_offset = 0
        if not hasattr(self, "_today_unit"):
            self._today_unit = "D"
        for w in self._today_scroll.winfo_children():
            w.destroy()
        sc = self._today_scroll
        unit = self._today_unit

        if unit == "D":
            target_date = study_date() + timedelta(days=self._today_offset)
            if target_date > study_date():
                self._today_offset = 0
                target_date = study_date()
            start_date = end_date = target_date
        else:
            start_date, end_date = get_period_bounds(unit, self._today_offset)
            if start_date > study_date():
                self._today_offset = 0
                start_date, end_date = get_period_bounds(unit, 0)
            target_date = start_date

        is_current = (self._today_offset == 0)

        # ── Navigation row ────────────────────────────────────────────────────
        nav = ctk.CTkFrame(sc, fg_color="transparent")
        nav.pack(fill="x", padx=16, pady=(12, 0))
        nav.columnconfigure(0, weight=0)
        nav.columnconfigure(1, weight=1)
        nav.columnconfigure(2, weight=0)

        def _go_prev():
            self._today_offset -= 1
            self._refresh_today()

        def _go_next():
            if self._today_offset < 0:
                self._today_offset += 1
                self._refresh_today()

        ctk.CTkButton(
            nav, text="‹", width=28, height=28, corner_radius=8,
            fg_color="transparent", hover_color=CARD, border_width=0,
            text_color=MUTED, font=ctk.CTkFont(size=18),
            command=_go_prev,
        ).grid(row=0, column=0, sticky="w")

        if unit == "D":
            nav_label = "today" if is_current else target_date.strftime("%d-%m-%y")
        elif unit == "W":
            nav_label = ("this week" if is_current else
                         f"{start_date.strftime('%d-%m')} – {end_date.strftime('%d-%m-%y')}")
        elif unit == "M":
            nav_label = "this month" if is_current else start_date.strftime("%B %Y")
        else:
            nav_label = "this year" if is_current else start_date.strftime("%Y")

        date_lbl = mk_label(nav, nav_label, size=12, color=MUTED)
        date_lbl.grid(row=0, column=1)

        if unit == "D":
            def _start_date_edit(_event=None):
                date_lbl.grid_remove()
                entry = ctk.CTkEntry(
                    nav, width=90, height=26, corner_radius=8,
                    fg_color=CARD, border_color=BORDER, text_color=TEXT,
                    font=ctk.CTkFont(size=12), justify="center",
                )
                entry.grid(row=0, column=1)
                entry.insert(0, target_date.strftime("%d-%m-%y"))
                entry.focus_set()
                def _deselect():
                    try:
                        entry._entry.selection_clear()
                        entry._entry.icursor("end")
                    except Exception:
                        pass
                entry.after(50, _deselect)

                def _confirm(_event=None):
                    val = entry.get().strip()
                    try:
                        from datetime import datetime as _dt
                        picked = _dt.strptime(val, "%d-%m-%y").date()
                        if picked > study_date():
                            raise ValueError("future")
                        self._today_offset = (picked - study_date()).days
                        self._refresh_today()
                    except ValueError:
                        entry.configure(border_color=DANGER)
                        entry.after(600, lambda: entry.configure(border_color=BORDER))

                def _cancel(_event=None):
                    self._refresh_today()

                entry.bind("<Return>", _confirm)
                entry.bind("<Escape>", _cancel)

            date_lbl.bind("<Button-1>", _start_date_edit)
            date_lbl.bind("<Enter>", lambda _: date_lbl.configure(text_color=DARK))
            date_lbl.bind("<Leave>", lambda _: date_lbl.configure(text_color=MUTED))

        next_btn = ctk.CTkButton(
            nav, text="›", width=28, height=28, corner_radius=8,
            fg_color="transparent", hover_color=CARD, border_width=0,
            text_color=MUTED, font=ctk.CTkFont(size=18),
            command=_go_next,
        )
        next_btn.grid(row=0, column=2, sticky="e")
        if is_current:
            next_btn.configure(state="disabled", text_color=BORDER)

        if unit == "D":
            d = get_today_stats(target_date)
            self._refresh_today_day(sc, d, d["streak"], target_date)
        else:
            d = get_period_stats(unit, start_date, end_date)
            self._refresh_today_period(sc, unit, d, start_date, end_date)

        # ── D/W/M/Y unit selector (bottom) ───────────────────────────────────
        self._build_today_unit_selector(sc)

    def _build_today_unit_selector(self, sc):
        row = ctk.CTkFrame(sc, fg_color="transparent")
        row.pack(pady=(4, 20))
        for label in ("D", "W", "M", "Y"):
            active = (self._today_unit == label)
            ctk.CTkButton(
                row, text=label, width=36, height=28, corner_radius=0,
                fg_color="transparent", hover_color=CARD,
                border_width=1, border_color=(DARK if active else BORDER),
                text_color=(DARK if active else MUTED),
                font=ctk.CTkFont(size=12),
                command=lambda k=label: self._set_today_unit(k),
            ).pack(side="left", padx=2)

    def _set_today_unit(self, unit):
        if unit != self._today_unit:
            self._today_unit = unit
            self._today_offset = 0
            self._refresh_today()

    def _refresh_today_day(self, sc, d, streak, target_date):
        # ── Hero card ─────────────────────────────────────────────────────────
        hero = mk_card(sc)
        hero.pack(fill="x", padx=16, pady=(8, 8))
        inner = ctk.CTkFrame(hero, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=18)
        inner.columnconfigure(0, weight=1)
        inner.columnconfigure(1, weight=0)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.grid(row=0, column=0, sticky="ew")
        total_h = d["total_min"] / 60
        mk_label(left, f"{total_h:.1f}h", size=42, weight="bold",
                 color=num_color(DARK, PANEL)).pack(anchor="w")
        rank_detail = None
        if d["best_day_min"] > 0:
            BAR_H   = 4
            DOT_R   = 5
            BAR_YC  = DOT_R + 2               # = 7, bar vertical center in 14px canvas
            breakdown = d.get("skill_breakdown") or {}
            total_today = d["total_min"]
            best_min    = d["best_day_min"]
            fill_ratio  = min(total_today / best_min, 1.0)
            CR = BAR_H // 2

            bar_host = ctk.CTkFrame(left, fg_color="transparent", height=DOT_R * 2 + 4)
            bar_host.pack(fill="x", pady=(8, 4))
            bar_host.pack_propagate(False)
            bar_cv = tk.Canvas(bar_host, bg=PANEL, highlightthickness=0, bd=0)
            bar_cv.place(relx=0, rely=0, relwidth=1, relheight=1)

            skills_sorted = sorted(breakdown.items(), key=lambda x: -x[1])

            def _cap(cv, cx, yc, r, fill):
                cv.create_oval(cx - r, yc - r, cx + r, yc + r, fill=fill, outline="")

            def _draw_hero_bar(event=None, cv=bar_cv, sr=skills_sorted,
                               tot=total_today, fr=fill_ratio, h=BAR_H, dr=DOT_R, cr=CR,
                               yc=BAR_YC):
                cv.delete("all")
                W = cv.winfo_width()
                if W < 2:
                    return
                y0, y1   = yc - h // 2, yc + h // 2
                filled_w = int(W * fr)

                # rounded track
                cv.create_rectangle(cr, y0, W - cr, y1, fill=CARD, outline="")
                _cap(cv, cr,     yc, cr, CARD)
                _cap(cv, W - cr, yc, cr, CARD)

                # skill segments
                segments = []
                x = 0
                for sk, mins in sr:
                    if mins <= 0 or tot <= 0:
                        continue
                    seg_w  = max(1, int(filled_w * mins / tot))
                    x1_seg = min(x + seg_w, filled_w)
                    col    = _skill_color(sk)
                    cv.create_rectangle(x, y0, x1_seg, y1, fill=col, outline="")
                    segments.append((sk, mins, x, x1_seg))
                    x = x1_seg
                    if x >= filled_w:
                        break
                if segments and x < filled_w:
                    cv.create_rectangle(x, y0, filled_w, y1,
                                        fill=_skill_color(segments[-1][0]), outline="")

                # left rounded cap on fill
                if segments:
                    _cap(cv, 0, yc, cr, _skill_color(segments[0][0]))

                # fill dot
                if filled_w > 0:
                    dx = max(dr, min(filled_w, W - dr))
                    _cap(cv, dx, yc, dr, DARK)

                # record dot at right end of track
                _cap(cv, W - dr, yc, dr, MUTED)

                _rec_txt = f"record {best_min/60:.1f}h  ({total_today/best_min*100:.2f}%)"

                def _on_move(e, segs=segments, ftot=tot, rec=_rec_txt, wr=W, ddr=dr):
                    if abs(e.x - (wr - ddr)) <= ddr + 4:
                        skill_lbl.configure(text=rec, text_color=num_color(DIM, PANEL))
                        return
                    hit = next(((sk, m) for sk, m, xa, xb in segs if xa <= e.x <= xb), None)
                    if hit:
                        skill_lbl.configure(text=hit[0], text_color=DIM)
                    else:
                        skill_lbl.configure(text="")

                cv.bind("<Motion>", _on_move)
                cv.bind("<Leave>", lambda e: skill_lbl.configure(text=""))

            _hero_bar_pending = [None]
            def _hero_bar_debounced(event=None, cv=bar_cv, _pend=_hero_bar_pending):
                if _pend[0]:
                    cv.after_cancel(_pend[0])
                _pend[0] = cv.after(60, _draw_hero_bar)
            bar_cv.bind("<Configure>", _hero_bar_debounced)
            bar_cv.after(60, _draw_hero_bar)

            bottom_row = ctk.CTkFrame(inner, fg_color="transparent")
            bottom_row.grid(row=1, column=0, columnspan=2, sticky="ew")
            skill_lbl = mk_label(bottom_row, "", size=10, color=DIM)
            skill_lbl.pack(side="left")
            rank_detail = mk_label(bottom_row, "", size=10, color=DIM)
            rank_detail.pack(side="right")

        if not hide_numbers() and d["percentile"] is not None:
            top_pct = max(0.01, 100 - d["percentile"])
            right = ctk.CTkFrame(inner, fg_color="transparent")
            right.grid(row=0, column=1, sticky="ne", padx=(16, 0))
            mk_split_label(right, [("top ", False), (f"{top_pct:.2f}%", True)],
                            size=20, weight="bold", color="#4ade80", bg=PANEL).pack(anchor="e")
            if d.get("day_rank") is not None:
                rank_lbl = mk_label(right, f"#{d['day_rank']}", size=11, color=DIM)
                rank_lbl.pack(anchor="e", pady=(2, 0))
                if rank_detail is not None:
                    _dr, _td = d["day_rank"], d.get("total_days", "?")
                    def _show(_e, lbl=rank_detail, dr=_dr, td=_td):
                        lbl.configure(text=f"top {dr} of {td} days")
                    def _hide(_e, lbl=rank_detail):
                        lbl.configure(text="")
                    for _w in (rank_lbl, getattr(rank_lbl, "_label", None)):
                        if _w:
                            _w.bind("<Enter>", _show)
                            _w.bind("<Leave>", _hide)

        # ── Streak + Sessions row ─────────────────────────────────────────────
        # Pure counts, no h/%, but still "number go up" stat tiles — hidden
        # entirely (not just color-hidden) when numbers are off.
        if not hide_numbers():
            row2 = ctk.CTkFrame(sc, fg_color="transparent")
            row2.pack(fill="x", padx=16, pady=(0, 8))
            row2.columnconfigure(0, weight=1, uniform="stat")
            row2.columnconfigure(1, weight=1, uniform="stat")
            row2.columnconfigure(2, weight=1, uniform="stat")

            # Streak card
            s_card = mk_card(row2)
            s_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
            s_in = ctk.CTkFrame(s_card, fg_color="transparent")
            s_in.pack(expand=True, fill="both", padx=10, pady=18)
            _s_row = ctk.CTkFrame(s_in, fg_color="transparent")
            _s_row.pack()
            _flame_path2 = os.path.join(os.path.dirname(__file__), "images", "flame.png")
            if os.path.exists(_flame_path2):
                try:
                    _fi2 = Image.open(_flame_path2).resize((28, 28), Image.Resampling.LANCZOS)
                    _flame_img2 = ctk.CTkImage(_fi2, size=(28, 28))
                    ctk.CTkLabel(_s_row, image=_flame_img2, text="").pack(side="left", padx=(0, 6))
                except Exception:
                    mk_label(_s_row, "🔥", size=28).pack(side="left", padx=(0, 4))
            else:
                mk_label(_s_row, "🔥", size=28).pack(side="left", padx=(0, 4))
            mk_label(_s_row, str(streak), size=28, weight="bold", color=DARK).pack(side="left")
            mk_label(s_in, "days in row", size=11, color=MUTED).pack(pady=(4, 0))

            # Days unbeaten card
            ub = d.get("days_unbeaten", 0)
            ub_card = mk_card(row2)
            ub_card.grid(row=0, column=1, sticky="nsew", padx=(5, 5))
            ub_in = ctk.CTkFrame(ub_card, fg_color="transparent")
            ub_in.pack(expand=True, fill="both", padx=10, pady=18)
            mk_label(ub_in, str(ub) if ub else "—", size=28, weight="bold", color=DARK).pack()
            if ub:
                mk_label(ub_in, "days unbeaten", size=11, color=MUTED).pack(pady=(4, 0))

            # Sessions card
            ss_card = mk_card(row2)
            ss_card.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
            ss_in = ctk.CTkFrame(ss_card, fg_color="transparent")
            ss_in.pack(expand=True, fill="both", padx=10, pady=18)
            mk_label(ss_in, str(d["sessions"]), size=28, weight="bold", color=DARK).pack()
            mk_label(ss_in, "sessions", size=11, color=MUTED).pack(pady=(4, 0))

        # ── Timeline canvas ───────────────────────────────────────────────────
        tl_card = mk_card(sc)
        tl_card.pack(fill="x", padx=16, pady=(0, 8))

        # Header row: title + toggle button (configured after _toggle_full is defined)
        tl_hdr = ctk.CTkFrame(tl_card, fg_color="transparent")
        tl_hdr.pack(fill="x", padx=16, pady=(14, 6))
        mk_label(tl_hdr, "TIMELINE", size=10, color=MUTED).pack(side="left")
        toggle_btn = ctk.CTkButton(
            tl_hdr, text="○", width=22, height=18, corner_radius=9,
            fg_color="transparent", hover_color=CARD, border_width=0,
            text_color=MUTED, font=ctk.CTkFont(size=11),
        )
        toggle_btn.pack(side="left", padx=(6, 0))

        # Main timeline: 8:00 → 1:00 (next day = 25h)
        TL_START, TL_END = 8 * 60, 25 * 60
        TL_WIDTH = TL_END - TL_START
        _tl_end_h = load_settings().get("day_end_hour", 3)

        tl_canvas = tk.Canvas(tl_card, height=80, bg=PANEL, highlightthickness=0)
        tl_canvas.pack(fill="x", padx=16, pady=(0, 12))

        snapshot = d["timeline"]
        next_overflow = d.get("timeline_next_overflow", [])
        blocks: list = []

        def _draw_tl(event=None):
            tl_canvas.delete("all")
            blocks.clear()
            W = tl_canvas.winfo_width()
            if W < 4:
                return
            yc = 54
            tl_canvas.create_rectangle(0, yc - 4, W, yc + 4, fill=CARD, outline="")
            for label, t_min in [("8", 480), ("12", 720), ("16", 960), ("21", 1260), ("1", 1500)]:
                lx = int((t_min - TL_START) / TL_WIDTH * W)
                anchor = "nw" if t_min == TL_START else ("ne" if t_min == TL_END else "n")
                tl_canvas.create_text(lx, yc + 12, text=label, fill=DIM,
                                      font=("Helvetica", 9), anchor=anchor)
            for item in snapshot:
                t_str  = item.get("time") or ""
                dur    = item.get("duration") or 0
                sk     = item.get("skill") or ""
                pauses = item.get("pauses") or []
                if not t_str or not dur:
                    continue
                try:
                    p = t_str.split(":")
                    end_m = int(p[0]) * 60 + int(p[1])
                    if _tl_end_h and int(p[0]) < _tl_end_h:
                        end_m += 24 * 60
                    total_pause_min = sum(pa.get("dur", 0) for pa in pauses) / 60
                    start_m = end_m - dur - total_pause_min  # wall-clock start
                except Exception:
                    continue
                if start_m >= TL_END or end_m <= TL_START:
                    continue
                vis_s = max(start_m, TL_START)
                vis_e = min(end_m, TL_END)
                x0 = int((vis_s - TL_START) / TL_WIDTH * W)
                x1 = max(x0 + 4, int((vis_e - TL_START) / TL_WIDTH * W))
                tl_canvas.create_rectangle(x0, yc - 8, x1, yc + 8,
                                           fill=_skill_color(sk), outline="")
                # Overlay pause segments as a "gap" within the block
                for pa in pauses:
                    pa_s = start_m + pa["offset"] / 60
                    pa_e = pa_s + pa["dur"] / 60
                    vis_ps = max(pa_s, TL_START)
                    vis_pe = min(pa_e, TL_END)
                    if vis_ps < vis_pe:
                        px0 = int((vis_ps - TL_START) / TL_WIDTH * W)
                        px1 = max(px0 + 2, int((vis_pe - TL_START) / TL_WIDTH * W))
                        tl_canvas.create_rectangle(px0, yc - 8, px1, yc + 8,
                                                   fill=PANEL, outline=_skill_color(sk), width=1)
                blocks.append((x0, yc - 8, x1, yc + 8, dur, sk, start_m, end_m))

        def _tl_motion(e):
            tl_canvas.delete("tl_tip")
            hit = next(((dur, sk, s, em) for x0, y0, x1, y1, dur, sk, s, em in blocks
                        if x0 <= e.x <= x1 and y0 <= e.y <= y1), None)
            if hit:
                dur, sk, start_m, end_m = hit
                fmt = lambda m: f"{int(m) // 60 % 24:02d}:{int(m) % 60:02d}"
                line1 = f"{dur/60:.1f}h  {sk}" if sk else f"{dur/60:.1f}h"
                line2 = f"{fmt(start_m)} - {fmt(end_m)}"
                tip_x = min(max(e.x, 35), tl_canvas.winfo_width() - 35)
                tl_canvas.create_text(tip_x, 2, text=line1, fill=num_color(TEXT, PANEL),
                                      font=("Helvetica", 10), anchor="n", tags="tl_tip")
                tl_canvas.create_text(tip_x, 15, text=line2, fill=TEXT,
                                      font=("Helvetica", 10), anchor="n", tags="tl_tip")

        def _tl_leave(_e=None):
            tl_canvas.delete("tl_tip")

        _tl_pending = [None]
        def _draw_tl_debounced(event=None):
            if _tl_pending[0]:
                tl_canvas.after_cancel(_tl_pending[0])
            _tl_pending[0] = tl_canvas.after(80, _draw_tl)
        tl_canvas.bind("<Configure>", _draw_tl_debounced)
        tl_canvas.bind("<Motion>", _tl_motion)
        tl_canvas.bind("<Leave>", _tl_leave)
        tl_canvas.after(80, _draw_tl)

        # Full timeline (00:00–24:00), toggled by button
        full_frame = ctk.CTkFrame(tl_card, fg_color="transparent")
        full_blocks: list = []
        full_canvas = tk.Canvas(full_frame, height=80, bg=PANEL, highlightthickness=0)
        full_canvas.pack(fill="x", pady=(0, 6))

        def _draw_full(event=None):
            full_canvas.delete("all")
            full_blocks.clear()
            W = full_canvas.winfo_width()
            if W < 4:
                return
            DAY, yc = 24 * 60, 54
            end_h = load_settings().get("day_end_hour", 3)
            DAY_START_M = (end_h or 0) * 60
            full_canvas.create_rectangle(0, yc - 4, W, yc + 4, fill=CARD, outline="")
            # Axis labels starting from day_end_hour in 6-hour steps
            _label_offsets = [0, DAY // 4, DAY // 2, (DAY * 3) // 4, DAY]
            for i, offset in enumerate(_label_offsets):
                clock_h = (DAY_START_M + offset) // 60 % 24
                lx = int(offset / DAY * W)
                anchor = "nw" if i == 0 else ("ne" if i == len(_label_offsets) - 1 else "n")
                full_canvas.create_text(lx, yc + 12, text=str(clock_h), fill=DIM,
                                        font=("Helvetica", 9), anchor=anchor)

            def _place_block(end_m_raw, dur, sk, pauses=None, dimmed=False):
                total_pause_min = sum(pa.get("dur", 0) for pa in (pauses or [])) / 60
                wall_dur = dur + total_pause_min
                if DAY_START_M and end_m_raw < DAY_START_M:
                    end_m_shifted = end_m_raw + DAY
                else:
                    end_m_shifted = end_m_raw
                start_m_shifted = end_m_shifted - wall_dur
                vis_s = max(start_m_shifted - DAY_START_M, 0)
                vis_e = min(end_m_shifted - DAY_START_M, DAY)
                if vis_s >= DAY or vis_e <= 0:
                    return
                x0 = int(vis_s / DAY * W)
                x1 = max(x0 + 4, int(vis_e / DAY * W))
                color = _skill_color(sk)
                if dimmed:
                    full_canvas.create_rectangle(x0, yc - 8, x1, yc + 8,
                                                 fill=CARD, outline=color, width=1)
                else:
                    full_canvas.create_rectangle(x0, yc - 8, x1, yc + 8,
                                                 fill=color, outline="")
                    for pa in (pauses or []):
                        pa_s = start_m_shifted + pa["offset"] / 60
                        pa_e = pa_s + pa["dur"] / 60
                        vis_ps = max(pa_s - DAY_START_M, 0)
                        vis_pe = min(pa_e - DAY_START_M, DAY)
                        if vis_ps < vis_pe:
                            px0 = int(vis_ps / DAY * W)
                            px1 = max(px0 + 2, int(vis_pe / DAY * W))
                            full_canvas.create_rectangle(px0, yc - 8, px1, yc + 8,
                                                         fill=PANEL, outline=color, width=1)
                full_blocks.append((x0, yc - 8, x1, yc + 8, dur, sk,
                                    start_m_shifted, end_m_shifted))

            # Today's sessions
            for item in snapshot:
                t_str  = item.get("time") or ""
                dur    = item.get("duration") or 0
                sk     = item.get("skill") or ""
                pauses = item.get("pauses") or []
                if not t_str or not dur:
                    continue
                try:
                    p = t_str.split(":")
                    end_m_raw = int(p[0]) * 60 + int(p[1])
                except Exception:
                    continue
                _place_block(end_m_raw, dur, sk, pauses=pauses, dimmed=False)

            # Overflow: sessions that belong to tomorrow but started before the cutoff.
            # Draw only the pre-cutoff portion as a ghost block at the right edge.
            for item in next_overflow:
                t_str = item.get("time") or ""
                dur   = item.get("duration") or 0
                sk    = item.get("skill") or ""
                if not t_str or not dur:
                    continue
                try:
                    p = t_str.split(":")
                    end_m_raw = int(p[0]) * 60 + int(p[1])
                    end_m_shifted = end_m_raw + DAY
                    total_pause_min = sum(
                        pa.get("dur", 0) for pa in (item.get("pauses") or [])
                    ) / 60
                    start_m_shifted = end_m_shifted - dur - total_pause_min
                    vis_s = max(start_m_shifted - DAY_START_M, 0)
                    vis_e = min(end_m_shifted - DAY_START_M, DAY)
                    if vis_s >= DAY or vis_e <= 0:
                        continue
                    x0 = int(vis_s / DAY * W)
                    x1 = max(x0 + 4, int(vis_e / DAY * W))
                    color = _skill_color(sk)
                    full_canvas.create_rectangle(x0, yc - 8, x1, yc + 8,
                                                 fill=CARD, outline=color, width=1)
                    full_blocks.append((x0, yc - 8, x1, yc + 8, dur, sk,
                                        start_m_shifted, end_m_shifted))
                except Exception:
                    continue

        def _full_motion(e):
            full_canvas.delete("tl_tip")
            hit = next(((dur, sk, s, em) for x0, y0, x1, y1, dur, sk, s, em in full_blocks
                        if x0 <= e.x <= x1 and y0 <= e.y <= y1), None)
            if hit:
                dur, sk, start_m, end_m = hit
                fmt = lambda m: f"{int(m) // 60 % 24:02d}:{int(m) % 60:02d}"
                line1 = f"{dur/60:.1f}h  {sk}" if sk else f"{dur/60:.1f}h"
                line2 = f"{fmt(start_m)} - {fmt(end_m)}"
                tip_x = min(max(e.x, 35), full_canvas.winfo_width() - 35)
                full_canvas.create_text(tip_x, 2, text=line1, fill=num_color(TEXT, PANEL),
                                        font=("Helvetica", 10), anchor="n", tags="tl_tip")
                full_canvas.create_text(tip_x, 15, text=line2, fill=TEXT,
                                        font=("Helvetica", 10), anchor="n", tags="tl_tip")

        def _full_leave(_e=None):
            full_canvas.delete("tl_tip")

        _full_pending = [None]
        def _draw_full_debounced(event=None):
            if _full_pending[0]:
                full_canvas.after_cancel(_full_pending[0])
            _full_pending[0] = full_canvas.after(80, _draw_full)
        full_canvas.bind("<Configure>", _draw_full_debounced)
        full_canvas.bind("<Motion>", _full_motion)
        full_canvas.bind("<Leave>", _full_leave)

        _full_shown = [False]

        def _toggle_full():
            if _full_shown[0]:
                full_frame.pack_forget()
                _full_shown[0] = False
            else:
                full_frame.pack(fill="x", padx=16, pady=(0, 14))
                _full_shown[0] = True
                full_canvas.after(50, _draw_full)

        toggle_btn.configure(command=_toggle_full)

        # ── Skill pills ───────────────────────────────────────────────────────
        if d["skill_breakdown"]:
            sk_card = mk_card(sc)
            sk_card.pack(fill="x", padx=16, pady=(0, 8))
            sec_title(sk_card, "Skills")
            pills = ctk.CTkFrame(sk_card, fg_color="transparent")
            if hide_numbers():
                pills.pack(padx=14, pady=(0, 14))
            else:
                pills.pack(fill="x", padx=14, pady=(0, 14))
            for sk, mins in sorted(d["skill_breakdown"].items(), key=lambda x: -x[1]):
                pill = ctk.CTkFrame(pills, fg_color=CARD, corner_radius=12)
                pill.pack(side="left", padx=(0, 6), pady=2)
                if hide_numbers():
                    mk_label(pill, sk, size=12, weight="bold",
                             color=_skill_color(sk)).pack(padx=10, pady=5)
                else:
                    mk_split_label(pill, [(f"{sk}  ", False), (f"{mins/60:.1f}h", True)],
                                    size=12, weight="bold", color=_skill_color(sk),
                                    bg=CARD).pack(padx=10, pady=5)

        # ── Daily average + percentile ruler ─────────────────────────────────
        avg_card = mk_card(sc)
        avg_card.pack(fill="x", padx=16, pady=(0, 16))

        avg_hdr = ctk.CTkFrame(avg_card, fg_color="transparent")
        avg_hdr.pack(fill="x", padx=16, pady=(14, 6))
        mk_label(avg_hdr, "DAILY AVERAGE", size=10, color=MUTED).pack(side="left")

        body = ctk.CTkFrame(avg_card, fg_color="transparent")
        body.pack(fill="x", padx=18, pady=(0, 8))

        thresholds = d.get("thresholds", {})
        avg_min = d["avg_min"]
        if thresholds:
            thr_items = list(thresholds.items())   # 50,20,10,5,2,1
            total_min = d["total_min"]
            scale_max = max(thr_items[-1][1], total_min, avg_min) * 1.08

            RULER_H = 62
            ruler_canvas = tk.Canvas(
                body, height=RULER_H, bg=PANEL, highlightthickness=0
            )
            ruler_canvas.pack(fill="x", pady=(4, 2))

            _tick_zones: list = []   # [(x, need_min, top_pct), ...]
            _avg_zone:   list = []   # [(x, avg_min)]

            def _draw_ruler(event=None):
                ruler_canvas.delete("all")
                _tick_zones.clear()
                _avg_zone.clear()
                W = ruler_canvas.winfo_width()
                if W < 4:
                    return
                LINE_Y = 38
                PAD_L, PAD_R = 12, 12
                rule_w = W - PAD_L - PAD_R

                def _x(minutes):
                    return PAD_L + rule_w * min(minutes / scale_max, 1.0)

                # baseline
                ruler_canvas.create_line(
                    PAD_L, LINE_Y, W - PAD_R, LINE_Y,
                    fill=BORDER, width=1,
                )

                # filled portion to today
                today_x = _x(total_min)
                ruler_canvas.create_line(
                    PAD_L, LINE_Y, today_x, LINE_Y,
                    fill=DARK, width=3,
                )

                # threshold ticks
                for top_pct, need_min in thr_items:
                    tx = _x(need_min)
                    achieved = total_min >= need_min
                    if achieved:
                        # blend BORDER 30% toward DIM — slightly more visible than bare BORDER
                        def _blend(c1, c2, t):
                            r1,g1,b1 = int(c1[1:3],16),int(c1[3:5],16),int(c1[5:7],16)
                            r2,g2,b2 = int(c2[1:3],16),int(c2[3:5],16),int(c2[5:7],16)
                            return f"#{int(r1*(1-t)+r2*t):02x}{int(g1*(1-t)+g2*t):02x}{int(b1*(1-t)+b2*t):02x}"
                        tick_color = _blend(BORDER, DIM, 0.3)
                    else:
                        tick_color = DIM
                    ruler_canvas.create_line(
                        tx, LINE_Y - 6, tx, LINE_Y + 6,
                        fill=tick_color, width=1,
                    )
                    ruler_canvas.create_text(
                        tx, LINE_Y + 14, text=f"{top_pct}%",
                        fill=num_color(tick_color, PANEL), font=("Helvetica", 9),
                        anchor="center",
                    )
                    _tick_zones.append((tx, need_min, top_pct))

                # daily avg dot (drawn first so today dot renders on top)
                if avg_min > 0:
                    ax = _x(avg_min)
                    ruler_canvas.create_oval(
                        ax - 5, LINE_Y - 5, ax + 5, LINE_Y + 5,
                        fill=DARK, outline=PANEL, width=2,
                    )
                    _avg_zone.append((ax, avg_min))

                # today dot (no static label)
                ruler_canvas.create_oval(
                    today_x - 5, LINE_Y - 5, today_x + 5, LINE_Y + 5,
                    fill=DARK, outline=PANEL, width=2,
                )

            OVERLAP_PX = 12  # px threshold to consider dots overlapping

            def _ruler_motion(e):
                ruler_canvas.delete("ruler_tip")
                RADIUS = 18
                W = ruler_canvas.winfo_width()

                today_x_now = None
                avg_x_now   = _avg_zone[0][0] if _avg_zone else None

                # recompute today_x from current canvas width
                rule_w_now = W - 24
                if scale_max > 0:
                    today_x_now = 12 + rule_w_now * min(total_min / scale_max, 1.0)

                # today dot hover
                if today_x_now is not None and abs(e.x - today_x_now) <= RADIUS:
                    tip_x = min(max(today_x_now, 24), W - 24)
                    ruler_canvas.create_text(
                        tip_x, 8, text=f"{total_min / 60:.1f}h",
                        fill=num_color(DARK, PANEL), font=("Helvetica", 10),
                        anchor="center", tags="ruler_tip",
                    )
                    if d.get("percentile") is not None:
                        top_pct = max(0.01, 100 - d["percentile"])
                        ruler_canvas.create_text(
                            tip_x, 21, text=f"{top_pct:.2f}%",
                            fill=num_color(DIM, PANEL), font=("Helvetica", 8),
                            anchor="center", tags="ruler_tip",
                        )
                    return

                # avg dot hover — only if not overlapping with today
                if avg_x_now is not None and abs(e.x - avg_x_now) <= RADIUS:
                    overlapping = (today_x_now is not None and
                                   abs(today_x_now - avg_x_now) < OVERLAP_PX)
                    if not overlapping:
                        tip = f"{avg_min / 60:.1f}h ⌀"
                        tip_x = min(max(avg_x_now, 30), W - 30)
                        ruler_canvas.create_text(
                            tip_x, 6, text=tip,
                            fill=num_color(DARK, PANEL), font=("Helvetica", 10),
                            anchor="center", tags="ruler_tip",
                        )
                        return

                # threshold ticks
                for tx, need_min, top_pct in _tick_zones:
                    if abs(e.x - tx) <= RADIUS:
                        if total_min >= need_min:
                            tip = f"{need_min / 60:.1f}h"
                        else:
                            gap_h = (need_min - total_min) / 60
                            tip = f"+{gap_h:.1f}h"
                        tip_x = min(max(tx, 24), W - 24)
                        ruler_canvas.create_text(
                            tip_x, 6, text=tip,
                            fill=num_color(DARK, PANEL), font=("Helvetica", 10),
                            anchor="center", tags="ruler_tip",
                        )
                        break

            def _ruler_leave(_e=None):
                ruler_canvas.delete("ruler_tip")

            _ruler_pending = [None]
            def _draw_ruler_debounced(event=None):
                if _ruler_pending[0]:
                    ruler_canvas.after_cancel(_ruler_pending[0])
                _ruler_pending[0] = ruler_canvas.after(80, _draw_ruler)
            ruler_canvas.bind("<Configure>", _draw_ruler_debounced)
            ruler_canvas.bind("<Motion>", _ruler_motion)
            ruler_canvas.bind("<Leave>", _ruler_leave)
            ruler_canvas.after(80, _draw_ruler)

    # ── Today tab: Week/Month/Year period view ─────────────────────────────────
    def _refresh_today_period(self, sc, unit, d, start_date, end_date):
        UNIT_NOUN = {"W": "week", "M": "month", "Y": "year"}[unit]

        # ── Hero card ─────────────────────────────────────────────────────────
        hero = mk_card(sc)
        hero.pack(fill="x", padx=16, pady=(8, 8))
        inner = ctk.CTkFrame(hero, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=18)
        inner.columnconfigure(0, weight=1)
        inner.columnconfigure(1, weight=0)

        left = ctk.CTkFrame(inner, fg_color="transparent")
        left.grid(row=0, column=0, sticky="ew")
        total_h = d["total_min"] / 60
        mk_label(left, f"{total_h:.1f}h", size=42, weight="bold",
                 color=num_color(DARK, PANEL)).pack(anchor="w")
        rank_detail = None
        if d["best_period_min"] > 0:
            BAR_H, DOT_R = 4, 5
            BAR_YC = DOT_R + 2
            breakdown = d.get("skill_breakdown") or {}
            total_period = d["total_min"]
            best_min = d["best_period_min"]
            fill_ratio = min(total_period / best_min, 1.0) if best_min else 0
            CR = BAR_H // 2

            bar_host = ctk.CTkFrame(left, fg_color="transparent", height=DOT_R * 2 + 4)
            bar_host.pack(fill="x", pady=(8, 4))
            bar_host.pack_propagate(False)
            bar_cv = tk.Canvas(bar_host, bg=PANEL, highlightthickness=0, bd=0)
            bar_cv.place(relx=0, rely=0, relwidth=1, relheight=1)

            skills_sorted = sorted(breakdown.items(), key=lambda x: -x[1])

            def _cap(cv, cx, yc, r, fill):
                cv.create_oval(cx - r, yc - r, cx + r, yc + r, fill=fill, outline="")

            def _draw_hero_bar(event=None, cv=bar_cv, sr=skills_sorted,
                               tot=total_period, fr=fill_ratio, h=BAR_H, dr=DOT_R, cr=CR,
                               yc=BAR_YC):
                cv.delete("all")
                W = cv.winfo_width()
                if W < 2:
                    return
                y0, y1 = yc - h // 2, yc + h // 2
                filled_w = int(W * fr)

                cv.create_rectangle(cr, y0, W - cr, y1, fill=CARD, outline="")
                _cap(cv, cr, yc, cr, CARD)
                _cap(cv, W - cr, yc, cr, CARD)

                segments = []
                x = 0
                for sk, mins in sr:
                    if mins <= 0 or tot <= 0:
                        continue
                    seg_w = max(1, int(filled_w * mins / tot))
                    x1_seg = min(x + seg_w, filled_w)
                    col = _skill_color(sk)
                    cv.create_rectangle(x, y0, x1_seg, y1, fill=col, outline="")
                    segments.append((sk, mins, x, x1_seg))
                    x = x1_seg
                    if x >= filled_w:
                        break
                if segments and x < filled_w:
                    cv.create_rectangle(x, y0, filled_w, y1,
                                        fill=_skill_color(segments[-1][0]), outline="")
                if segments:
                    _cap(cv, 0, yc, cr, _skill_color(segments[0][0]))
                if filled_w > 0:
                    dx = max(dr, min(filled_w, W - dr))
                    _cap(cv, dx, yc, dr, DARK)
                _cap(cv, W - dr, yc, dr, MUTED)

                _rec_txt = f"record {best_min/60:.1f}h  ({total_period/best_min*100:.2f}%)" if best_min else ""

                def _on_move(e, segs=segments, ftot=tot, rec=_rec_txt, wr=W, ddr=dr):
                    if abs(e.x - (wr - ddr)) <= ddr + 4:
                        skill_lbl.configure(text=rec, text_color=num_color(DIM, PANEL))
                        return
                    hit = next(((sk, m) for sk, m, xa, xb in segs if xa <= e.x <= xb), None)
                    if hit:
                        skill_lbl.configure(text=hit[0], text_color=DIM)
                    else:
                        skill_lbl.configure(text="")

                cv.bind("<Motion>", _on_move)
                cv.bind("<Leave>", lambda e: skill_lbl.configure(text=""))

            _hero_bar_pending = [None]
            def _hero_bar_debounced(event=None, cv=bar_cv, _pend=_hero_bar_pending):
                if _pend[0]:
                    cv.after_cancel(_pend[0])
                _pend[0] = cv.after(60, _draw_hero_bar)
            bar_cv.bind("<Configure>", _hero_bar_debounced)
            bar_cv.after(60, _draw_hero_bar)

            bottom_row = ctk.CTkFrame(inner, fg_color="transparent")
            bottom_row.grid(row=1, column=0, columnspan=2, sticky="ew")
            skill_lbl = mk_label(bottom_row, "", size=10, color=DIM)
            skill_lbl.pack(side="left")
            rank_detail = mk_label(bottom_row, "", size=10, color=DIM)
            rank_detail.pack(side="right")

        if not hide_numbers() and d["percentile"] is not None:
            top_pct = max(0.01, 100 - d["percentile"])
            right = ctk.CTkFrame(inner, fg_color="transparent")
            right.grid(row=0, column=1, sticky="ne", padx=(16, 0))
            mk_split_label(right, [("top ", False), (f"{top_pct:.2f}%", True)],
                            size=20, weight="bold", color="#4ade80", bg=PANEL).pack(anchor="e")
            if d.get("period_rank") is not None:
                rank_lbl = mk_label(right, f"#{d['period_rank']}", size=11, color=DIM)
                rank_lbl.pack(anchor="e", pady=(2, 0))
                if rank_detail is not None:
                    _pr, _tp = d["period_rank"], d.get("total_periods", "?")
                    def _show(_e, lbl=rank_detail, pr=_pr, tp=_tp, noun=UNIT_NOUN):
                        lbl.configure(text=f"top {pr} of {tp} {noun}s")
                    def _hide(_e, lbl=rank_detail):
                        lbl.configure(text="")
                    for _w in (rank_lbl, getattr(rank_lbl, "_label", None)):
                        if _w:
                            _w.bind("<Enter>", _show)
                            _w.bind("<Leave>", _hide)

        # ── Streak / unbeaten / sessions / days-worked row ──────────────────────
        # Pure counts, no h/%, but still "number go up" stat tiles — hidden
        # entirely (not just color-hidden) when numbers are off.
        if not hide_numbers():
            row2 = ctk.CTkFrame(sc, fg_color="transparent")
            row2.pack(fill="x", padx=16, pady=(0, 8))
            for col in range(4):
                row2.columnconfigure(col, weight=1, uniform="stat")

            s_card = mk_card(row2)
            s_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
            s_in = ctk.CTkFrame(s_card, fg_color="transparent")
            s_in.pack(expand=True, fill="both", padx=10, pady=18)
            _s_row = ctk.CTkFrame(s_in, fg_color="transparent")
            _s_row.pack()
            _flame_path3 = os.path.join(os.path.dirname(__file__), "images", "flame.png")
            if os.path.exists(_flame_path3):
                try:
                    _fi3 = Image.open(_flame_path3).resize((24, 24), Image.Resampling.LANCZOS)
                    _flame_img3 = ctk.CTkImage(_fi3, size=(24, 24))
                    ctk.CTkLabel(_s_row, image=_flame_img3, text="").pack(side="left", padx=(0, 4))
                except Exception:
                    mk_label(_s_row, "🔥", size=24).pack(side="left", padx=(0, 4))
            else:
                mk_label(_s_row, "🔥", size=24).pack(side="left", padx=(0, 4))
            mk_label(_s_row, str(d["best_streak_in_period"]), size=24, weight="bold", color=DARK).pack(side="left")
            mk_label(s_in, "best streak", size=11, color=MUTED).pack(pady=(4, 0))

            ub = d.get("period_unbeaten", 0)
            ub_card = mk_card(row2)
            ub_card.grid(row=0, column=1, sticky="nsew", padx=(5, 5))
            ub_in = ctk.CTkFrame(ub_card, fg_color="transparent")
            ub_in.pack(expand=True, fill="both", padx=10, pady=18)
            mk_label(ub_in, str(ub) if ub else "—", size=24, weight="bold", color=DARK).pack()
            mk_label(ub_in, "longest unbeaten", size=11, color=MUTED).pack(pady=(4, 0))

            ss_card = mk_card(row2)
            ss_card.grid(row=0, column=2, sticky="nsew", padx=(5, 5))
            ss_in = ctk.CTkFrame(ss_card, fg_color="transparent")
            ss_in.pack(expand=True, fill="both", padx=10, pady=18)
            mk_label(ss_in, str(d["sessions"]), size=24, weight="bold", color=DARK).pack()
            mk_label(ss_in, "sessions", size=11, color=MUTED).pack(pady=(4, 0))

            dw_card = mk_card(row2)
            dw_card.grid(row=0, column=3, sticky="nsew", padx=(5, 0))
            dw_in = ctk.CTkFrame(dw_card, fg_color="transparent")
            dw_in.pack(expand=True, fill="both", padx=10, pady=18)
            mk_label(dw_in, f"{d['days_worked']}/{d['days_in_period']}", size=24, weight="bold", color=DARK).pack()
            mk_label(dw_in, "days worked", size=11, color=MUTED).pack(pady=(4, 0))

        # ── Bar chart (day-by-day, or week-by-week for Year) ────────────────────
        bar_card = mk_card(sc)
        bar_card.pack(fill="x", padx=16, pady=(0, 8))
        hdr = ctk.CTkFrame(bar_card, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 6))
        mk_label(hdr, "TIMELINE", size=10, color=MUTED).pack(side="left")

        if unit == "Y":
            from collections import defaultdict
            weekly = defaultdict(lambda: [0.0, {}])
            for day_date, mins, skills in d["daily_series"]:
                iy, iw, _ = day_date.isocalendar()
                key = (iy, iw)
                weekly[key][0] += mins
                for sk, m in skills.items():
                    weekly[key][1][sk] = weekly[key][1].get(sk, 0) + m
            series = [
                (date.fromisocalendar(iy, iw, 1), tot, skills)
                for (iy, iw), (tot, skills) in weekly.items()
            ]
            series.sort(key=lambda x: x[0])
            label_fmt = lambda dt: dt.strftime("%d %b")
            total_slots = max(len(series), date(start_date.year, 12, 31).isocalendar()[1])
        else:
            series = d["daily_series"]
            label_fmt = (lambda dt: dt.strftime("%a")) if unit == "W" else (lambda dt: str(dt.day))
            # Full calendar length of the period, not just the elapsed days
            # in `series` — keeps bars sized consistently even early in an
            # in-progress week/month instead of stretching a handful of
            # bars across the whole width.
            total_slots = max(len(series), d.get("days_in_period_full", len(series)))

        bars_canvas = tk.Canvas(bar_card, height=140, bg=PANEL, highlightthickness=0)
        bars_canvas.pack(fill="x", padx=16, pady=(0, 14))

        bar_hits: list = []

        def _draw_bars(event=None):
            bars_canvas.delete("all")
            bar_hits.clear()
            W = bars_canvas.winfo_width()
            if W < 4 or not series:
                return
            canvas_h = 140
            LM, RM, TM, BM = 6, 6, 8, 18
            draw_w = W - LM - RM
            draw_h = canvas_h - TM - BM
            slot_w = draw_w / total_slots
            bar_w = max(2, min(slot_w * 0.6, 28))
            max_val = max((v for _, v, _ in series), default=0) or 1

            bars_canvas.create_line(LM, TM + draw_h, W - RM, TM + draw_h, fill=BORDER, width=1)

            show_every = max(1, total_slots // 10)
            for i, (lbl_dt, mins, skills) in enumerate(series):
                xc = LM + (i + 0.5) * slot_w
                bar_h = (mins / max_val) * draw_h if max_val else 0
                x0, x1 = xc - bar_w / 2, xc + bar_w / 2
                y1 = TM + draw_h
                y0 = max(TM + 1.0, y1 - bar_h)

                seg_list = []
                if mins > 0:
                    segs_sorted = sorted(skills.items(), key=lambda kv: -kv[1]) if skills else []
                    if segs_sorted:
                        y_cursor = y1
                        for sk, m in segs_sorted:
                            seg_h = bar_h * (m / mins)
                            seg_y0 = max(TM + 1.0, y_cursor - seg_h)
                            bars_canvas.create_rectangle(x0, seg_y0, x1, y_cursor,
                                                         fill=_skill_color(sk), outline="")
                            seg_list.append((seg_y0, y_cursor, sk, m))
                            y_cursor = seg_y0
                    else:
                        bars_canvas.create_rectangle(x0, y0, x1, y1, fill=DARK2, outline="")
                        seg_list.append((y0, y1, "", mins))
                else:
                    bars_canvas.create_rectangle(x0, y1 - 1, x1, y1, fill=BORDER, outline="")

                if i % show_every == 0 or i == len(series) - 1:
                    bars_canvas.create_text(xc, TM + draw_h + 4, text=label_fmt(lbl_dt),
                                            fill=MUTED, font=("Helvetica", 8), anchor="n")
                bar_hits.append((x0, TM, x1, y1, lbl_dt, mins, seg_list))

        def _bars_motion(e):
            bars_canvas.delete("bars_tip")
            hit = next(((x0, y0, x1, y1, lbl_dt, mins, seg_list) for x0, y0, x1, y1, lbl_dt, mins, seg_list in bar_hits
                        if x0 <= e.x <= x1 and y0 <= e.y <= y1 + 20), None)
            if hit:
                _x0, _y0, _x1, _y1, lbl_dt, mins, seg_list = hit
                # Which skill segment (vertical layer) is the cursor over?
                seg_hit = next(((sk, m) for seg_y0, seg_y1, sk, m in seg_list
                                if seg_y0 <= e.y <= seg_y1), None)
                if seg_hit and seg_hit[0]:
                    sk, m = seg_hit
                    pct = (m / mins * 100) if mins else 0
                    line1 = f"{sk}  {pct:.0f}%  {m/60:.1f}h"
                else:
                    line1 = f"{mins/60:.1f}h" if mins else "—"
                line2 = lbl_dt.strftime("%d-%m-%y")
                tip_x = min(max(e.x, 40), bars_canvas.winfo_width() - 40)
                bars_canvas.create_text(tip_x, 2, text=line1, fill=num_color(TEXT, PANEL),
                                        font=("Helvetica", 10), anchor="n", tags="bars_tip")
                bars_canvas.create_text(tip_x, 15, text=line2, fill=TEXT,
                                        font=("Helvetica", 10), anchor="n", tags="bars_tip")

        def _bars_leave(_e=None):
            bars_canvas.delete("bars_tip")

        _bars_pending = [None]
        def _draw_bars_debounced(event=None):
            if _bars_pending[0]:
                bars_canvas.after_cancel(_bars_pending[0])
            _bars_pending[0] = bars_canvas.after(80, _draw_bars)
        bars_canvas.bind("<Configure>", _draw_bars_debounced)
        bars_canvas.bind("<Motion>", _bars_motion)
        bars_canvas.bind("<Leave>", _bars_leave)
        bars_canvas.after(80, _draw_bars)

        # ── Skill pills ───────────────────────────────────────────────────────
        if d["skill_breakdown"]:
            sk_card = mk_card(sc)
            sk_card.pack(fill="x", padx=16, pady=(0, 8))
            sec_title(sk_card, "Skills")
            pills = ctk.CTkFrame(sk_card, fg_color="transparent")
            if hide_numbers():
                pills.pack(padx=14, pady=(0, 14))
            else:
                pills.pack(fill="x", padx=14, pady=(0, 14))
            for sk, mins in sorted(d["skill_breakdown"].items(), key=lambda x: -x[1]):
                pill = ctk.CTkFrame(pills, fg_color=CARD, corner_radius=12)
                pill.pack(side="left", padx=(0, 6), pady=2)
                if hide_numbers():
                    mk_label(pill, sk, size=12, weight="bold",
                             color=_skill_color(sk)).pack(padx=10, pady=5)
                else:
                    mk_split_label(pill, [(f"{sk}  ", False), (f"{mins/60:.1f}h", True)],
                                    size=12, weight="bold", color=_skill_color(sk),
                                    bg=CARD).pack(padx=10, pady=5)

        # ── Period average + percentile ruler ────────────────────────────────
        avg_card = mk_card(sc)
        avg_card.pack(fill="x", padx=16, pady=(0, 16))

        avg_hdr = ctk.CTkFrame(avg_card, fg_color="transparent")
        avg_hdr.pack(fill="x", padx=16, pady=(14, 6))
        mk_label(avg_hdr, f"{UNIT_NOUN.upper()}LY AVERAGE", size=10, color=MUTED).pack(side="left")

        body = ctk.CTkFrame(avg_card, fg_color="transparent")
        body.pack(fill="x", padx=18, pady=(0, 8))

        thresholds = d.get("thresholds", {})
        avg_min = d["avg_period_min"]
        if thresholds:
            # With few historical periods (e.g. only one prior month/year),
            # several percentile thresholds can collapse onto the exact same
            # minute value — drawing a tick+label for each separately stacks
            # overlapping text on top of itself. Merge same-value thresholds
            # into one tick with a combined label instead.
            _by_val: dict = {}
            for top_pct, need_min in thresholds.items():
                _by_val.setdefault(need_min, []).append(top_pct)
            thr_items = []
            for need_min, pcts in _by_val.items():
                pcts_sorted = sorted(pcts, reverse=True)
                label = f"{pcts_sorted[0]}" if len(pcts_sorted) == 1 else f"{pcts_sorted[0]}-{pcts_sorted[-1]}"
                thr_items.append((label, need_min))
            thr_items.sort(key=lambda x: x[1])
            total_min = d["total_min"]
            scale_max = max(thr_items[-1][1], total_min, avg_min) * 1.08

            RULER_H = 62
            ruler_canvas = tk.Canvas(body, height=RULER_H, bg=PANEL, highlightthickness=0)
            ruler_canvas.pack(fill="x", pady=(4, 2))

            _tick_zones: list = []
            _avg_zone: list = []

            def _draw_ruler(event=None):
                ruler_canvas.delete("all")
                _tick_zones.clear()
                _avg_zone.clear()
                W = ruler_canvas.winfo_width()
                if W < 4:
                    return
                LINE_Y = 38
                PAD_L, PAD_R = 12, 12
                rule_w = W - PAD_L - PAD_R

                def _x(minutes):
                    return PAD_L + rule_w * min(minutes / scale_max, 1.0)

                ruler_canvas.create_line(PAD_L, LINE_Y, W - PAD_R, LINE_Y, fill=BORDER, width=1)

                today_x = _x(total_min)
                ruler_canvas.create_line(PAD_L, LINE_Y, today_x, LINE_Y, fill=DARK, width=3)

                for top_pct, need_min in thr_items:
                    tx = _x(need_min)
                    achieved = total_min >= need_min
                    if achieved:
                        def _blend(c1, c2, t):
                            r1,g1,b1 = int(c1[1:3],16),int(c1[3:5],16),int(c1[5:7],16)
                            r2,g2,b2 = int(c2[1:3],16),int(c2[3:5],16),int(c2[5:7],16)
                            return f"#{int(r1*(1-t)+r2*t):02x}{int(g1*(1-t)+g2*t):02x}{int(b1*(1-t)+b2*t):02x}"
                        tick_color = _blend(BORDER, DIM, 0.3)
                    else:
                        tick_color = DIM
                    ruler_canvas.create_line(tx, LINE_Y - 6, tx, LINE_Y + 6, fill=tick_color, width=1)
                    ruler_canvas.create_text(tx, LINE_Y + 14, text=f"{top_pct}%",
                                             fill=num_color(tick_color, PANEL), font=("Helvetica", 9), anchor="center")
                    _tick_zones.append((tx, need_min, top_pct))

                if avg_min > 0:
                    ax = _x(avg_min)
                    ruler_canvas.create_oval(ax - 5, LINE_Y - 5, ax + 5, LINE_Y + 5,
                                             fill=DARK, outline=PANEL, width=2)
                    _avg_zone.append((ax, avg_min))

                ruler_canvas.create_oval(today_x - 5, LINE_Y - 5, today_x + 5, LINE_Y + 5,
                                         fill=DARK, outline=PANEL, width=2)

            OVERLAP_PX = 12

            def _ruler_motion(e):
                ruler_canvas.delete("ruler_tip")
                RADIUS = 18
                W = ruler_canvas.winfo_width()

                today_x_now = None
                avg_x_now = _avg_zone[0][0] if _avg_zone else None
                rule_w_now = W - 24
                if scale_max > 0:
                    today_x_now = 12 + rule_w_now * min(total_min / scale_max, 1.0)

                if today_x_now is not None and abs(e.x - today_x_now) <= RADIUS:
                    tip_x = min(max(today_x_now, 24), W - 24)
                    ruler_canvas.create_text(tip_x, 8, text=f"{total_min / 60:.1f}h",
                                             fill=num_color(DARK, PANEL), font=("Helvetica", 10),
                                             anchor="center", tags="ruler_tip")
                    if d.get("percentile") is not None:
                        top_pct = max(0.01, 100 - d["percentile"])
                        ruler_canvas.create_text(tip_x, 21, text=f"{top_pct:.2f}%",
                                                 fill=num_color(DIM, PANEL), font=("Helvetica", 8),
                                                 anchor="center", tags="ruler_tip")
                    return

                if avg_x_now is not None and abs(e.x - avg_x_now) <= RADIUS:
                    overlapping = (today_x_now is not None and
                                   abs(today_x_now - avg_x_now) < OVERLAP_PX)
                    if not overlapping:
                        tip = f"{avg_min / 60:.1f}h ⌀"
                        tip_x = min(max(avg_x_now, 30), W - 30)
                        ruler_canvas.create_text(tip_x, 6, text=tip, fill=num_color(DARK, PANEL),
                                                 font=("Helvetica", 10),
                                                 anchor="center", tags="ruler_tip")
                        return

                for tx, need_min, top_pct in _tick_zones:
                    if abs(e.x - tx) <= RADIUS:
                        if total_min >= need_min:
                            tip = f"{need_min / 60:.1f}h"
                        else:
                            gap_h = (need_min - total_min) / 60
                            tip = f"+{gap_h:.1f}h"
                        tip_x = min(max(tx, 24), W - 24)
                        ruler_canvas.create_text(tip_x, 6, text=tip, fill=num_color(DARK, PANEL),
                                                 font=("Helvetica", 10),
                                                 anchor="center", tags="ruler_tip")
                        break

            def _ruler_leave(_e=None):
                ruler_canvas.delete("ruler_tip")

            _ruler_pending = [None]
            def _draw_ruler_debounced(event=None):
                if _ruler_pending[0]:
                    ruler_canvas.after_cancel(_ruler_pending[0])
                _ruler_pending[0] = ruler_canvas.after(80, _draw_ruler)
            ruler_canvas.bind("<Configure>", _draw_ruler_debounced)
            ruler_canvas.bind("<Motion>", _ruler_motion)
            ruler_canvas.bind("<Leave>", _ruler_leave)
            ruler_canvas.after(80, _draw_ruler)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()
