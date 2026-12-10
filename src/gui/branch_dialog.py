"""Dialog „Větve“: přepnutí na větev a založení nové.

Seznam ukazuje místní větve a větve, které jsou jen na serveru (podle
naposledy staženého stavu, tlačítko „Načíst remote“). Přepnutí na větev ze
serveru založí místní větev, která ji sleduje (jako ``git switch <větev>``).
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Optional, Tuple

from utils.theme_manager import get_theme_manager
from utils.translations import t


def branch_entries(local: List[str], remote: List[str], current: Optional[str]) -> List[Tuple[str, str]]:
    """Položky seznamu: (jméno větve, popisek). Aktuální první, pak místní, pak jen na serveru."""
    entries = []
    if current in local:
        entries.append((current, current + t('branch_current_suffix')))
    entries += [(name, name) for name in local if name != current]
    entries += [(name, name + t('branch_remote_suffix')) for name in remote if name not in local]
    return entries


class BranchDialog:
    def __init__(self, main_window, actions):
        self.main = main_window
        self.actions = actions
        self.entries: List[Tuple[str, str]] = []
        self.current: Optional[str] = None

        self.top = tk.Toplevel(main_window.root)
        self.top.title(t('branch_title'))
        self.top.configure(bg=get_theme_manager().get_color('window_bg'))
        self.top.transient(main_window.root)
        self.top.resizable(False, True)
        self.top.bind('<Escape>', lambda e: self.close())
        self.top.protocol('WM_DELETE_WINDOW', self.close)

        tm = get_theme_manager()
        frame = ttk.Frame(self.top, padding=12)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        ttk.Label(frame, text=t('branch_switch_label')).grid(row=0, column=0, columnspan=2, sticky='w')
        self.listbox = tk.Listbox(frame, height=12, width=44, exportselection=False, activestyle='none',
                                  bg=tm.get_color('canvas_bg'), fg=tm.get_color('text_primary'))
        self.listbox.grid(row=1, column=0, sticky='nsew', pady=(2, 4))
        scrollbar = ttk.Scrollbar(frame, orient='vertical', command=self.listbox.yview)
        scrollbar.grid(row=1, column=1, sticky='ns', pady=(2, 4))
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.bind('<Double-Button-1>', lambda e: self.switch_selected())
        self.switch_button = ttk.Button(frame, text=t('branch_switch_button'), command=self.switch_selected)
        self.switch_button.grid(row=2, column=0, columnspan=2, sticky='e', pady=(0, 12))

        ttk.Label(frame, text=t('branch_new_label')).grid(row=3, column=0, columnspan=2, sticky='w')
        new_row = ttk.Frame(frame)
        new_row.grid(row=4, column=0, columnspan=2, sticky='ew', pady=(2, 0))
        new_row.columnconfigure(0, weight=1)
        self.name_entry = ttk.Entry(new_row)
        self.name_entry.grid(row=0, column=0, sticky='ew')
        self.name_entry.bind('<Return>', lambda e: self.create())
        self.switch_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(new_row, text=t('branch_new_switch'), variable=self.switch_var).grid(
            row=0, column=1, padx=6)
        self.create_button = ttk.Button(new_row, text=t('branch_new_button'), command=self.create)
        self.create_button.grid(row=0, column=2)

        self.actions.add_busy_listener(self._on_busy)
        self.reload()

    def exists(self) -> bool:
        try:
            return bool(self.top.winfo_exists())
        except tk.TclError:
            return False

    def focus(self):
        self.top.deiconify()
        self.top.lift()
        self.top.focus_force()

    def _on_busy(self, busy: bool):
        if self.exists():
            state = 'disabled' if busy else 'normal'
            self.switch_button.config(state=state)
            self.create_button.config(state=state)

    def reload(self):
        self.actions.run(lambda ops: (ops.local_branches(), ops.remote_branches(), ops.current_branch()),
                         status=t('loading'), on_success=self._fill, refresh=False)

    def _fill(self, result):
        self.main.update_status(t('ready'))
        if not self.exists():
            return
        local, remote, self.current = result
        self.entries = branch_entries(local, remote, self.current)
        self.listbox.delete(0, 'end')
        for _, label in self.entries:
            self.listbox.insert('end', label)
        self.name_entry.focus_set()

    def switch_selected(self):
        selection = self.listbox.curselection()
        if not selection:
            return
        name = self.entries[selection[0]][0]
        if name == self.current:
            return
        if self.actions.switch_branch(name):
            self.close()

    def create(self):
        name = self.name_entry.get().strip()

        def error(e):
            from tkinter import messagebox
            from gui.git_actions import describe_error
            self.main.update_status(t('error'))
            messagebox.showerror(t('error'), describe_error(e),
                                 parent=self.top if self.exists() else self.main.root)

        if self.actions.create_branch(name, switch=self.switch_var.get(), on_error=error):
            self.close()

    def close(self):
        try:
            self.actions._listeners.remove(self._on_busy)
        except ValueError:
            pass
        if self.exists():
            self.top.destroy()
