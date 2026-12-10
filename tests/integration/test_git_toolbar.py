"""Lišta operací a dialogy ve skutečném okně nad skutečnými repozitáři.

Okno je skutečné ``MainWindow`` (skryté), repozitář se otevírá stejně jako
přetažením složky a operace běží ve vláknech jako v aplikaci. Remote je holý
repozitář v dočasné složce, takže pull a push jdou bez sítě a bez přihlášení.
"""

import functools
import subprocess
import time
from unittest.mock import patch

import pytest

NO_COMMIT = None


@pytest.fixture(autouse=True)
def isolated_git_config(tmp_path, monkeypatch):
    empty = tmp_path / 'empty-gitconfig'
    empty.write_text('')
    monkeypatch.setenv('GIT_CONFIG_GLOBAL', str(empty))
    monkeypatch.setenv('GIT_CONFIG_NOSYSTEM', '1')
    for name in ('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL', 'GIT_COMMITTER_NAME',
                 'GIT_COMMITTER_EMAIL', 'EMAIL'):
        monkeypatch.delenv(name, raising=False)


def git(path, *args) -> str:
    result = subprocess.run(['git', *args], cwd=path, check=True, capture_output=True,
                            text=True, encoding='utf-8')
    return result.stdout.strip()


def configure(path, name='Student'):
    git(path, 'config', 'commit.gpgsign', 'false')
    git(path, 'config', 'user.useConfigOnly', 'true')
    if name:
        git(path, 'config', 'user.name', name)
        git(path, 'config', 'user.email', f'{name.lower()}@example.com')


@pytest.fixture
def pair(tmp_path):
    remote = tmp_path / 'remote.git'
    git(tmp_path, 'init', '-q', '--bare', '-b', 'main', str(remote))
    seed = tmp_path / 'seed'
    seed.mkdir()
    git(seed, 'init', '-q', '-b', 'main')
    configure(seed)
    (seed / 'README.md').write_text('ahoj\n', encoding='utf-8')
    git(seed, 'add', '.')
    git(seed, 'commit', '-q', '-m', 'Začátek')
    git(seed, 'remote', 'add', 'origin', str(remote))
    git(seed, 'push', '-q', '-u', 'origin', 'main')
    work = tmp_path / 'work'
    git(tmp_path, 'clone', '-q', str(remote), str(work))
    configure(work, name=None)
    return remote, seed, work


@pytest.fixture
def window(tmp_path, monkeypatch):
    import gui.main_window as main_window_module
    from gui.repo_manager import RepositoryManager
    temp = tmp_path / 'temp'
    temp.mkdir()
    monkeypatch.setattr(main_window_module, 'RepositoryManager',
                        functools.partial(RepositoryManager, temp_base_dir=str(temp)))
    # Remote je v testu místní cesta, kterou kontrola povolených hostů (správně) odmítá
    monkeypatch.setattr('gui.git_actions.is_trusted_git_url', lambda url: True)
    # Modální hláška by test zablokovala: chyby se jen zaznamenají (test je může přepsat patchem)
    errors = []
    monkeypatch.setattr('tkinter.messagebox.showerror', lambda *a, **k: errors.append(a))
    monkeypatch.setattr('tkinter.messagebox.showwarning', lambda *a, **k: errors.append(a))
    window = main_window_module.MainWindow()
    window.errors = errors
    window.root.withdraw()
    yield window
    try:
        window.repo_manager.close_repository()
        window.repo_manager._cleanup_temp_clones()
    finally:
        window.root.destroy()


def run_loop(window, ms=50):
    """Krátce spustí mainloop: jen v ní Tkinter přijme ``after`` z pracovního vlákna."""
    window.root.after(ms, window.root.quit)
    window.root.mainloop()


def pump(window, condition, timeout=30.0):
    end = time.time() + timeout
    while time.time() < end:
        run_loop(window)
        if condition():
            return True
    raise AssertionError('Podmínka se nesplnila včas')


