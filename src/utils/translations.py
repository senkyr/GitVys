"""
Translation management for multi-language support.
"""
import os
import json
from typing import Dict
from utils.logging_config import get_logger

logger = get_logger(__name__)


# Translation dictionaries
TRANSLATIONS = {
    'cs': {
        # Main window
        'app_title': 'Git Visualizer v1.7.0',
        'fetch_remote': 'Načíst remote',
        'fetch_branches': 'Načíst větve',
        'close_repo': 'Zavřít repo',
        'refresh': 'Obnovit',
        'ready': 'Připraven',
        'loading_repo': 'Načítám repozitář...',
        'cloning': 'Klonuji {}...',
        'cloning_with_auth': 'Klonuji s autentizací...',
        'loading_cloned': 'Načítám naklonovaný repozitář...',
        'loading_remote_branches': 'Načítám remote větve...',
        'fetching_remote': 'Stahuji aktuální stav ze serveru...',
        'fetching_with_auth': 'Stahuji s autentizací...',
        'fetch_failed': 'Aktuální stav se ze serveru nepodařilo stáhnout. Graf ukazuje naposledy stažený stav.\n\n{}',
        'fetch_untrusted_url': 'Adresa remote není mezi povolenými hosty, aplikace z ní nestahuje.',
        'warning': 'Upozornění',
        'current_branch_tooltip': '{} (aktuální větev)',
        'loading': 'Načítám...',
        'loaded_commits': 'Načteno {} commitů',
        'loaded_commits_remote': 'Načteno {} commitů (včetně remote)',
        'error': 'Chyba',
        'failed_load_repo': 'Nepodařilo se načíst Git repozitář',
        'no_commits': 'Repozitář neobsahuje žádné commity',
        'error_loading_repo': 'Chyba při načítání repozitáře: {}',
        'unexpected_error': 'V aplikaci nastala neočekávaná chyba:\n\n{}',
        'error_loading_remote': 'Chyba při načítání remote větví: {}',
        'error_cloning': 'Chyba klonování:\n{}',
        'auth_expired': 'Autentizace vypršela nebo byla zrušena',
        'auth_failed': 'Autentizace se nezdařila',
        'auth_https_only': 'Přihlášení přes GitHub je možné jen pro HTTPS adresy na github.com',
        'logout_github': 'Odhlásit GitHub',
        'logout_title': 'Odhlášení z GitHubu',
        'logout_done': 'Odhlášeno. Aplikace už nemá uložený žádný token GitHubu.',
        'logout_failed': 'Odhlášení se nezdařilo: uložené přihlášení se nepodařilo smazat.\nSmažte ručně soubor:\n{}',
        'logout_cancelled_clone': 'Klonování bylo zrušeno, protože jste se odhlásili z GitHubu.',
        'logout_cancelled_fetch': 'Stahování bylo zrušeno, protože jste se odhlásili z GitHubu.',

        # Operace (stage, commit, větve, pull, push)
        'logout_cancelled_operation': 'Operace byla zrušena, protože jste se odhlásili z GitHubu.',
        'network_with_auth': 'Připojuji se s přihlášením...',
        'pulling': 'Stahuji a začleňuji změny ze serveru (pull)...',
        'pull_up_to_date': 'Větev je aktuální, na serveru nic nového není',
        'pull_done': 'Pull hotový: staženo {} commitů',
        'pull_merged': 'Pull hotový: {} commitů ze serveru sloučeno s vašimi',
        'pushing': 'Odesílám commity na server (push)...',
        'push_done': 'Push hotový: commity jsou na serveru',
        'switching_branch': 'Přepínám na větev {}...',
        'switched_branch': 'Přepnuto na větev {}',
        'creating_branch': 'Zakládám větev {}...',
        'created_branch': 'Založena větev {}',
        'committing': 'Vytvářím commit...',
        'committed': 'Commit vytvořen',
        'btn_changes': 'Změny',
        'btn_changes_count': 'Změny ({})',
        'btn_branch': 'Větev…',
        'btn_pull': 'Pull',
        'btn_pull_count': 'Pull ↓{}',
        'btn_push': 'Push',
        'btn_push_count': 'Push ↑{}',
        'current_branch_label': 'Větev: {}',
        'detached_label': 'Odpojený HEAD (mimo větev)',
        'changes_title': 'Změny a commit',
        'changes_unstaged': 'Změněné soubory',
        'changes_staged': 'Připravené ke commitu',
        'stage_selected': 'Přidat ▶',
        'stage_all': 'Přidat vše ▶▶',
        'unstage_selected': '◀ Odebrat',
        'unstage_all': '◀◀ Odebrat vše',
        'changes_hint': 'Dvojklik soubor přesune. Do commitu jde jen to, co je vpravo.',
        'commit_message': 'Zpráva commitu (co a proč jste změnili):',
        'commit_button': 'Commit',
        'close': 'Zavřít',
        'author_label': 'Autor: {} <{}>',
        'author_missing': 'Autor: není nastavený',
        'change_author': 'Změnit autora…',
        'identity_title': 'Autor commitů',
        'identity_text': 'Pod tímto jménem a e-mailem se budou zapisovat commity v tomto repozitáři.\nNastavení platí jen pro tento repozitář, ne pro celý počítač.\nE-mail použijte ten, který máte na GitHubu.',
        'identity_name': 'Jméno:',
        'identity_email': 'E-mail:',
        'no_changes': 'Žádné změny k uložení',
        'branch_title': 'Větve',
        'branch_switch_label': 'Přepnout na větev:',
        'branch_switch_button': 'Přepnout',
        'branch_new_label': 'Nová větev z místa, kde stojíte:',
        'branch_new_button': 'Založit',
        'branch_new_switch': 'a přepnout na ni',
        'branch_remote_suffix': '  (jen na serveru)',
        'branch_current_suffix': '  (aktuální)',
        'menu_new_branch_here': 'Založit větev z tohoto commitu…',
        'menu_switch_to': 'Přepnout na větev {}',
        'menu_open_changes': 'Změny a commit…',
        'new_branch_prompt': 'Jméno nové větve (bez mezer, např. oprava-menu):',
        'clone_target_label': 'Kam naklonovat (prázdné = jen dočasně na prohlížení):',
        'browse': 'Vybrat…',
        'clone_target_exists': 'Složka už existuje a není prázdná:\n{}',
        'close_temp_title': 'Práce se ztratí',
        'close_temp_text': 'Tento repozitář je naklonovaný jen dočasně a po zavření se smaže.\n\n{}\n\nOpravdu zavřít? Příště klonujte do složky (pole „Kam naklonovat“).',
        'close_temp_unpushed': 'Commity, které nejsou na serveru: {}',
        'close_temp_changes': 'Neuložené změny souborů: {}',
        'op_identity_invalid': 'Vyplňte jméno i e-mail (bez znaků < a >).',
        'op_identity_missing': 'Není nastavený autor commitů. Vyplňte jméno a e-mail.',
        'op_commit_empty_message': 'Napište zprávu commitu.',
        'op_commit_conflicts': 'V repozitáři jsou soubory v konfliktu. Řešení konfliktů GitVys zatím neumí.',
        'op_commit_nothing_staged': 'Nic není připravené ke commitu. Přidejte soubory doprava.',
        'op_commit_failed': 'Commit se nepodařil.',
        'op_branch_name_empty': 'Napište jméno větve.',
        'op_branch_name_invalid': 'Jméno větve „{}“ Git nepovoluje (bez mezer a znaků ~ ^ : ? * [ \\ a dvou teček).',
        'op_branch_exists': 'Větev {} už existuje.',
        'op_branch_no_commits': 'Větev jde založit až po prvním commitu.',
        'op_branch_create_failed': 'Větev se nepodařilo založit.',
        'op_branch_not_found': 'Větev {} neexistuje.',
        'op_switch_conflicts': 'V repozitáři jsou soubory v konfliktu, přepnout nejde.',
        'op_switch_local_changes': 'Přepnout nejde: neuložené změny v těchto souborech by se přepsaly.\nNejdřív je commitněte.\n\n{}',
        'op_switch_failed': 'Přepnutí větve se nepodařilo.',
        'op_pull_detached': 'Nestojíte na žádné větvi (odpojený HEAD). Přepněte se na větev.',
        'op_pull_conflicts_present': 'V repozitáři jsou soubory v konfliktu, pull nejde.',
        'op_pull_no_upstream': 'Větev {} na serveru není. Pošlete ji tam tlačítkem Push.',
        'op_pull_conflict': 'Změny ze serveru se s vašimi střetly ve stejných místech souborů (konflikt). Pull byl zrušen a repozitář je jako před ním.\nŘešení konfliktů GitVys zatím neumí: domluvte se, kdo změnu udělá, nebo požádejte vyučujícího.\n\nSoubory v konfliktu:\n{}',
        'op_pull_local_changes': 'Pull nejde: neuložené změny v těchto souborech by se přepsaly.\nNejdřív je commitněte.\n\n{}',
        'op_pull_failed': 'Pull se nepodařil.',
        'op_push_detached': 'Nestojíte na žádné větvi (odpojený HEAD). Přepněte se na větev.',
        'op_push_no_commits': 'V repozitáři zatím není žádný commit.',
        'op_push_no_remote': 'Repozitář nemá server (remote origin), kam by šlo odesílat.',
        'op_push_rejected': 'Server má na větvi {} commity, které tu ještě nemáte. Nejdřív udělejte Pull, pak Push.',
        'op_push_failed': 'Push se nepodařil.',
        'op_push_denied': 'Přihlášený účet GitHubu nemá do tohoto repozitáře právo zápisu.',
        'op_remote_untrusted': 'Adresa serveru (remote origin) není mezi povolenými hosty.',

        # Statistics plurals
        'author_1': 'autor',
        'author_2_4': 'autoři',
        'author_5': 'autorů',
        'branch_1': 'větev',
        'branch_2_4': 'větve',
        'branch_5': 'větví',
        'commit_1': 'commit',
        'commit_2_4': 'commity',
        'commit_5': 'commitů',
        'tag_1': 'tag',
        'tag_2_4': 'tagy',
        'tag_5': 'tagů',
        'file_1': 'soubor',
        'file_2_4': 'soubory',
        'file_5': 'souborů',
        'tags_format': '{}+{} tagů',  # local+remote format

        # Drag & drop
        'drag_drop_text': 'Přetáhni sem složku nebo URL repozitáře',
        'open_folder': 'Otevřít složku',
        'open_url': 'Otevřít URL',
        'select_folder': 'Vyber složku Git repozitáře',
        'enter_url_title': 'Otevřít online repozitář',
        'enter_url_text': 'Zadej URL Git repozitáře:\n(např. https://github.com/user/repo.git)',
        'paste_tooltip': 'Vložit ze schránky',
        'ok': 'OK',
        'cancel': 'Zrušit',
        'invalid_url': 'Zadaná URL není platná Git URL',
        'invalid_folder': 'Vybraná cesta není platná složka',
        'not_git_repo': 'Vybraná složka neobsahuje Git repozitář',

        # Auth dialog
        'auth_title': 'Autorizace GitHub účtu',
        'auth_instruction': 'Pro přístup k soukromým repozitářům\nautorizujte aplikaci na GitHubu.',
        'auth_steps': '1. Klikněte na tlačítko níže\n2. Zadejte tento kód:',
        'copy_code': '📋 Kopírovat',
        'open_github': '🌐 Otevřít GitHub v prohlížeči',
        'auth_preparing': 'Připravuji autentizaci...',
        'auth_requesting': 'Žádám GitHub o kód...',
        'auth_waiting': 'Čekám na autorizaci...',
        'auth_success': '✓ Autorizace úspěšná!',
        'auth_error_title': 'Chyba autentizace',
        'auth_error_code': 'Nepodařilo se získat autorizační kód.',
        'auth_error_timeout': 'Autorizace vypršela. Zkuste to znovu.',
        'auth_error_cancelled': 'Autorizace byla zamítnuta.',
        'auth_error_general': 'Chyba při autentizaci.',
        'code_copied': 'Kód zkopírován do schránky!',
        'browser_opened': 'Prohlížeč otevřen. Pokračujte na GitHubu...',
        'open_manually': 'Otevřete ručně: {}',

        # Graph drawer / table headers
        'header_branch': 'Větev / Commit / Tag',
        'header_message': 'Zpráva / Popis',
        'header_author': 'Autor',
        'header_date': 'Datum',

        # Language switcher
        'language': 'Jazyk:',
        'czech': 'Čeština',
        'english': 'English',
    },
    'en': {
        # Main window
        'app_title': 'Git Visualizer v1.7.0',
        'fetch_remote': 'Fetch remote',
        'fetch_branches': 'Fetch branches',
        'close_repo': 'Close repo',
        'refresh': 'Refresh',
        'ready': 'Ready',
        'loading_repo': 'Loading repository...',
        'cloning': 'Cloning {}...',
        'cloning_with_auth': 'Cloning with authentication...',
        'loading_cloned': 'Loading cloned repository...',
        'loading_remote_branches': 'Loading remote branches...',
        'fetching_remote': 'Fetching the current state from the server...',
        'fetching_with_auth': 'Fetching with authentication...',
        'fetch_failed': 'The current state could not be fetched from the server. The graph shows the last fetched state.\n\n{}',
        'fetch_untrusted_url': 'The remote address is not among the allowed hosts, the application does not fetch from it.',
        'warning': 'Warning',
        'current_branch_tooltip': '{} (current branch)',
        'loading': 'Loading...',
        'loaded_commits': 'Loaded {} commits',
        'loaded_commits_remote': 'Loaded {} commits (including remote)',
        'error': 'Error',
        'failed_load_repo': 'Failed to load Git repository',
        'no_commits': 'Repository contains no commits',
        'error_loading_repo': 'Error loading repository: {}',
        'unexpected_error': 'The application ran into an unexpected error:\n\n{}',
        'error_loading_remote': 'Error loading remote branches: {}',
        'error_cloning': 'Cloning error:\n{}',
        'auth_expired': 'Authentication expired or was cancelled',
        'auth_failed': 'Authentication failed',
        'auth_https_only': 'GitHub sign-in only works with HTTPS URLs on github.com',
        'logout_github': 'Sign out GitHub',
        'logout_title': 'GitHub sign-out',
        'logout_done': 'Signed out. The application no longer has any GitHub token stored.',
        'logout_failed': 'Sign-out failed: the stored sign-in could not be deleted.\nDelete this file manually:\n{}',
        'logout_cancelled_clone': 'Cloning was cancelled because you signed out of GitHub.',
        'logout_cancelled_fetch': 'Fetching was cancelled because you signed out of GitHub.',

        # Operations (stage, commit, branches, pull, push)
        'logout_cancelled_operation': 'The operation was cancelled because you signed out of GitHub.',
        'network_with_auth': 'Connecting with sign-in...',
        'pulling': 'Pulling changes from the server...',
        'pull_up_to_date': 'Branch is up to date, nothing new on the server',
        'pull_done': 'Pull done: {} commits downloaded',
        'pull_merged': 'Pull done: {} commits from the server merged with yours',
        'pushing': 'Pushing commits to the server...',
        'push_done': 'Push done: commits are on the server',
        'switching_branch': 'Switching to branch {}...',
        'switched_branch': 'Switched to branch {}',
        'creating_branch': 'Creating branch {}...',
        'created_branch': 'Created branch {}',
        'committing': 'Creating commit...',
        'committed': 'Commit created',
        'btn_changes': 'Changes',
        'btn_changes_count': 'Changes ({})',
        'btn_branch': 'Branch…',
        'btn_pull': 'Pull',
        'btn_pull_count': 'Pull ↓{}',
        'btn_push': 'Push',
        'btn_push_count': 'Push ↑{}',
        'current_branch_label': 'Branch: {}',
        'detached_label': 'Detached HEAD (no branch)',
        'changes_title': 'Changes and commit',
        'changes_unstaged': 'Changed files',
        'changes_staged': 'Staged for commit',
        'stage_selected': 'Stage ▶',
        'stage_all': 'Stage all ▶▶',
        'unstage_selected': '◀ Unstage',
        'unstage_all': '◀◀ Unstage all',
        'changes_hint': 'Double-click moves a file. Only files on the right go into the commit.',
        'commit_message': 'Commit message (what and why you changed):',
        'commit_button': 'Commit',
        'close': 'Close',
        'author_label': 'Author: {} <{}>',
        'author_missing': 'Author: not set',
        'change_author': 'Change author…',
        'identity_title': 'Commit author',
        'identity_text': 'Commits in this repository will be recorded under this name and e-mail.\nThe setting applies to this repository only, not to the whole computer.\nUse the e-mail you have on GitHub.',
        'identity_name': 'Name:',
        'identity_email': 'E-mail:',
        'no_changes': 'No changes to commit',
        'branch_title': 'Branches',
        'branch_switch_label': 'Switch to branch:',
        'branch_switch_button': 'Switch',
        'branch_new_label': 'New branch from where you stand:',
        'branch_new_button': 'Create',
        'branch_new_switch': 'and switch to it',
        'branch_remote_suffix': '  (server only)',
        'branch_current_suffix': '  (current)',
        'menu_new_branch_here': 'Create branch from this commit…',
        'menu_switch_to': 'Switch to branch {}',
        'menu_open_changes': 'Changes and commit…',
        'new_branch_prompt': 'New branch name (no spaces, e.g. fix-menu):',
        'clone_target_label': 'Clone into (empty = temporary, for viewing only):',
        'browse': 'Browse…',
        'clone_target_exists': 'The folder already exists and is not empty:\n{}',
        'close_temp_title': 'Work will be lost',
        'close_temp_text': 'This repository is only a temporary clone and will be deleted when closed.\n\n{}\n\nReally close? Next time clone into a folder ("Clone into" field).',
        'close_temp_unpushed': 'Commits not on the server: {}',
        'close_temp_changes': 'Uncommitted file changes: {}',
        'op_identity_invalid': 'Fill in both name and e-mail (without < and >).',
        'op_identity_missing': 'Commit author is not set. Fill in name and e-mail.',
        'op_commit_empty_message': 'Write a commit message.',
        'op_commit_conflicts': 'The repository has conflicted files. GitVys cannot resolve conflicts yet.',
        'op_commit_nothing_staged': 'Nothing is staged. Move files to the right.',
        'op_commit_failed': 'Commit failed.',
        'op_branch_name_empty': 'Enter a branch name.',
        'op_branch_name_invalid': 'Git does not allow the branch name "{}" (no spaces, ~ ^ : ? * [ \\ or two dots).',
        'op_branch_exists': 'Branch {} already exists.',
        'op_branch_no_commits': 'A branch can be created only after the first commit.',
        'op_branch_create_failed': 'The branch could not be created.',
        'op_branch_not_found': 'Branch {} does not exist.',
        'op_switch_conflicts': 'The repository has conflicted files, cannot switch.',
        'op_switch_local_changes': 'Cannot switch: uncommitted changes in these files would be overwritten.\nCommit them first.\n\n{}',
        'op_switch_failed': 'Switching branch failed.',
        'op_pull_detached': 'You are not on a branch (detached HEAD). Switch to a branch.',
        'op_pull_conflicts_present': 'The repository has conflicted files, cannot pull.',
        'op_pull_no_upstream': 'Branch {} is not on the server. Send it there with Push.',
        'op_pull_conflict': 'Changes from the server clash with yours in the same places (conflict). Pull was cancelled and the repository is as before.\nGitVys cannot resolve conflicts yet: agree on who makes the change, or ask your teacher.\n\nConflicted files:\n{}',
        'op_pull_local_changes': 'Cannot pull: uncommitted changes in these files would be overwritten.\nCommit them first.\n\n{}',
        'op_pull_failed': 'Pull failed.',
        'op_push_detached': 'You are not on a branch (detached HEAD). Switch to a branch.',
        'op_push_no_commits': 'The repository has no commits yet.',
        'op_push_no_remote': 'The repository has no server (remote origin) to push to.',
        'op_push_rejected': 'The server has commits on branch {} that you do not have yet. Pull first, then Push.',
        'op_push_failed': 'Push failed.',
        'op_push_denied': 'The signed-in GitHub account has no write access to this repository.',
        'op_remote_untrusted': 'The server address (remote origin) is not among the allowed hosts.',

        # Statistics plurals (English doesn't need complex plurals)
        'author_1': 'author',
        'author_2_4': 'authors',
        'author_5': 'authors',
        'branch_1': 'branch',
        'branch_2_4': 'branches',
        'branch_5': 'branches',
        'commit_1': 'commit',
        'commit_2_4': 'commits',
        'commit_5': 'commits',
        'tag_1': 'tag',
        'tag_2_4': 'tags',
        'tag_5': 'tags',
        'file_1': 'file',
        'file_2_4': 'files',
        'file_5': 'files',
        'tags_format': '{}+{} tags',

        # Drag & drop
        'drag_drop_text': 'Drag & drop a folder or repository URL here',
        'open_folder': 'Open folder',
        'open_url': 'Open URL',
        'select_folder': 'Select Git repository folder',
        'enter_url_title': 'Open online repository',
        'enter_url_text': 'Enter Git repository URL:\n(e.g. https://github.com/user/repo.git)',
        'paste_tooltip': 'Paste from clipboard',
        'ok': 'OK',
        'cancel': 'Cancel',
        'invalid_url': 'The entered URL is not a valid Git URL',
        'invalid_folder': 'The selected path is not a valid folder',
        'not_git_repo': 'The selected folder does not contain a Git repository',

        # Auth dialog
        'auth_title': 'GitHub Account Authorization',
        'auth_instruction': 'To access private repositories,\nauthorize the application on GitHub.',
        'auth_steps': '1. Click the button below\n2. Enter this code:',
        'copy_code': '📋 Copy',
        'open_github': '🌐 Open GitHub in browser',
        'auth_preparing': 'Preparing authentication...',
        'auth_requesting': 'Requesting code from GitHub...',
        'auth_waiting': 'Waiting for authorization...',
        'auth_success': '✓ Authorization successful!',
        'auth_error_title': 'Authentication error',
        'auth_error_code': 'Failed to obtain authorization code.',
        'auth_error_timeout': 'Authorization expired. Please try again.',
        'auth_error_cancelled': 'Authorization was denied.',
        'auth_error_general': 'Error during authentication.',
        'code_copied': 'Code copied to clipboard!',
        'browser_opened': 'Browser opened. Continue on GitHub...',
        'open_manually': 'Open manually: {}',

        # Graph drawer / table headers
        'header_branch': 'Branch / Commit / Tag',
        'header_message': 'Message / Description',
        'header_author': 'Author',
        'header_date': 'Date',

        # Language switcher
        'language': 'Language:',
        'czech': 'Čeština',
        'english': 'English',
    }
}


