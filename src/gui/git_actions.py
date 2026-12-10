"""Spouštění operací, které repozitář mění (stage, commit, větve, pull, push).

Operace běží v pracovním vlákně nad vlastní instancí ``Repo`` (načítání grafu
může ve stejnou chvíli číst repozitář přes svou instanci). Výsledek se do
hlavního vlákna předá přes ``RepositoryManager._post``; po operaci, která
mění historii nebo pracovní složku, se graf načte znovu.

Pull a push jdou přes ``RepositoryManager._run_with_github_auth`` stejně jako
klon a fetch: o přístupu ke GitHubu rozhoduje jen přihlášení v aplikaci.
"""

import threading
from typing import Callable, Optional

from auth.git_credentials import is_trusted_git_url, redact_secrets
from repo.operations import GitOperationError, GitOperations
from utils.logging_config import get_logger
from utils.translations import t

logger = get_logger(__name__)

# Chyba pushe s tokenem, kterou nevyřeší nové přihlášení (uživatel nemá do repozitáře zápis)
_DENIED_KEYWORDS = ('permission to', 'denied to', 'write access to repository not granted')


def describe_error(error: Exception) -> str:
    """Text chyby pro uživatele (v aktuálním jazyce, bez tajemství)."""
    if isinstance(error, GitOperationError):
        key = f'op_{error.key}'
        template = t(key)
        if '{}' in template:
            text = t(key, error.detail)
        elif error.detail:
            text = f"{template}\n\n{error.detail}"
        else:
            text = template
        return redact_secrets(text)
    return redact_secrets(str(error))