def idle(window):
    """Počká, až doběhne operace i načtení grafu a stav lišty."""
    pump(window, lambda: not window.git_toolbar.actions.busy)
    run_loop(window, 1000)
    pump(window, lambda: not window.git_toolbar.actions.busy)


def open_repo(window, path):
    window.repo_manager.on_repository_selected(str(path))
    pump(window, lambda: window.repo_manager.git_repo is not None)
    pump(window, lambda: window.git_toolbar.state is not None)


def test_commit_and_push_through_dialog(window, pair):
    remote, _, work = pair
    (work / 'nový.txt').write_text('obsah\n', encoding='utf-8')
    open_repo(window, work)
    toolbar = window.git_toolbar
    assert toolbar.state['changes'] == 1
    assert toolbar.changes_button.cget('text').endswith('(1)')
    assert toolbar.state['branch'] == 'main'

    toolbar.open_changes()
    dialog = toolbar.changes_dialog
    pump(window, lambda: dialog.unstaged)
    assert dialog.identity is None
    dialog.stage_all()
    pump(window, lambda: dialog.staged and not dialog.unstaged)

    # Autor chybí: dialog commitu si ho vyžádá a zapíše jen do repozitáře
    dialog.message.insert('1.0', 'Přidán nový soubor')
    with patch('gui.changes_dialog.IdentityDialog') as identity_dialog:
        identity_dialog.return_value.show.return_value = ('Jana Nováková', 'jana@example.com')
        dialog.commit()
        pump(window, lambda: not dialog.staged and dialog.identity is not None
             and git(work, 'log', '-1', '--format=%s') == 'Přidán nový soubor')
    assert git(work, 'log', '-1', '--format=%an') == 'Jana Nováková'
    assert git(work, 'config', '--local', 'user.email') == 'jana@example.com'
    idle(window)
    assert toolbar.state['ahead'] == 1
    assert toolbar.push_button.cget('text') == 'Push ↑1'

    toolbar.actions.push()
    idle(window)
    assert window.errors == []
    assert git(remote, 'rev-parse', 'main') == git(work, 'rev-parse', 'HEAD')
    pump(window, lambda: toolbar.state['ahead'] == 0)


def test_pull_and_branch_switch(window, pair):
    _, seed, work = pair
    configure(work)
    (seed / 'z-serveru.txt').write_text('x\n', encoding='utf-8')
    git(seed, 'add', '.')
    git(seed, 'commit', '-q', '-m', 'Ze serveru')
    git(seed, 'switch', '-q', '-c', 'tymova')
    git(seed, 'push', '-q', 'origin', 'main', 'tymova')

    open_repo(window, work)
    toolbar = window.git_toolbar
    toolbar.actions.pull()
    idle(window)
    assert (work / 'z-serveru.txt').exists()

    # Větev, která je jen na serveru, nabídne dialog větví a přepnutí ji založí
    toolbar.open_branches()
    dialog = toolbar.branch_dialog
    pump(window, lambda: dialog.entries)
    names = [name for name, _ in dialog.entries]
    assert names[0] == 'main' and 'tymova' in names
    dialog.listbox.selection_set(names.index('tymova'))
    dialog.switch_selected()
    idle(window)
    assert git(work, 'branch', '--show-current') == 'tymova'
    pump(window, lambda: toolbar.state['branch'] == 'tymova')


def test_create_branch_from_older_commit(window, pair):
    _, _, work = pair
    configure(work)
    first = git(work, 'rev-parse', 'HEAD')
    (work / 'b.txt').write_text('b\n', encoding='utf-8')
    git(work, 'add', '.')
    git(work, 'commit', '-q', '-m', 'Druhý')
    open_repo(window, work)

    with patch('gui.ui_components.git_toolbar.simpledialog.askstring', return_value='oprava'):
        window.git_toolbar.new_branch_at(first)
    idle(window)
    assert git(work, 'branch', '--show-current') == 'oprava'
    assert git(work, 'rev-parse', 'HEAD') == first
    # Na commit ukazuje i origin/main: v menu se nabídne přepnutí na main
    assert window.git_toolbar._branches_at(first) == ['oprava', 'main']


