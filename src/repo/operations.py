"""Operace, které repozitář mění: stage, commit, větve, pull a push.

Všechno jde přes příkazovou řádku Gitu (``repo.git``), stejně jako to dělá
uživatel v terminálu. Funkce běží v pracovním vlákně a widgetů se nedotýkají.

Chyby, které má uživatel pochopit, se hlásí výjimkou ``GitOperationError``
s klíčem překladu (``key``) a podrobnostmi z Gitu (``detail``). Text pro
uživatele z ní sestaví GUI, protože jazyk se může mezitím přepnout.

Síťové operace (``pull``, ``push``) dostávají prostředí ``env`` od volajícího:
přihlášení ke GitHubu řeší ``RepositoryManager._run_with_github_auth`` a tady
se o něm nerozhoduje. Chybu přihlášení proto nechávají projít jako
``GitCommandError``, aby ji ``_run_with_github_auth`` poznal a zkusil token.
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from git.exc import GitCommandError

from utils.logging_config import get_logger

logger = get_logger(__name__)

REMOTE_NAME = 'origin'

# Klíčová slova v chybě Gitu, podle kterých se pozná konkrétní situace
_OVERWRITE_KEYWORDS = ('would be overwritten', 'commit your changes or stash them')
_REJECTED_KEYWORDS = ('[rejected]', 'non-fast-forward', 'fetch first', 'failed to push some refs')
_AUTH_KEYWORDS = (
    'authentication', 'forbidden', '403', '401',
    'could not read', 'repository not found', 'terminal prompts disabled',
)


class GitOperationError(Exception):
    """Chyba operace, kterou má uživatel pochopit (klíč překladu + podrobnosti)."""

    def __init__(self, key: str, detail: str = ''):
        super().__init__(f"{key}: {detail}" if detail else key)
        self.key = key
        self.detail = detail


@dataclass(frozen=True)
class FileChange:
    """Jeden soubor z ``git status``.

    ``index`` a ``worktree`` jsou písmena z ``git status --porcelain``
    (X a Y): ``M`` změněný, ``A`` nový, ``D`` smazaný, ``R`` přejmenovaný,
    ``?`` nesledovaný, ``U`` v konfliktu, mezera = beze změny.
    """
    path: str
    index: str
    worktree: str
    orig_path: Optional[str] = None  # Původní jméno u přejmenování

    @property
    def is_untracked(self) -> bool:
        return self.index == '?'

    @property
    def is_conflicted(self) -> bool:
        return 'U' in (self.index, self.worktree) or (self.index, self.worktree) in (('A', 'A'), ('D', 'D'))

    @property
    def is_staged(self) -> bool:
        """Má změnu připravenou k commitu (v indexu)."""
        return self.index not in (' ', '?') and not self.is_conflicted

    @property
    def is_unstaged(self) -> bool:
        """Má změnu, která v indexu není (pracovní složka nebo nesledovaný soubor)."""
        return self.is_untracked or self.worktree != ' ' or self.is_conflicted

    @property
    def staged_kind(self) -> str:
        return self.index

    @property
    def unstaged_kind(self) -> str:
        return '?' if self.is_untracked else ('U' if self.is_conflicted else self.worktree)


@dataclass(frozen=True)
class UpstreamState:
    """Vztah aktuální větve k větvi na serveru (podle naposledy staženého stavu)."""
    branch: Optional[str]  # Aktuální větev; None při odpojeném HEAD
    upstream: Optional[str]  # Např. 'origin/main'; None, když větev upstream nemá
    ahead: int = 0  # Commity, které server ještě nemá (push)
    behind: int = 0  # Commity ze serveru, které tu ještě nejsou (pull)


@dataclass(frozen=True)
class PullResult:
    kind: str  # 'up_to_date', 'fast_forward', 'merged'
    commits: int = 0  # Kolik commitů přibylo z serveru


class GitOperations:
    """Měnící operace nad jedním repozitářem (GitPython ``Repo``)."""

    def __init__(self, repo):
        self.repo = repo
        self.git = repo.git

    # ------------------------------------------------------------------
    # Stav
    # ------------------------------------------------------------------

    def status(self) -> List[FileChange]:
        """Změněné soubory (``git status``), včetně nesledovaných ve všech podsložkách."""
        output = self.git.status('--porcelain=v1', '-z', '--untracked-files=all')
        return parse_porcelain(output)

    def current_branch(self) -> Optional[str]:
        """Jméno aktuální větve, None při odpojeném HEAD."""
        try:
            name = self.git.symbolic_ref('--quiet', '--short', 'HEAD')
        except GitCommandError:
            return None
        return name.strip() or None

    def has_commits(self) -> bool:
        try:
            self.git.rev_parse('--verify', '--quiet', 'HEAD^{commit}')
            return True
        except GitCommandError:
            return False

    def local_branches(self) -> List[str]:
        output = self.git.for_each_ref('--format=%(refname:short)', 'refs/heads')
        return sorted(line for line in output.splitlines() if line)

    def remote_branches(self) -> List[str]:
        """Větve na serveru bez předpony ``origin/`` (podle naposledy staženého stavu)."""
        prefix = f'refs/remotes/{REMOTE_NAME}/'
        output = self.git.for_each_ref('--format=%(refname)', prefix)
        names = []
        for line in output.splitlines():
            name = line[len(prefix):]
            if name and name != 'HEAD':
                names.append(name)
        return sorted(names)

    def remote_url(self) -> Optional[str]:
        try:
            return self.git.remote('get-url', REMOTE_NAME).strip() or None
        except GitCommandError:
            return None

    def upstream_state(self) -> UpstreamState:
        branch = self.current_branch()
        if branch is None:
            return UpstreamState(branch=None, upstream=None)
        upstream = self._upstream_of(branch)
        if upstream is None or not self.has_commits():
            return UpstreamState(branch=branch, upstream=upstream)
        try:
            counts = self.git.rev_list('--left-right', '--count', f'HEAD...{upstream}')
            ahead, behind = (int(value) for value in counts.split())
        except (GitCommandError, ValueError):
            return UpstreamState(branch=branch, upstream=upstream)
        return UpstreamState(branch=branch, upstream=upstream, ahead=ahead, behind=behind)

    def unpushed_count(self) -> int:
        """Commity místních větví, které nejsou na žádném serveru (po zavření dočasného klonu by zmizely)."""
        return self._count_args('--branches', '--not', '--remotes')

    def refs_at(self, commit: str) -> List[str]:
        """Větve, které ukazují na commit: místní jménem, ze serveru bez předpony ``origin/``."""
        output = self.git.for_each_ref('--points-at', commit, '--format=%(refname)',
                                       'refs/heads', f'refs/remotes/{REMOTE_NAME}')
        names = []
        remote_prefix = f'refs/remotes/{REMOTE_NAME}/'
        for ref in output.splitlines():
            if ref.startswith('refs/heads/'):
                name = ref[len('refs/heads/'):]
            elif ref.startswith(remote_prefix):
                name = ref[len(remote_prefix):]
            else:
                continue
            if name and name != 'HEAD' and name not in names:
                names.append(name)
        return names

    def _upstream_of(self, branch: str) -> Optional[str]:
        """Upstream větve, nebo ``origin/<branch>``, existuje-li (žák ho nemusí mít nastavený)."""
        try:
            name = self.git.rev_parse('--abbrev-ref', '--symbolic-full-name', f'{branch}@{{upstream}}')
            if name.strip():
                return name.strip()
        except GitCommandError:
            pass
        candidate = f'{REMOTE_NAME}/{branch}'
        if self._ref_exists(f'refs/remotes/{candidate}'):
            return candidate
        return None

    def _ref_exists(self, ref: str) -> bool:
        try:
            self.git.show_ref('--verify', '--quiet', ref)
            return True
        except GitCommandError:
            return False

    # ------------------------------------------------------------------
    # Stage a commit
    # ------------------------------------------------------------------

    def stage(self, paths: List[str]):
        """Připraví soubory ke commitu (i smazané a nesledované)."""
        if paths:
            self.git.add('-A', '--', *paths)

    def stage_all(self):
        self.git.add('-A')

    def unstage(self, paths: List[str]):
        """Vrátí soubory z indexu; pracovní složky se nedotkne."""
        if not paths:
            return
        if self.has_commits():
            self.git.restore('--staged', '--', *paths)
        else:
            # Bez prvního commitu není s čím index srovnat: soubory z něj jen vyřadit
            self.git.rm('--cached', '-r', '--quiet', '--', *paths)

    def unstage_all(self):
        staged = [change.path for change in self.status() if change.is_staged]
        self.unstage(staged)

    def identity(self) -> Optional[Tuple[str, str]]:
        """Jméno a e-mail, pod kterými Git commit zapíše; None, když identita chybí."""
        try:
            ident = self.git.var('GIT_AUTHOR_IDENT')
        except GitCommandError:
            return None
        # Tvar: "Jméno <email> 1700000000 +0100"
        if '<' not in ident or '>' not in ident:
            return None
        name = ident[:ident.index('<')].strip()
        email = ident[ident.index('<') + 1:ident.index('>')].strip()
        if not name or not email:
            return None
        return name, email

    def set_local_identity(self, name: str, email: str):
        """Zapíše jméno a e-mail jen do nastavení tohoto repozitáře (ne globálně)."""
        name = (name or '').strip()
        email = (email or '').strip()
        if not name or not email or '<' in name + email or '>' in name + email or '\n' in name + email:
            raise GitOperationError('identity_invalid')
        self.git.config('--local', 'user.name', name)
        self.git.config('--local', 'user.email', email)

    def commit(self, message: str) -> str:
        """Vytvoří commit z připravených souborů a vrátí jeho hash."""
        message = (message or '').strip()
        if not message:
            raise GitOperationError('commit_empty_message')
        changes = self.status()
        if any(change.is_conflicted for change in changes):
            raise GitOperationError('commit_conflicts')
        if not any(change.is_staged for change in changes):
            raise GitOperationError('commit_nothing_staged')
        if self.identity() is None:
            raise GitOperationError('identity_missing')
        try:
            self.git.commit('--quiet', '-m', message)
        except GitCommandError as e:
            raise GitOperationError('commit_failed', _git_detail(e)) from e
        return self.git.rev_parse('HEAD').strip()

    # ------------------------------------------------------------------
    # Větve
    # ------------------------------------------------------------------

    def validate_branch_name(self, name: str) -> str:
        name = (name or '').strip()
        if not name:
            raise GitOperationError('branch_name_empty')
        try:
            self.git.check_ref_format('--branch', name)
        except GitCommandError:
            raise GitOperationError('branch_name_invalid', name)
        if name == 'HEAD' or name.startswith('-'):
            raise GitOperationError('branch_name_invalid', name)
        if self._ref_exists(f'refs/heads/{name}'):
            raise GitOperationError('branch_exists', name)
        return name

    def create_branch(self, name: str, start_point: Optional[str] = None, switch: bool = True):
        """Založí větev na ``start_point`` (výchozí HEAD) a případně se na ni přepne."""
        name = self.validate_branch_name(name)
        if not self.has_commits():
            raise GitOperationError('branch_no_commits')
        start = start_point or 'HEAD'
        if switch:
            try:
                self.git.switch('--quiet', '--no-track', '-c', name, start)
            except GitCommandError as e:
                raise _switch_error(e, name) from e
        else:
            try:
                self.git.branch('--no-track', name, start)
            except GitCommandError as e:
                raise GitOperationError('branch_create_failed', _git_detail(e)) from e

    def switch_branch(self, name: str):
        """Přepne na místní větev, nebo na větev ze serveru (založí místní se sledováním)."""
        if self._ref_exists(f'refs/heads/{name}'):
            args = ['--quiet', name]
        elif self._ref_exists(f'refs/remotes/{REMOTE_NAME}/{name}'):
            args = ['--quiet', '--track', '-c', name, f'{REMOTE_NAME}/{name}']
        else:
            raise GitOperationError('branch_not_found', name)
        if any(change.is_conflicted for change in self.status()):
            raise GitOperationError('switch_conflicts')
        try:
            self.git.switch(*args)
        except GitCommandError as e:
            raise _switch_error(e, name) from e

    # ------------------------------------------------------------------
    # Síť (env dodává volající, viz docstring modulu)
    # ------------------------------------------------------------------

    def fetch(self, env: Dict[str, str]):
        self.git.fetch('--prune', REMOTE_NAME, env=env)

    def pull(self, env: Dict[str, str]) -> PullResult:
        """Stáhne a začlení změny aktuální větve ze serveru.

        Napřed fast-forward; rozešla-li se větev se serverem, sloučení
        (merge commit). Skončí-li sloučení konfliktem, zruší se a repozitář
        zůstane jako před pullem.
        """
        branch = self.current_branch()
        if branch is None:
            raise GitOperationError('pull_detached')
        if any(change.is_conflicted for change in self.status()):
            raise GitOperationError('pull_conflicts_present')

        self.fetch(env)

        upstream = self._upstream_of(branch)
        if upstream is None:
            raise GitOperationError('pull_no_upstream', branch)

        if not self.has_commits():
            # Prázdná místní větev: jen ji posunout na stav serveru
            try:
                self.git.merge('--ff-only', '--quiet', upstream)
            except GitCommandError as e:
                raise _merge_error(e) from e
            return PullResult('fast_forward', self._count(upstream))

        behind = self._count(f'HEAD..{upstream}')
        if behind == 0:
            return PullResult('up_to_date')
        ahead = self._count(f'{upstream}..HEAD')

        if ahead == 0:
            try:
                self.git.merge('--ff-only', '--quiet', upstream)
            except GitCommandError as e:
                raise _merge_error(e) from e
            return PullResult('fast_forward', behind)

        if self.identity() is None:
            raise GitOperationError('identity_missing')
        try:
            self.git.merge('--no-edit', '--no-ff', '--quiet', upstream)
        except GitCommandError as e:
            if self._merge_in_progress():
                self._abort_merge()
                raise GitOperationError('pull_conflict', _conflict_files(e)) from e
            raise _merge_error(e) from e
        return PullResult('merged', behind)

    def push(self, env: Dict[str, str]) -> Optional[str]:
        """Pošle aktuální větev na server; bez upstreamu ho nastaví.

        Returns:
            Upstream, který se nastavil (None, když už nastavený byl)
        """
        branch = self.current_branch()
        if branch is None:
            raise GitOperationError('push_detached')
        if not self.has_commits():
            raise GitOperationError('push_no_commits')
        if self.remote_url() is None:
            raise GitOperationError('push_no_remote')

        has_upstream = True
        try:
            self.git.rev_parse('--abbrev-ref', '--symbolic-full-name', f'{branch}@{{upstream}}')
        except GitCommandError:
            has_upstream = False

        args = ['--porcelain', REMOTE_NAME, f'refs/heads/{branch}:refs/heads/{branch}']
        if not has_upstream:
            args.insert(0, '--set-upstream')
        try:
            self.git.push(*args, env=env)
        except GitCommandError as e:
            text = _git_detail(e).lower()
            if any(keyword in text for keyword in _AUTH_KEYWORDS):
                raise  # Přihlášení řeší volající
            if any(keyword in text for keyword in _REJECTED_KEYWORDS):
                raise GitOperationError('push_rejected', branch) from e
            raise GitOperationError('push_failed', _git_detail(e)) from e
        return None if has_upstream else f'{REMOTE_NAME}/{branch}'

    # ------------------------------------------------------------------

    def _count(self, revision_range: str) -> int:
        try:
            return int(self.git.rev_list('--count', revision_range).strip() or 0)
        except (GitCommandError, ValueError):
            return 0

    def _count_args(self, *args) -> int:
        try:
            return int(self.git.rev_list('--count', *args).strip() or 0)
        except (GitCommandError, ValueError):
            return 0

    def _merge_in_progress(self) -> bool:
        return self._git_path_exists('MERGE_HEAD')

    def _git_path_exists(self, name: str) -> bool:
        try:
            path = self.git.rev_parse('--git-path', name).strip()
        except GitCommandError:
            return False
        if not os.path.isabs(path):
            path = os.path.join(self.repo.working_tree_dir, path)
        return os.path.exists(path)

    def _abort_merge(self):
        try:
            self.git.merge('--abort')
        except GitCommandError as e:
            logger.warning(f"Failed to abort merge: {_git_detail(e)}")


def parse_porcelain(output: str) -> List[FileChange]:
    """Rozebere výstup ``git status --porcelain=v1 -z``."""
    changes = []
    entries = output.split('\0') if output else []
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        index, worktree, path = entry[0], entry[1], entry[3:]
        orig_path = None
        if index in ('R', 'C') or worktree in ('R', 'C'):
            # U přejmenování následuje původní jméno jako další položka
            if i < len(entries):
                orig_path = entries[i]
                i += 1
        changes.append(FileChange(path=path, index=index, worktree=worktree, orig_path=orig_path))
    return changes


def _git_detail(error: GitCommandError) -> str:
    stderr = getattr(error, 'stderr', '') or ''
    stdout = getattr(error, 'stdout', '') or ''
    text = f"{stderr}\n{stdout}".strip()
    # GitPython obaluje výstup do "stderr: '...'"
    for prefix in ("stderr: '", "stdout: '"):
        text = text.replace(prefix, '')
    return text.strip().strip("'").strip() or str(error)


def _switch_error(error: GitCommandError, name: str) -> GitOperationError:
    detail = _git_detail(error)
    if any(keyword in detail.lower() for keyword in _OVERWRITE_KEYWORDS):
        return GitOperationError('switch_local_changes', _listed_files(detail))
    return GitOperationError('switch_failed', detail)


def _merge_error(error: GitCommandError) -> GitOperationError:
    detail = _git_detail(error)
    if any(keyword in detail.lower() for keyword in _OVERWRITE_KEYWORDS):
        return GitOperationError('pull_local_changes', _listed_files(detail))
    return GitOperationError('pull_failed', detail)


def _listed_files(detail: str) -> str:
    """Soubory, které Git vypisuje odsazené tabulátorem (např. u kolize se změnami)."""
    files = [line.strip() for line in detail.splitlines() if line.startswith('\t')]
    return '\n'.join(files) if files else detail


def _conflict_files(error: GitCommandError) -> str:
    detail = _git_detail(error)
    files = []
    for line in detail.splitlines():
        marker = 'Merge conflict in '
        if marker in line:
            files.append(line.split(marker, 1)[1].strip())
    return '\n'.join(files) if files else detail