class GitActions:
    """Operace nad otevřeným repozitářem pro GUI (volat z hlavního vlákna)."""

    def __init__(self, repo_manager):
        self.rm = repo_manager
        self.busy = False
        self._listeners = []  # Volá se při změně busy (zapnutí/vypnutí tlačítek)

    # ------------------------------------------------------------------

    def add_busy_listener(self, callback: Callable[[bool], None]):
        self._listeners.append(callback)

    def _set_busy(self, busy: bool):
        self.busy = busy
        for callback in list(self._listeners):
            try:
                callback(busy)
            except Exception as e:
                logger.warning(f"Busy listener failed: {e}")

    def repo_path(self) -> Optional[str]:
        git_repo = self.rm.git_repo
        return getattr(git_repo, 'repo_path', None) if git_repo else None

    def open_operations(self) -> Optional[GitOperations]:
        """Nová instance operací nad otevřeným repozitářem (volající ji zavře)."""
        path = self.repo_path()
        if not path:
            return None
        from git import Repo
        return GitOperations(Repo(path))

    @staticmethod
    def close_operations(ops: Optional[GitOperations]):
        if ops is not None:
            try:
                ops.repo.close()
            except Exception as e:
                logger.warning(f"Failed to close repo: {e}")

    # ------------------------------------------------------------------

    def run(self, work: Callable[[GitOperations], object], *,
            status: str,
            on_success: Optional[Callable[[object], None]] = None,
            on_error: Optional[Callable[[Exception], None]] = None,
            refresh: bool = True,
            network: bool = False):
        """Spustí operaci ve vlákně.

        Args:
            work: ``work(ops)`` v pracovním vlákně; u ``network`` ``work(ops, env)``
            status: Text stavového řádku během operace
            on_success: Hlavní vlákno, dostane výsledek ``work``
            on_error: Hlavní vlákno; výchozí je chybový dialog
            refresh: Po úspěchu (i po chybě) znovu načíst graf
            network: Operace potřebuje síť a přihlášení (pull, push)

        Returns:
            False, když operace nejde spustit (žádný repozitář, jiná operace běží)
        """
        path = self.repo_path()
        if not path or self.busy:
            return False

        self._set_busy(True)
        self.rm.parent.update_status(status)
        self.rm._start_progress()
        # Operace, po které se graf načte znovu, předbíhá běžící načítání;
        # ostatní (stav souborů pro dialog) ho nechají doběhnout
        generation = self.rm._next_generation() if refresh else self.rm._generation

        def finish(callback, *args):
            self._set_busy(False)
            self.rm.parent.progress.stop()
            if callback is not None:
                callback(*args)
            if refresh:
                self.rm.refresh_repository()

        def report(error):
            if on_error:
                on_error(error)
            else:
                self.rm.parent.show_error(describe_error(error))

        def worker():
            ops = None
            try:
                from git import Repo
                ops = GitOperations(Repo(path))
                if network:
                    result = self._run_network(ops, work, generation)
                else:
                    result = work(ops)
                self.rm._post_always(finish, on_success, result)
            except Exception as e:
                if not isinstance(e, GitOperationError):
                    logger.warning(f"Git operation failed: {redact_secrets(str(e))}")
                self.rm._post_always(finish, report, e)
            finally:
                self.close_operations(ops)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def query(self, work: Callable[[GitOperations], object], on_success: Callable[[object], None]):
        """Jen čtení (stav pro lištu): ve vlákně, bez stavového řádku a bez blokování tlačítek.

        Chyba se jen zaloguje, výsledek se zahodí, když se mezitím otevřel jiný repozitář.
        """
        path = self.repo_path()
        if not path:
            return

        def deliver(result):
            if self.repo_path() == path:
                on_success(result)

        def worker():
            ops = None
            try:
                from git import Repo
                ops = GitOperations(Repo(path))
                result = work(ops)
                self.rm._post_always(deliver, result)
            except Exception as e:
                logger.warning(f"Git query failed: {redact_secrets(str(e))}")
            finally:
                self.close_operations(ops)

        threading.Thread(target=worker, daemon=True).start()

    def _run_network(self, ops: GitOperations, work, generation: int):
        url = ops.remote_url()
        if url is None:
            raise GitOperationError('push_no_remote')
        if not is_trusted_git_url(url):
            raise GitOperationError('remote_untrusted')

        result = {}

        def operation(token):
            try:
                result['value'] = work(ops, self.rm._git_env(url, token))
            except Exception as e:
                text = str(e).lower()
                if token and any(keyword in text for keyword in _DENIED_KEYWORDS):
                    # Přihlášení platí, ale účet nemá zápis: nový token nepomůže
                    raise GitOperationError('push_denied') from e
                raise

        self.rm._run_with_github_auth(
            url, operation, generation,
            auth_status=t('network_with_auth'), logout_message=t('logout_cancelled_operation'),
        )
        return result.get('value')

    # ------------------------------------------------------------------
    # Hotové akce pro GUI
    # ------------------------------------------------------------------

    def pull(self):
        def done(result):
            if result.kind == 'up_to_date':
                self.rm.parent.update_status(t('pull_up_to_date'))
            elif result.kind == 'merged':
                self.rm.parent.update_status(t('pull_merged', result.commits))
            else:
                self.rm.parent.update_status(t('pull_done', result.commits))
        return self.run(lambda ops, env: ops.pull(env), status=t('pulling'),
                        on_success=done, network=True)

    def push(self):
        def done(upstream):
            self.rm.parent.update_status(t('push_done'))
        return self.run(lambda ops, env: ops.push(env), status=t('pushing'),
                        on_success=done, network=True)

    def switch_branch(self, name: str):
        return self.run(lambda ops: ops.switch_branch(name), status=t('switching_branch', name),
                        on_success=lambda _: self.rm.parent.update_status(t('switched_branch', name)))

    def create_branch(self, name: str, start_point: Optional[str] = None, switch: bool = True,
                      on_error=None):
        return self.run(lambda ops: ops.create_branch(name, start_point, switch),
                        status=t('creating_branch', name),
                        on_success=lambda _: self.rm.parent.update_status(t('created_branch', name)),
                        on_error=on_error)