def test_operation_error_is_shown(window, pair):
    _, seed, work = pair
    configure(work)
    (seed / 'README.md').write_text('server\n', encoding='utf-8')
    git(seed, 'commit', '-q', '-am', 'Server')
    git(seed, 'push', '-q', 'origin', 'main')
    (work / 'README.md').write_text('moje\n', encoding='utf-8')
    git(work, 'commit', '-q', '-am', 'Moje')
    open_repo(window, work)

    with patch('gui.main_window.messagebox.showerror') as showerror:
        window.git_toolbar.actions.push()
        idle(window)
    assert showerror.called
    assert 'Pull' in showerror.call_args[0][1]

    with patch('gui.main_window.messagebox.showerror') as showerror:
        window.git_toolbar.actions.pull()
        idle(window)
    assert 'README.md' in showerror.call_args[0][1]
    assert git(work, 'status', '--porcelain') == ''


def test_closing_temp_clone_with_unpushed_commit_asks(window, pair):
    _, _, work = pair
    configure(work)
    open_repo(window, work)
    rm = window.repo_manager
    rm.is_cloned_repo = True  # Jako by šlo o dočasný klon z URL
    assert window.confirm_discard_temp_clone() is True

    (work / 'c.txt').write_text('c\n', encoding='utf-8')
    git(work, 'add', '.')
    git(work, 'commit', '-q', '-m', 'Nenahraný')
    with patch('gui.main_window.messagebox.askyesno', return_value=False) as ask:
        assert window.confirm_discard_temp_clone() is False
    assert '1' in ask.call_args[0][1]
    rm.is_cloned_repo = False


def test_clone_into_chosen_folder_stays_after_close(window, pair, tmp_path):
    remote, _, _ = pair
    parent = tmp_path / 'moje-projekty'
    parent.mkdir()
    rm = window.repo_manager
    rm.clone_repository(str(remote), str(parent))
    pump(window, lambda: rm.git_repo is not None)
    target = parent / 'remote'
    assert (target / '.git').is_dir()
    assert rm.is_cloned_repo is False and rm.temp_clones == []
    assert rm.git_repo.repo_path == str(target)

    # Trvalý klon se při zavření neptá a nemaže
    (target / 'rozpracováno.txt').write_text('x\n', encoding='utf-8')
    assert window.confirm_discard_temp_clone() is True
    window.show_repository_selection()
    assert (target / 'rozpracováno.txt').exists()


def test_clone_into_nonempty_folder_is_refused(window, pair, tmp_path):
    remote, _, _ = pair
    parent = tmp_path / 'p'
    (parent / 'remote').mkdir(parents=True)
    (parent / 'remote' / 'cizí.txt').write_text('x', encoding='utf-8')
    window.repo_manager.clone_repository(str(remote), str(parent))
    assert window.errors and 'cizí.txt' not in str(window.errors)
    assert sorted(p.name for p in (parent / 'remote').iterdir()) == ['cizí.txt']


def test_url_dialog_passes_clone_folder(tmp_path):
    from unittest.mock import MagicMock
    from gui.drag_drop import DragDropFrame
    frame = MagicMock()
    frame._is_git_url.return_value = True
    callback = MagicMock()
    frame.on_drop_callback = callback
    DragDropFrame.process_url(frame, 'https://github.com/a/b.git', str(tmp_path))
    callback.assert_called_once_with('https://github.com/a/b.git', str(tmp_path))
    assert DragDropFrame.last_clone_parent == str(tmp_path)
    DragDropFrame.last_clone_parent = None

    callback.reset_mock()
    DragDropFrame.process_url(frame, 'https://github.com/a/b.git')
    callback.assert_called_once_with('https://github.com/a/b.git')
