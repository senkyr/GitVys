"""Operace, které repozitář mění (repo/operations.py), nad skutečnými repozitáři.

Remote je holý repozitář v dočasné složce, takže pull a push běží bez sítě.
Konfigurace uživatele je odstíněná (GIT_CONFIG_GLOBAL na prázdný soubor),
aby testy nezávisely na stroji a nic na něm nezměnily.
"""

import os
import subprocess

import pytest
from git import Repo

from repo.operations import GitOperationError, GitOperations, parse_porcelain

NO_AUTH_ENV = {'GIT_TERMINAL_PROMPT': '0'}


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


def make_repo(path, identity=True):
    path.mkdir()
    git(path, 'init', '-q', '-b', 'main')
    git(path, 'config', 'commit.gpgsign', 'false')
    # Bez identity v nastavení by Git na Windows/Linuxu odvodil jméno ze systému
    git(path, 'config', 'user.useConfigOnly', 'true')
    if identity:
        git(path, 'config', 'user.name', 'Student')
        git(path, 'config', 'user.email', 'student@example.com')
    return path


def write(path, name, text):
    file = path / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding='utf-8')


def commit_file(path, name, text, message):
    write(path, name, text)
    git(path, 'add', name)
    git(path, 'commit', '-q', '-m', message)


def ops(path) -> GitOperations:
    return GitOperations(Repo(str(path)))


@pytest.fixture
def remote_pair(tmp_path):
    """Holý remote s jedním commitem a dva klony (dva žáci)."""
    remote = tmp_path / 'remote.git'
    git(tmp_path, 'init', '-q', '--bare', '-b', 'main', str(remote))
    seed = make_repo(tmp_path / 'seed')
    commit_file(seed, 'README.md', 'ahoj\n', 'Začátek')
    git(seed, 'remote', 'add', 'origin', str(remote))
    git(seed, 'push', '-q', '-u', 'origin', 'main')

    clones = []
    for name in ('anna', 'petr'):
        clone = tmp_path / name
        git(tmp_path, 'clone', '-q', str(remote), str(clone))
        git(clone, 'config', 'commit.gpgsign', 'false')
        git(clone, 'config', 'user.useConfigOnly', 'true')
        git(clone, 'config', 'user.name', name.capitalize())
        git(clone, 'config', 'user.email', f'{name}@example.com')
        clones.append(clone)
    return remote, clones[0], clones[1]


# ----------------------------------------------------------------------
# Stav a stage
# ----------------------------------------------------------------------

def test_parse_porcelain_handles_rename_and_spaces():
    output = 'R  nový název.txt\0starý.txt\0 M src/a b.py\0?? složka/x.txt\0'
    changes = parse_porcelain(output)
    assert [c.path for c in changes] == ['nový název.txt', 'src/a b.py', 'složka/x.txt']
    assert changes[0].orig_path == 'starý.txt'
    assert changes[0].is_staged and not changes[0].is_unstaged
    assert changes[1].is_unstaged and not changes[1].is_staged
    assert changes[2].is_untracked and changes[2].unstaged_kind == '?'


