"""Lišta operací nad otevřeným repozitářem: Změny, Větev, Pull, Push a aktuální větev.

Stav lišty (počet změněných souborů, ↓/↑ vůči serveru, aktuální větev) se
dočítá ve vlákně po každém zobrazení grafu. K liště patří i kontextové menu
grafu (pravé tlačítko na řádku commitu) a dvojklik na řádek WIP.
"""

import tkinter as tk
from tkinter import ttk, simpledialog
from typing import Optional

from gui.branch_dialog import BranchDialog
from gui.changes_dialog import ChangesDialog
from gui.git_actions import GitActions
from utils.constants import COMMIT_VERTICAL_SPACING
from utils.logging_config import get_logger
from utils.translations import t

logger = get_logger(__name__)


def toolbar_state(ops):
    """Stav pro lištu (pracovní vlákno)."""
    changes = ops.status()
    upstream = ops.upstream_state()
    return {
        'changes': len(changes),
        'branch': upstream.branch,
        'upstream': upstream.upstream,
        'ahead': upstream.ahead,
        'behind': upstream.behind,
        'has_remote': ops.remote_url() is not None,
    }


class GitToolbar:
    def __init__(self, main_window):
        self.main = main_window
        self.actions = GitActions(main_window.repo_manager)
        self.actions.add_busy_listener(self._on_busy)
        self.state: Optional[dict] = None
        self.changes_dialog: Optional[ChangesDialog] = None
        self.branch_dialog: Optional[BranchDialog] = None
        self.frame = None

    def create_ui(self, parent):
        self.frame = ttk.Frame(parent)
        self.changes_button = ttk.Button(self.frame, text=t('btn_changes'), command=self.open_changes, width=14)
        self.branch_button = ttk.Button(self.frame, text=t('btn_branch'), command=self.open_branches, width=12)
        self.pull_button = ttk.Button(self.frame, text=t('btn_pull'), command=self.actions.pull, width=10)
        self.push_button = ttk.Button(self.frame, text=t('btn_push'), command=self.actions.push, width=10)
        for i, button in enumerate((self.changes_button, self.branch_button,
                                    self.pull_button, self.push_button)):
            button.grid(row=0, column=i, padx=(0, 6))
        self.frame.columnconfigure(4, weight=1)
        self.branch_label = ttk.Label(self.frame, text='')
        self.branch_label.grid(row=0, column=5, sticky='e')
        return self.frame

    # ------------------------------------------------------------------

    def refresh_state(self):
        """Dočte stav repozitáře pro lištu (po zobrazení grafu)."""
        if self.main.repo_manager.git_repo is None:
            return
        self.actions.query(toolbar_state, self._apply_state)
        if self.changes_dialog and self.changes_dialog.exists() and not self.actions.busy:
            self.changes_dialog.reload()

    def _apply_state(self, state):
        self.state = state
        self.update_texts()

    def update_texts(self):
        """Texty tlačítek podle stavu a jazyka."""
        if self.frame is None:
            return
        state = self.state or {}
        changes = state.get('changes', 0)
        self.changes_button.config(text=t('btn_changes_count', changes) if changes else t('btn_changes'))
        self.branch_button.config(text=t('btn_branch'))
        behind, ahead = state.get('behind', 0), state.get('ahead', 0)
        self.pull_button.config(text=t('btn_pull_count', behind) if behind else t('btn_pull'))
        self.push_button.config(text=t('btn_push_count', ahead) if ahead else t('btn_push'))
        if not state:
            self.branch_label.config(text='')
        elif state.get('branch'):
            self.branch_label.config(text=t('current_branch_label', state['branch']))
        else:
            self.branch_label.config(text=t('detached_label'))
        self._on_busy(self.actions.busy)

    def _on_busy(self, busy: bool):
        if self.frame is None:
            return
        state = self.state or {}
        normal = 'disabled' if busy else 'normal'
        network = 'disabled' if busy or not state.get('has_remote', True) else 'normal'
        self.changes_button.config(state=normal)
        self.branch_button.config(state=normal)
        self.pull_button.config(state=network)
        self.push_button.config(state=network)

    def reset(self):
        """Repozitář se zavřel: zavřít dialogy a vymazat stav."""
        for dialog in (self.changes_dialog, self.branch_dialog):
            if dialog and dialog.exists():
                dialog.top.destroy()
        self.changes_dialog = None
        self.branch_dialog = None
        self.state = None
        self.update_texts()

    # ------------------------------------------------------------------

    def open_changes(self):
        if self.changes_dialog and self.changes_dialog.exists():
            self.changes_dialog.focus()
            return
        self.changes_dialog = ChangesDialog(self.main, self.actions)

    def open_branches(self):
        if self.branch_dialog and self.branch_dialog.exists():
            self.branch_dialog.focus()
            return
        self.branch_dialog = BranchDialog(self.main, self.actions)

    # ------------------------------------------------------------------
    # Graf: kontextové menu a dvojklik na WIP
    # ------------------------------------------------------------------

    def bind_canvas(self, canvas):
        canvas.bind('<Button-3>', self._on_right_click, add='+')
        canvas.bind('<Double-Button-1>', self._on_double_click, add='+')

    def commit_at(self, canvas, event_y: int):
        """Commit na řádku pod myší (podle souřadnice y v canvasu)."""
        y = canvas.canvasy(event_y)
        commits = getattr(self.main.graph_canvas, 'commits', None) or []
        best = None
        for commit in commits:
            distance = abs(commit.y - y)
            if distance <= COMMIT_VERTICAL_SPACING / 2 and (best is None or distance < best[0]):
                best = (distance, commit)
        return best[1] if best else None

    def _on_double_click(self, event):
        commit = self.commit_at(event.widget, event.y)
        if commit is not None and commit.is_uncommitted:
            self.open_changes()

    def _on_right_click(self, event):
        if self.main.repo_manager.git_repo is None:
            return
        commit = self.commit_at(event.widget, event.y)
        if commit is None:
            return
        menu = tk.Menu(event.widget, tearoff=0)
        busy = 'disabled' if self.actions.busy else 'normal'
        if commit.is_uncommitted:
            menu.add_command(label=t('menu_open_changes'), command=self.open_changes)
        else:
            menu.add_command(label=t('menu_new_branch_here'), state=busy,
                             command=lambda: self.new_branch_at(commit.hash))
            current = (self.state or {}).get('branch')
            for name in self._branches_at(commit.hash):
                if name != current:
                    menu.add_command(label=t('menu_switch_to', name), state=busy,
                                     command=lambda n=name: self.actions.switch_branch(n))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _branches_at(self, commit_hash: str):
        ops = None
        try:
            ops = self.actions.open_operations()
            return ops.refs_at(commit_hash) if ops else []
        except Exception as e:
            logger.warning(f"Failed to read branches at commit: {e}")
            return []
        finally:
            self.actions.close_operations(ops)

    def new_branch_at(self, commit_hash: str):
        name = simpledialog.askstring(t('branch_title'), t('new_branch_prompt'), parent=self.main.root)
        if name is None:
            return
        self.actions.create_branch(name.strip(), start_point=commit_hash, switch=True)
