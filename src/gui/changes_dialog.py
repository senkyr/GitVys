"""Dialog „Změny a commit“: výběr souborů do commitu (stage), zpráva a commit.

Vlevo jsou změněné soubory, vpravo připravené ke commitu (index Gitu).
Soubor se přesouvá tlačítky nebo dvojklikem; jeden soubor může být v obou
seznamech (část změn připravená, část ne). Operace běží přes ``GitActions``
ve vlákně, dialog mezitím vypne tlačítka.
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from repo.operations import FileChange
from utils.logging_config import get_logger
from utils.theme_manager import get_theme_manager
from utils.translations import t

logger = get_logger(__name__)


def format_change(change: FileChange, staged: bool) -> str:
    kind = change.staged_kind if staged else change.unstaged_kind
    path = change.path
    if change.orig_path and kind in ('R', 'C'):
        path = f"{change.orig_path} → {change.path}"
    return f"{kind}  {path}"


class IdentityDialog:
    """Malý dialog pro jméno a e-mail autora (výsledek v ``result``)."""

    def __init__(self, parent, identity=None):
        self.result = None
        self.top = tk.Toplevel(parent)
        self.top.title(t('identity_title'))
        self.top.resizable(False, False)
        self.top.configure(bg=get_theme_manager().get_color('window_bg'))
        self.top.transient(parent)

        frame = ttk.Frame(self.top, padding=15)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text=t('identity_text'), justify='left').grid(
            row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        ttk.Label(frame, text=t('identity_name')).grid(row=1, column=0, sticky='w')
        ttk.Label(frame, text=t('identity_email')).grid(row=2, column=0, sticky='w')
        self.name_entry = ttk.Entry(frame, width=40)
        self.email_entry = ttk.Entry(frame, width=40)
        self.name_entry.grid(row=1, column=1, sticky='ew', pady=2)
        self.email_entry.grid(row=2, column=1, sticky='ew', pady=2)
        if identity:
            self.name_entry.insert(0, identity[0])
            self.email_entry.insert(0, identity[1])

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=2, pady=(10, 0))
        ttk.Button(buttons, text=t('ok'), command=self._ok, width=10).pack(side='left', padx=5)
        ttk.Button(buttons, text=t('cancel'), command=self.top.destroy, width=10).pack(side='left', padx=5)
        self.top.bind('<Return>', lambda e: self._ok())
        self.top.bind('<Escape>', lambda e: self.top.destroy())
        self.name_entry.focus_set()

    def _ok(self):
        self.result = (self.name_entry.get().strip(), self.email_entry.get().strip())
        self.top.destroy()

    def show(self):
        self.top.grab_set()
        self.top.wait_window()
        return self.result


class ChangesDialog:
    """Okno se změnami otevřeného repozitáře (jedno na hlavní okno)."""

    def __init__(self, main_window, actions):
        self.main = main_window
        self.actions = actions
        self.changes: List[FileChange] = []
        self.unstaged: List[FileChange] = []
        self.staged: List[FileChange] = []
        self.identity: Optional[tuple] = None
        self._changed_repo = False  # Něco se změnilo → po zavření obnovit graf

        self.top = tk.Toplevel(main_window.root)
        self.top.title(t('changes_title'))
        self.top.configure(bg=get_theme_manager().get_color('window_bg'))
        self.top.transient(main_window.root)
        self.top.minsize(640, 420)
        self.top.protocol('WM_DELETE_WINDOW', self.close)
        self.top.bind('<Escape>', lambda e: self.close())

        self._build()
        self.actions.add_busy_listener(self._on_busy)
        self.reload()

    # ------------------------------------------------------------------

    def _build(self):
        frame = ttk.Frame(self.top, padding=10)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(2, weight=1)
        frame.rowconfigure(2, weight=1)

        author_row = ttk.Frame(frame)
        author_row.grid(row=0, column=0, columnspan=3, sticky='ew', pady=(0, 8))
        self.author_label = ttk.Label(author_row, text='')
        self.author_label.pack(side='left')
        self.author_button = ttk.Button(author_row, text=t('change_author'), command=self.edit_identity)
        self.author_button.pack(side='right')

        ttk.Label(frame, text=t('changes_unstaged')).grid(row=1, column=0, sticky='w')
        ttk.Label(frame, text=t('changes_staged')).grid(row=1, column=2, sticky='w')

        self.unstaged_list = self._make_list(frame, 0)
        self.staged_list = self._make_list(frame, 2)
        self.unstaged_list.bind('<Double-Button-1>', lambda e: self.stage_selected())
        self.staged_list.bind('<Double-Button-1>', lambda e: self.unstage_selected())

        middle = ttk.Frame(frame)
        middle.grid(row=2, column=1, padx=8)
        self.stage_button = ttk.Button(middle, text=t('stage_selected'), command=self.stage_selected, width=16)
        self.stage_all_button = ttk.Button(middle, text=t('stage_all'), command=self.stage_all, width=16)
        self.unstage_button = ttk.Button(middle, text=t('unstage_selected'), command=self.unstage_selected, width=16)
        self.unstage_all_button = ttk.Button(middle, text=t('unstage_all'), command=self.unstage_all, width=16)
        for i, button in enumerate((self.stage_button, self.stage_all_button,
                                    self.unstage_button, self.unstage_all_button)):
            button.grid(row=i, column=0, pady=3)

        ttk.Label(frame, text=t('changes_hint')).grid(row=3, column=0, columnspan=3, sticky='w', pady=(4, 8))

        ttk.Label(frame, text=t('commit_message')).grid(row=4, column=0, columnspan=3, sticky='w')
        tm = get_theme_manager()
        self.message = tk.Text(frame, height=4, wrap='word', undo=True,
                               bg=tm.get_color('canvas_bg'), fg=tm.get_color('text_primary'),
                               insertbackground=tm.get_color('text_primary'))
        self.message.grid(row=5, column=0, columnspan=3, sticky='ew', pady=(2, 8))
        self.message.bind('<Control-Return>', lambda e: (self.commit(), 'break')[1])

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=3, sticky='e')
        self.commit_button = ttk.Button(buttons, text=t('commit_button'), command=self.commit, width=12)
        self.commit_button.pack(side='left', padx=5)
        ttk.Button(buttons, text=t('close'), command=self.close, width=12).pack(side='left', padx=5)

    def _make_list(self, parent, column: int) -> tk.Listbox:
        holder = ttk.Frame(parent)
        holder.grid(row=2, column=column, sticky='nsew')
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        tm = get_theme_manager()
        listbox = tk.Listbox(holder, selectmode='extended', exportselection=False,
                             width=40, height=14, activestyle='none',
                             bg=tm.get_color('canvas_bg'), fg=tm.get_color('text_primary'))
        listbox.grid(row=0, column=0, sticky='nsew')
        scrollbar = ttk.Scrollbar(holder, orient='vertical', command=listbox.yview)
        scrollbar.grid(row=0, column=1, sticky='ns')
        listbox.configure(yscrollcommand=scrollbar.set)
        return listbox

    # ------------------------------------------------------------------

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
        if not self.exists():
            return
        state = 'disabled' if busy else 'normal'
        for button in (self.stage_button, self.stage_all_button, self.unstage_button,
                       self.unstage_all_button, self.commit_button, self.author_button):
            button.config(state=state)

    def reload(self):
        """Načte stav souborů a autora (ve vlákně)."""
        self.actions.run(lambda ops: (ops.status(), ops.identity()),
                         status=t('loading'), on_success=self._fill, refresh=False)

    def _fill(self, result):
        self.main.update_status(t('ready'))
        if not self.exists():
            return
        self.changes, self.identity = result
        self.unstaged = [c for c in self.changes if c.is_unstaged]
        self.staged = [c for c in self.changes if c.is_staged]
        for listbox, items, staged in ((self.unstaged_list, self.unstaged, False),
                                       (self.staged_list, self.staged, True)):
            listbox.delete(0, 'end')
            for change in items:
                listbox.insert('end', format_change(change, staged))
        if self.identity:
            self.author_label.config(text=t('author_label', *self.identity))
        else:
            self.author_label.config(text=t('author_missing'))
        if not self.changes:
            self.main.update_status(t('no_changes'))

    def _selected(self, listbox, items) -> List[str]:
        return [items[i].path for i in listbox.curselection() if i < len(items)]

    def _after_change(self, _=None):
        self._changed_repo = True
        self.reload()

    def _run_and_reload(self, work):
        self.actions.run(work, status=t('loading'), on_success=self._after_change,
                         on_error=self._show_error, refresh=False)

    def stage_selected(self):
        paths = self._selected(self.unstaged_list, self.unstaged)
        if paths:
            self._run_and_reload(lambda ops: ops.stage(paths))

    def stage_all(self):
        if self.unstaged:
            self._run_and_reload(lambda ops: ops.stage_all())

    def unstage_selected(self):
        paths = self._selected(self.staged_list, self.staged)
        if paths:
            self._run_and_reload(lambda ops: ops.unstage(paths))

    def unstage_all(self):
        if self.staged:
            self._run_and_reload(lambda ops: ops.unstage_all())

    def edit_identity(self):
        result = IdentityDialog(self.top, self.identity).show()
        if not result:
            return
        self.actions.run(lambda ops: ops.set_local_identity(*result), status=t('loading'),
                         on_success=self._after_change, on_error=self._show_error, refresh=False)

    def commit(self):
        message = self.message.get('1.0', 'end').strip()
        identity = None
        if self.identity is None and message and self.staged:
            # Bez autora by commit selhal: napřed se zeptat, zapsat ho a commitnout v jedné operaci
            identity = IdentityDialog(self.top).show()
            if not identity:
                return

        def work(ops):
            if identity:
                ops.set_local_identity(*identity)
            return ops.commit(message)

        def done(_):
            self.message.delete('1.0', 'end')
            self._changed_repo = True
            self.main.update_status(t('committed'))
            self.reload()
            self.main.repo_manager.refresh_repository()

        self.actions.run(work, status=t('committing'), on_success=done,
                         on_error=self._show_error, refresh=False)

    def _show_error(self, error):
        from tkinter import messagebox
        from gui.git_actions import describe_error
        self.main.update_status(t('error'))
        parent = self.top if self.exists() else self.main.root
        messagebox.showerror(t('error'), describe_error(error), parent=parent)
        if self.exists():
            self.reload()

    def close(self):
        try:
            self.actions._listeners.remove(self._on_busy)
        except ValueError:
            pass
        if self.exists():
            self.top.destroy()
        if self._changed_repo:
            self.main.repo_manager.refresh_repository()