def test_stage_unstage_and_commit(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    write(repo, 'a.txt', 'a2\n')
    write(repo, 'nová složka/b.txt', 'b\n')
    o = ops(repo)

    status = {c.path: c for c in o.status()}
    assert set(status) == {'a.txt', 'nová složka/b.txt'}
    assert not any(c.is_staged for c in status.values())

    o.stage(['nová složka/b.txt'])
    status = {c.path: c for c in o.status()}
    assert status['nová složka/b.txt'].is_staged
    assert status['a.txt'].is_unstaged and not status['a.txt'].is_staged

    o.unstage(['nová složka/b.txt'])
    assert not any(c.is_staged for c in o.status())

    o.stage_all()
    head = o.commit('Druhý commit\n\nS popisem a „uvozovkami“')
    assert git(repo, 'rev-parse', 'HEAD') == head
    assert o.status() == []
    assert git(repo, 'log', '-1', '--format=%B').startswith('Druhý commit\n\nS popisem a „uvozovkami“')


def test_commit_only_staged_files(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    write(repo, 'a.txt', 'a2\n')
    write(repo, 'b.txt', 'b\n')
    o = ops(repo)
    o.stage(['b.txt'])
    o.commit('jen b')
    remaining = {c.path for c in o.status()}
    assert remaining == {'a.txt'}


def test_stage_deleted_file(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    os.remove(repo / 'a.txt')
    o = ops(repo)
    o.stage(['a.txt'])
    [change] = o.status()
    assert change.is_staged and change.staged_kind == 'D'
    o.commit('smazáno')
    assert 'a.txt' not in git(repo, 'ls-files')


def test_first_commit_in_empty_repo_and_unstage_without_head(tmp_path):
    repo = make_repo(tmp_path / 'r')
    write(repo, 'a.txt', 'a\n')
    o = ops(repo)
    assert not o.has_commits()
    o.stage(['a.txt'])
    o.unstage(['a.txt'])
    assert o.status()[0].is_untracked
    o.stage_all()
    o.commit('první')
    assert o.has_commits()


@pytest.mark.parametrize('message', ['', '   \n  '])
def test_commit_refuses_empty_message(tmp_path, message):
    repo = make_repo(tmp_path / 'r')
    write(repo, 'a.txt', 'a\n')
    o = ops(repo)
    o.stage_all()
    with pytest.raises(GitOperationError) as info:
        o.commit(message)
    assert info.value.key == 'commit_empty_message'


def test_commit_refuses_nothing_staged(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    write(repo, 'a.txt', 'a2\n')
    with pytest.raises(GitOperationError) as info:
        ops(repo).commit('nic')
    assert info.value.key == 'commit_nothing_staged'


def test_identity_missing_and_set_locally(tmp_path):
    repo = make_repo(tmp_path / 'r', identity=False)
    write(repo, 'a.txt', 'a\n')
    o = ops(repo)
    o.stage_all()
    assert o.identity() is None
    with pytest.raises(GitOperationError) as info:
        o.commit('první')
    assert info.value.key == 'identity_missing'

    o.set_local_identity('Jana Nováková', 'jana@example.com')
    assert o.identity() == ('Jana Nováková', 'jana@example.com')
    o.commit('první')
    assert git(repo, 'log', '-1', '--format=%an <%ae>') == 'Jana Nováková <jana@example.com>'
    # Jen v repozitáři, ne globálně
    assert git(repo, 'config', '--local', 'user.name') == 'Jana Nováková'
    assert (tmp_path / 'empty-gitconfig').read_text() == ''


@pytest.mark.parametrize('name,email', [('', 'a@b.cz'), ('Jana', ''), ('Ja<na', 'a@b.cz')])
def test_identity_invalid(tmp_path, name, email):
    repo = make_repo(tmp_path / 'r')
    with pytest.raises(GitOperationError) as info:
        ops(repo).set_local_identity(name, email)
    assert info.value.key == 'identity_invalid'


# ----------------------------------------------------------------------
# Větve
# ----------------------------------------------------------------------

def test_create_and_switch_branch(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    first = git(repo, 'rev-parse', 'HEAD')
    commit_file(repo, 'b.txt', 'b\n', 'druhý')
    o = ops(repo)

    o.create_branch('feature/login')
    assert o.current_branch() == 'feature/login'

    o.create_branch('oprava', start_point=first, switch=False)
    assert o.current_branch() == 'feature/login'
    assert git(repo, 'rev-parse', 'oprava') == first

    o.switch_branch('oprava')
    assert o.current_branch() == 'oprava'
    assert not (repo / 'b.txt').exists()
    assert o.local_branches() == ['feature/login', 'main', 'oprava']


@pytest.mark.parametrize('name,key', [
    ('', 'branch_name_empty'),
    ('s mezerou', 'branch_name_invalid'),
    ('a..b', 'branch_name_invalid'),
    ('-x', 'branch_name_invalid'),
    ('main', 'branch_exists'),
])
def test_invalid_branch_names(tmp_path, name, key):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    with pytest.raises(GitOperationError) as info:
        ops(repo).create_branch(name)
    assert info.value.key == key


def test_create_branch_without_commits(tmp_path):
    repo = make_repo(tmp_path / 'r')
    with pytest.raises(GitOperationError) as info:
        ops(repo).create_branch('nova')
    assert info.value.key == 'branch_no_commits'


def test_switch_keeps_uncommitted_changes_that_do_not_collide(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    git(repo, 'branch', 'druha')
    write(repo, 'a.txt', 'rozpracováno\n')
    o = ops(repo)
    o.switch_branch('druha')
    assert o.current_branch() == 'druha'
    assert (repo / 'a.txt').read_text(encoding='utf-8') == 'rozpracováno\n'


def test_switch_refused_when_local_changes_would_be_overwritten(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    git(repo, 'switch', '-q', '-c', 'druha')
    commit_file(repo, 'a.txt', 'na druhé\n', 'změna na druhé')
    git(repo, 'switch', '-q', 'main')
    write(repo, 'a.txt', 'rozpracováno\n')
    o = ops(repo)
    with pytest.raises(GitOperationError) as info:
        o.switch_branch('druha')
    assert info.value.key == 'switch_local_changes'
    assert 'a.txt' in info.value.detail
    assert o.current_branch() == 'main'
    assert (repo / 'a.txt').read_text(encoding='utf-8') == 'rozpracováno\n'


def test_switch_to_branch_that_exists_only_on_remote(remote_pair):
    _, anna, petr = remote_pair
    git(anna, 'switch', '-q', '-c', 'anna-vetev')
    commit_file(anna, 'anna.txt', 'a\n', 'Anna')
    git(anna, 'push', '-q', '-u', 'origin', 'anna-vetev')

    o = ops(petr)
    o.fetch(NO_AUTH_ENV)
    assert 'anna-vetev' in o.remote_branches()
    o.switch_branch('anna-vetev')
    assert o.current_branch() == 'anna-vetev'
    assert o.upstream_state().upstream == 'origin/anna-vetev'


def test_switch_unknown_branch(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    with pytest.raises(GitOperationError) as info:
        ops(repo).switch_branch('neni')
    assert info.value.key == 'branch_not_found'


# ----------------------------------------------------------------------
# Pull a push
# ----------------------------------------------------------------------

def test_push_then_pull_fast_forward(remote_pair):
    remote, anna, petr = remote_pair
    commit_file(anna, 'a.txt', 'a\n', 'Anna 1')
    a = ops(anna)
    assert a.upstream_state().ahead == 1
    a.push(NO_AUTH_ENV)
    assert git(remote, 'rev-parse', 'main') == git(anna, 'rev-parse', 'HEAD')
    assert a.upstream_state().ahead == 0

    p = ops(petr)
    result = p.pull(NO_AUTH_ENV)
    assert result.kind == 'fast_forward' and result.commits == 1
    assert (petr / 'a.txt').exists()
    assert p.pull(NO_AUTH_ENV).kind == 'up_to_date'


def test_push_new_branch_sets_upstream(remote_pair):
    remote, anna, _ = remote_pair
    a = ops(anna)
    a.create_branch('nova')
    commit_file(anna, 'n.txt', 'n\n', 'na nové')
    assert a.upstream_state().upstream is None
    assert a.push(NO_AUTH_ENV) == 'origin/nova'
    assert git(remote, 'rev-parse', 'nova') == git(anna, 'rev-parse', 'HEAD')
    assert a.upstream_state().upstream == 'origin/nova'


def test_push_rejected_when_remote_is_ahead(remote_pair):
    _, anna, petr = remote_pair
    commit_file(anna, 'a.txt', 'a\n', 'Anna')
    ops(anna).push(NO_AUTH_ENV)
    commit_file(petr, 'p.txt', 'p\n', 'Petr')
    with pytest.raises(GitOperationError) as info:
        ops(petr).push(NO_AUTH_ENV)
    assert info.value.key == 'push_rejected'


def test_pull_merges_diverged_branch_without_conflict(remote_pair):
    remote, anna, petr = remote_pair
    commit_file(anna, 'a.txt', 'a\n', 'Anna')
    ops(anna).push(NO_AUTH_ENV)
    commit_file(petr, 'p.txt', 'p\n', 'Petr')
    p = ops(petr)
    result = p.pull(NO_AUTH_ENV)
    assert result.kind == 'merged'
    assert len(git(petr, 'log', '-1', '--format=%P').split()) == 2
    assert (petr / 'a.txt').exists() and (petr / 'p.txt').exists()
    p.push(NO_AUTH_ENV)
    assert git(remote, 'rev-parse', 'main') == git(petr, 'rev-parse', 'HEAD')


def test_pull_conflict_is_aborted(remote_pair):
    _, anna, petr = remote_pair
    commit_file(anna, 'README.md', 'Anna\n', 'Anna mění README')
    ops(anna).push(NO_AUTH_ENV)
    commit_file(petr, 'README.md', 'Petr\n', 'Petr mění README')
    before = git(petr, 'rev-parse', 'HEAD')
    p = ops(petr)
    with pytest.raises(GitOperationError) as info:
        p.pull(NO_AUTH_ENV)
    assert info.value.key == 'pull_conflict'
    assert 'README.md' in info.value.detail
    assert git(petr, 'rev-parse', 'HEAD') == before
    assert p.status() == []
    assert (petr / 'README.md').read_text(encoding='utf-8') == 'Petr\n'


def test_pull_refused_when_local_changes_would_be_overwritten(remote_pair):
    _, anna, petr = remote_pair
    commit_file(anna, 'README.md', 'Anna\n', 'Anna mění README')
    ops(anna).push(NO_AUTH_ENV)
    write(petr, 'README.md', 'rozpracováno\n')
    with pytest.raises(GitOperationError) as info:
        ops(petr).pull(NO_AUTH_ENV)
    assert info.value.key == 'pull_local_changes'
    assert (petr / 'README.md').read_text(encoding='utf-8') == 'rozpracováno\n'


def test_pull_without_upstream(remote_pair):
    _, anna, _ = remote_pair
    a = ops(anna)
    a.create_branch('jen-moje')
    with pytest.raises(GitOperationError) as info:
        a.pull(NO_AUTH_ENV)
    assert info.value.key == 'pull_no_upstream'


def test_pull_and_push_refused_on_detached_head(remote_pair):
    _, anna, _ = remote_pair
    git(anna, 'checkout', '-q', '--detach', 'HEAD')
    a = ops(anna)
    with pytest.raises(GitOperationError) as info:
        a.pull(NO_AUTH_ENV)
    assert info.value.key == 'pull_detached'
    with pytest.raises(GitOperationError) as info:
        a.push(NO_AUTH_ENV)
    assert info.value.key == 'push_detached'


def test_push_without_remote(tmp_path):
    repo = make_repo(tmp_path / 'r')
    commit_file(repo, 'a.txt', 'a\n', 'první')
    with pytest.raises(GitOperationError) as info:
        ops(repo).push(NO_AUTH_ENV)
    assert info.value.key == 'push_no_remote'


def test_upstream_state_counts_behind_after_fetch(remote_pair):
    _, anna, petr = remote_pair
    commit_file(anna, 'a.txt', 'a\n', 'Anna 1')
    commit_file(anna, 'b.txt', 'b\n', 'Anna 2')
    ops(anna).push(NO_AUTH_ENV)
    p = ops(petr)
    p.fetch(NO_AUTH_ENV)
    state = p.upstream_state()
    assert (state.branch, state.upstream, state.ahead, state.behind) == ('main', 'origin/main', 0, 2)