class TranslationManager:
    """Singleton for managing application translations."""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._current_language = 'cs'  # Default to Czech
            self._callbacks = []  # Callbacks to notify when language changes
            self._load_language_preference()
            TranslationManager._initialized = True

    def _get_settings_dir(self) -> str:
        """Get the settings directory path."""
        home = os.path.expanduser('~')
        settings_dir = os.path.join(home, '.gitvys')
        os.makedirs(settings_dir, exist_ok=True)
        return settings_dir

    def _get_settings_file(self) -> str:
        """Get the settings file path."""
        return os.path.join(self._get_settings_dir(), 'settings.json')

    def _load_language_preference(self):
        """Load language preference from settings file."""
        try:
            settings_file = self._get_settings_file()
            if os.path.exists(settings_file):
                with open(settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self._current_language = settings.get('language', 'cs')
                    logger.info(f"Loaded language preference: {self._current_language}")
        except Exception as e:
            logger.warning(f"Failed to load language preference: {e}")
            self._current_language = 'cs'

    def _save_language_preference(self):
        """Save language preference to settings file."""
        try:
            settings_file = self._get_settings_file()

            # Load existing settings if any
            settings = {}
            if os.path.exists(settings_file):
                try:
                    with open(settings_file, 'r', encoding='utf-8') as f:
                        settings = json.load(f)
                except Exception:
                    pass

            # Update language
            settings['language'] = self._current_language

            # Save
            with open(settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)

            logger.info(f"Saved language preference: {self._current_language}")
        except Exception as e:
            logger.warning(f"Failed to save language preference: {e}")

    def get(self, key: str, *args) -> str:
        """
        Get translated string for the given key.

        Args:
            key: Translation key
            *args: Format arguments for the string

        Returns:
            Translated string with format arguments applied
        """
        try:
            translations = TRANSLATIONS.get(self._current_language, TRANSLATIONS['cs'])
            text = translations.get(key, key)

            # Apply format arguments if provided
            if args:
                return text.format(*args)
            return text
        except Exception as e:
            logger.warning(f"Translation error for key '{key}': {e}")
            return key

    def get_current_language(self) -> str:
        """Get current language code."""
        return self._current_language

    def set_language(self, language: str):
        """
        Set current language.

        Args:
            language: Language code ('cs' or 'en')
        """
        if language not in TRANSLATIONS:
            logger.warning(f"Unsupported language: {language}")
            return

        self._current_language = language
        self._save_language_preference()

        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(language)
            except Exception as e:
                logger.warning(f"Language change callback error: {e}")

    def register_callback(self, callback):
        """Register a callback to be called when language changes."""
        if callback not in self._callbacks:
            self._callbacks.append(callback)

    def unregister_callback(self, callback):
        """Unregister a language change callback."""
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def get_plural(self, count: int, key_base: str) -> str:
        """
        Get plural form for a count.

        Args:
            count: Number to determine plural form
            key_base: Base key (e.g. 'author', 'branch')

        Returns:
            Translated plural form
        """
        if self._current_language == 'cs':
            # Czech has 3 plural forms
            if count == 1:
                key = f'{key_base}_1'
            elif count in [2, 3, 4]:
                key = f'{key_base}_2_4'
            else:
                key = f'{key_base}_5'
        else:
            # English has 2 forms
            if count == 1:
                key = f'{key_base}_1'
            else:
                key = f'{key_base}_5'

        return self.get(key)


# Global instance
_translation_manager = TranslationManager()


def get_translation_manager() -> TranslationManager:
    """Get the global TranslationManager instance."""
    return _translation_manager


def t(key: str, *args) -> str:
    """Shorthand for getting a translation."""
    return _translation_manager.get(key, *args)
