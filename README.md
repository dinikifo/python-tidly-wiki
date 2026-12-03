# PERSONAL.WIKI — T06.1

An **offline research notebook**, with searchable TiddlyWiki-style posts, portable JSON, and a **separate, local SQLite history of each post's versions**. No cloud service, shard catalog, or cross-database search.

## What's new in T06.1

**No storage-format change**: content v4 and history v3 remain unchanged. Two
fixes to the T06.0 storage warnings; nothing else changes.

- Warnings name only the final notebook, backup or export files. When the
  operating system refuses to make a *staged* copy private (possible on
  FAT/exFAT), that is no longer reported: the staged copy lives in a temporary
  folder that is gone once the save completes. The final files are checked
  instead, so the actual exposure is still reported — once. Device errors
  during the permission change still fail the save.
- The storage warning banner has a **Dismiss** button. It hides the banner
  until a notebook is next opened (including the same one) or the app is
  restarted. Nothing is stored; the warning is re-checked and shown again
  whenever it applies. The banner is now only as tall as its text.

All 144 headless tests and the 37-check offscreen GUI smoke test passed. See
`RELEASE_NOTES.md`.

## Retained T06.0 improvements

**No storage-format change**: content v4 and history v3 remain unchanged.
This release makes the storage confidentiality advisory visible without a
terminal. It does not change atomic publication, recovery, integrity checking,
protection policy, or the T05.4 copy-only upgrade.

- A non-modal warning banner appears on opening or creating a notebook when
  either final database file has group/other permission bits on POSIX, when
  the Windows volume lacks persistent access-control support (including
  FAT32/exFAT), or when a privacy check cannot be completed. The banner is
  refreshed when switching notebooks; earlier setup warnings are retained.
- GUI backup and JSON export completion messages carry destination advisories,
  even when there is no stderr. If an operation fails, already collected
  warnings appear with the error. Existing CLI starter/upgrade warnings remain
  available. (T06.1: staged-copy chmod refusals are no longer reported.)
- On Windows, the application checks the resolved volume mount point and the
  `FILE_PERSISTENT_ACLS` flag with the native volume information APIs. A volume
  supporting ACLs is **not** certified private. On POSIX, modes may come from
  mount options. Neither check audits effective ACLs, encryption, or physical
  access. Use private or encrypted storage for sensitive research; an absent
  warning is not evidence of confidentiality.
- The USB acceptance script checks warning delivery through the desktop worker
  results, prints Windows filesystem capability details, and retains the three
  partial-publication failure checks and no-replace collision tests. Run on
  actual Windows/macOS FAT32/exFAT and Raspberry Pi media before certifying
  those platforms. If neither hard links nor the native exclusive rename is
  supported, publication fails safely; this can occur before the final test.

All 138 headless tests passed in the development Linux environment. (T06.1
also ran the T06.0 GUI smoke checks; all passed.)

## Retained T05.9 improvements

**No storage-format change**: content v4 and history v3 are unchanged. Existing
T05.5–T05.8 pairs open directly; no migration is required. The T05.4 copy-only
upgrade remains available. The earlier 123 headless tests and historical validation
records are documented together in `RELEASE_NOTES.md`.

- Record published file identity at its final filename; FAT may change the
  file ID during rename. A caught second-file failure cleans up the first file
  if its identity still matches. A post-publication sync failure also triggers
  cleanup. Uncertain identity or refused deletion is reported, not ignored.
- Allow mount-defined POSIX permissions with a warning on starter creation and
  reopening. Private modes are still requested on every staged database; known
  permission/unsupported-mode errors do not abort (since T06.1 they are not
  reported either; the final files are checked), while actual I/O failures
  still propagate. Use private or encrypted storage for sensitive data.
- The USB acceptance utility injects final-file publication failure, checks
  rollback and retry, requires fallback activity if hard links are refused,
  and warns if disposable directory cleanup is incomplete.
- The T05.8 EINVAL fallback remains. Windows maps many device errors to EACCES
  or EINVAL, so the native no-replace rename, not the errno list, enforces
  no-overwrite safety. Physical Windows/macOS FAT32/exFAT runs remain pending.
- Keep permanent protection with default No and the T05.4 copy-only upgrade.

Run `python tests/usb_acceptance.py PATH_TO_DRIVE` on a disposable directory
on the target volume. See `RELEASE_NOTES.md` for test evidence and limitations.

## Retained T05.7 improvements

- Verification uses one cross-file transaction. Writable checks reserve the
  writer lock; read-only checks take a shared snapshot of both files. Counts,
  history, protection and provenance describe the same state.
- Index repair happens only after full authoritative validation. Standard open
  escalates to full verification if index repair is needed. A failed final check
  rolls back the repair; even the explicit rebuild API refuses corrupt history.
- New database, backup, upgrade and export filenames use atomic no-replace
  publication. Where hard links are unavailable, T05.7 tries the native
  no-replace rename (Linux `renameat2(RENAME_NOREPLACE)`, macOS
  `renamex_np(RENAME_EXCL)`, Windows non-replacing `os.rename`). If neither
  primitive is supported, it refuses the destination rather than using a
  placeholder or unsafe replacement. Actual USB filesystem compatibility still
  needs testing on target hardware.
- Export runs in the background. Selecting a new name never gives permission to
  overwrite. Selecting an existing file requires a separate confirmation; the
  application's expected file identity is checked before and after streaming.
- All four background operations report maintenance committed during opening,
  including on later operation failure. Verification reuses its own full-open
  report, not statistics taken after the transaction ends.
- Read-only copy failures are classified by SQLite result code: only disk-full
  is translated to a temporary-space error; other errors retain their category.

See `RELEASE_NOTES.md` for locking, compatibility and filesystem limitations.

## Retained T05.6 improvements

No storage-format change: T05.5 notebooks open directly. T05.6 resolves the
issues found when reviewing T05.5 on a Raspberry Pi-style setup, with USB
drives and a large archive. Measurements are in `RELEASE_NOTES.md`.

- **A damaged search index can be repaired.** The index is derived from the
  posts. If it disagrees with them, a normal open (or File → Verify Notebook)
  rebuilds it after the posts and history have been verified, and says so.
  Read-only access refuses with a message that the posts are intact. Before,
  the notebook could refuse to open, or every backup was refused, with no way
  to repair it in the application.
- **Backups and JSON export on filesystems without hard links** were introduced
  in T05.6. T05.7 replaces the former placeholder mechanism with a native
  atomic no-replace rename; unsupported filesystems are refused.
- **Honest errors.** A busy database or a full temporary folder is no longer
  reported as a damaged search index. Backups and `--prepare` check the search
  index in place instead of copying the whole notebook to the temporary folder
  (which on newer Raspberry Pi OS lives in RAM).
- **Import protection defaults to No** and the question says that protection is
  permanent. Protected posts can never be edited, renamed or deleted.
- **Verify and Backup run in the background** with a progress dialog, like import,
  instead of freezing the window.
- **Less memory for large archives.** Import parses and stores one post at a time
  (still one all-or-nothing transaction) and export writes one post at a time:
  for a 165 MB archive, peak memory fell from 718 to 334 MB (import) and from 557
  to 37 MB (export). The exported JSON is byte-identical to before.
- Smaller fixes: links and code containing `|` inside table cells; backup and
  new-notebook dialogs no longer
  offer "Replace"; the tag editor accepts leading spaces before `json:` and explains
  how to write a tag that begins with `json:`; the T05.4 upgrade explains what to do
  if the source has an interrupted save (`--recover-interrupted-save`).

## Changes in T05.5

Content schema **v4**, history schema **v3** add a shared notebook identity and a global provenance ledger. The efficient T05.4 post, snapshot and search layouts are unchanged. Both files store the same notebook ID, provenance origin and chain head; the history file records ordered version-event metadata and protection actions with SHA-256 links. Protection-only imports are tracked even if no post changes. Standard verification checks the global ledger, protection state, current records and event metadata; full verification also rehashes every historical payload.

- Backup, creation, upgrade and export reject reserved SQLite journal/WAL/shared-memory names. New pairs also refuse occupied destination companions.
- Strict JSON decoding rejects duplicate keys, non-finite numbers, invalid UTF-8/Unicode strings, non-string tag list members and decimal numbers that cannot round-trip through the supported floating-point representation. Canonical record hashes distinguish booleans, integers and floats. JSON is preserved as data, not byte-for-byte source formatting.
- Tag edits preserve the old string representation when unchanged, and use JSON arrays when string syntax cannot represent the requested tags. In the editor, enter `json: ["[[literal]]", "a]] b", ""]` for unusual tags; ordinary TiddlyWiki tag syntax remains supported.
- Schema comparison preserves quoted SQL literals and token boundaries. Historical timestamps and event IDs are validated; timestamps and reasons are covered by the ledger.

### Upgrade an existing T05.4 notebook

**No in-place upgrade.** Close the old application and keep an independent backup of both files. Choose a new, unused destination filename in an existing folder. From the extracted project folder:

```sh
python3 start_personal_wiki.py --upgrade-t054 "/path/to/old.db" "/path/to/new.db"
```

This copies and fully verifies a T05.4 content v3/history v2 pair, preserves every surviving version, post identity, event ID, deletion and protection row, establishes a new provenance baseline, verifies the staged pair and publishes both files without overwriting existing files. The source pair is opened read-only. If it has an interrupted save, the upgrade stops and says so: run `python3 start_personal_wiki.py --recover-interrupted-save "/path/to/old.db"` (or open it once with T05.4), then upgrade again. Open the upgraded content file using File → Open Database. Both old and new pairs should be retained separately.

The upgraded pair records `provenance_origin=t054_upgrade`: existing protection actions are recorded at baseline creation, because T05.4 did not record their original application times. Missing history or protection entries that were already absent before migration cannot be reconstructed or detected solely from that old format. The baseline does not attest to pre-upgrade authenticity. Other legacy schemas still require their matching version and JSON transfer (current posts only); they are not silently migrated.

### Retained T05.4 storage and search features

- **Each post's text is stored once.** v2 kept every text twice (a text column
  and a raw copy of the whole object). On an 8,000-post archive of ~20 KB posts
  the content file went from 460 MB to 296 MB in the T05.4 benchmark (not rerun for T05.5).
- **Each version is stored once in history.** v1 stored the complete before *and*
  after post for every edit; v2 stores the new version only. The version before
  it is the previous entry, linked by its hash. The history viewer is unchanged.
- **Search ignores case and accents in every language, Greek included.** The
  full-text index is built from folded text: `καλημερα` finds *Καλημέρα*,
  `ευρωπαικη` finds *Ευρωπαϊκή*, `cafe` finds *Café*. End a word with `*` to
  match words beginning with it (`μελιτζ*`).
- **Two verification levels.** Every open runs a *standard* check; a *full* check
  runs before every backup, after recovering an interrupted save, on
  `--prepare`, and from **File → Verify Notebook (Full Check)**. T05.4 reported launch on the
  archive above: 9.4 s → 3.1 s (historical benchmark, not rerun for T05.5).
- **Stricter storage rules.** The database itself enforces that the stored
  object and its title agree, and that every history entry is well formed (SQLite
  CHECK constraints). Opening requires both schemas to match their definitions in
  `app/schema.py` exactly.

Current and earlier release notes, including validation logs, are consolidated in `RELEASE_NOTES.md`.

## Verification levels

| Check | Every open (standard) | Full |
|---|:---:|:---:|
| Exact schema of both files; foreign keys | ✓ | ✓ |
| SQLite `quick_check` of both files | ✓ | |
| SQLite `integrity_check` of both files | | ✓ |
| Protected records unchanged | ✓ | ✓ |
| Every current post hashed against its history; tag index | ✓ | ✓ |
| Every history entry's type, titles, reason, timestamp and IDs | ✓ | ✓ |
| Shared pair ID and global ledger, including protection actions | ✓ | ✓ |
| Every stored historical version re-read and re-hashed | | ✓ |
| One search-index entry per post | ✓ | ✓ |
| Every search-index entry compared with its post (FTS5 integrity-check) | | ✓ |

The standard check catches a post changed outside the application, damaged or
reordered history entries, and broken files, before anything is written. What it
leaves to the full check is a rewritten *old* version whose stored hash was kept,
and damage deep inside the files that SQLite's quick check does not read. The
full check's cost grows with the whole edit history, which is why it runs at
backup time rather than on every launch. Writes are protected independently:
every change verifies the post's current version hash before it is saved.

Both verification levels hold a consistent read snapshot across the files;
normal writable verification reserves the writer lock for its duration.
Another writer may wait or receive a busy error, not a false corruption report.
The pre-write compatibility gate remains in addition to the snapshot check; its
results are not reused as evidence of the later state. Full verification runs
before rebuilding an index even when a standard open first detects the problem.

## Interrupted saves

A crash, forced quit or power cut during a save leaves a `-journal` file beside
the database. That is SQLite's undo record, not damage: the next normal open
(the desktop app, `start_personal_wiki.py`, or `WikiCore(path)`) rolls the
unfinished change back, runs the full check, and reports it
(`WikiCore.recovered_interrupted_write`). Do not delete `-journal` files by hand;
that *can* corrupt the notebook. Read-only opening raises `InterruptedWriteError`
until one normal open has run. `WikiCore.recover_interrupted_write(path)` and
`python3 start_personal_wiki.py --recover-interrupted-save NOTEBOOK` perform the
same recovery explicitly (also for notebooks of earlier versions).

## Search index

The full-text index is derived from the posts and can always be rebuilt from
them. The standard check confirms one index entry per post; the full check
compares every entry with its post. If the index disagrees, and only after the
posts, history and protection have passed verification, a normal open,
`--prepare` or File → Verify Notebook rebuilds it and reports
`rebuilt_search_index` / `search_index_rebuilt`. A backup refuses to copy a
notebook whose index disagrees and asks you to run Verify Notebook first.
`WikiCore.rebuild_search_index()` rebuilds it explicitly.

**Keep the two database files together.** An unexpected power failure during
publication of two separate filenames can leave an incomplete pair; the wiki
will refuse it rather than silently invent history. A paired SQLite backup is
not a replacement for external/offline copies. Historical hashes inside the
writable history database detect inconsistencies, not malicious coordinated
replacement of both files.

## Architecture

The **interface and wiki mechanics have a clear boundary**. The PySide6
window (`app/main.py`) calls one framework-independent API (`app/wiki_core.py`)
for all reading, searching, writing, importing, exporting, history, validation,
backup and rendering. The same API is used by the command-line starter.
There is no server, plugin framework, shard catalog or hidden cross-wiki
indexing. Each folder contains one independent wiki pair.

**For future interfaces:** `app/wiki_core.py` is the supported entry point.
`app/schema.py` (both storage schemas and the compatibility gate), `app/db.py`
and `app/history_db.py` are persistence implementation details;
`app/renderer.py` is a Qt-free markup renderer. Do not access their SQLite
connections directly from a UI.

A second desktop UI, terminal UI or other client can call the same core using
ordinary Python, without importing PySide6:

```python
import sys
sys.path.insert(0, "app")  # when running from the extracted project root
from wiki_core import WikiCore

with WikiCore("MY_WIKI_DATA/personal_wiki.db") as wiki:          # standard check
    print(wiki.search("research", mode="Text"))
    print(wiki.verify())                                          # full check

with WikiCore("MY_WIKI_DATA/personal_wiki.db", readonly=True, verify="full") as wiki:
    print(wiki.count())
```

Opening another database means closing this `WikiCore` instance and opening
another; **operations never span multiple wiki folders**. Use a separate
instance in each background thread and close it when finished.

## Run the demo

1. Extract this folder to a **writable location**. Do not overwrite an existing folder or another working database.
2. Install **Python 3.11+**, SQLite with FTS5/JSON (normally included), and PySide6. For example, on macOS/Linux: `python3 -m venv .venv` followed by `.venv/bin/python -m pip install PySide6`. On Windows: `py -3 -m venv .venv` and `.venv\Scripts\python -m pip install PySide6`.
3. Launch **Start PERSONAL.WIKI.command** on Mac, **Start PERSONAL.WIKI.bat** on Windows, or **Start PERSONAL.WIKI.sh** on Linux. Alternatively, run `python3 start_personal_wiki.py` (Windows: `py -3 start_personal_wiki.py`). On Linux without Qt WebEngine, you can use `WIKI_PREVIEW_MODE=qt python3 start_personal_wiki.py`.
4. The first launch creates **15 editable demo posts**, including [[09 — Post History and Integrity]], in `MY_WIKI_DATA/`. Start reading at **Welcome to PERSONAL.WIKI**.

If launch fails, run `python3 start_personal_wiki.py --check` then `python3 start_personal_wiki.py --prepare` to check or initialize storage without loading the GUI. `--prepare` runs the full check on an existing notebook.

## One wiki folder, two independent SQLite files

```text
MY_WIKI_DATA/
  personal_wiki.db                # current posts, content schema v4
  personal_wiki.history.sqlite    # every post version, history schema v3
```

You choose the active wiki using **File → Open Database…**. Title/text/tag search and all create/edit/delete operations affect **only the currently open content database**. If you want another independent wiki, use a separate folder, or **File → New Database…** in the folder of your choice; the application creates its matching history file. The starter launcher always opens its default `MY_WIKI_DATA` database on the next run, so a separately created database needs to be reopened through the File menu.

**Keep both SQLite files together.** Never restore the content DB alone or swap histories between similarly named databases. If the history file is missing, opening is refused and no replacement history is created: restore the matching pair from a verified backup.

**Other programs can read but not change posts.** The search index is maintained
by triggers that call the application's folding function, so tools such as the
`sqlite3` shell or DB Browser can read the tables but any change to posts fails
with `no such function: pw_fold`. This is deliberate: a change made outside the
application would bypass the history file.

## Post histories

- **Create:** the entire initial post is saved as `first_version`, with a UTC timestamp, reason, and SHA-256 digest. This includes imported posts and all TiddlyWiki custom fields.
- **Edit or rename:** you must supply a reason. The history records the complete new post object and its digest, with the time; the version before is the previous entry (linked by `before_sha256`), so each version is stored once.
- **Delete:** you must supply a reason. The deleted post's final content remains in history. If you create a different post later using the same title, it starts a new history sequence.
- **Import JSON:** new posts have a first version. Importing with explicit overwrite requires a reason; the entire batch is rolled back if one operation fails. The import can protect the imported posts: protection is **permanent** (they can never be edited, renamed or deleted, and it cannot be undone), so the dialog defaults to No.
- **Tiddler → View Post History…:** inspect versions, reasons, timestamps, the version before and after each change, and hashes, including deleted posts. This is a **read-only** viewer, not a restore editor.
- **File → Verify Notebook (Full Check):** the full verification described above.

Post hashing uses SHA-256 of the complete JSON object with sorted keys and canonical compact JSON serialization (UTF-8). Hashes help detect accidents and mismatches; **they do not make a writable SQLite history file tamper-proof**. Anyone able to replace both a post and its history could forge a matching hash. For stronger protection, keep **independent backups** of the pair, preferably on external/offline media. The verification report exposes `notebook_id`, `provenance_origin`, `provenance_entries` and `provenance_head` for independently retained checkpoints. The application does not maintain an external checkpoint or authenticate the machine clock.

## API revision checks

Clients that edit existing posts pass an `expected_version` keyword.
Obtain the post and its opaque revision token from the same snapshot:

```python
from wiki_core import WikiCore, EditConflictError

with WikiCore("MY_WIKI_DATA/personal_wiki.db") as wiki:
    post, revision = wiki.get_tiddler_with_version("My note")
    if post is not None:
        try:
            wiki.update_tiddler("My note", "My note", "New text", post["tags"],
                               reason="Clarify observation", expected_version=revision)
        except EditConflictError:
            print("A newer revision exists; reload and reconcile the draft.")
```

Use the same token for `rename_tiddler` and `delete_tiddler`. `save_tiddler`
defaults to create-only (`expected_version=''`); pass the revision when
updating an existing title. Only an explicit `expected_version=None` requests
an unconditional write, which still checks protection and records history.
Use that option only for deliberate automation, never for a user-facing draft.
The token includes post identity, event ID and a complete-record digest.
JSON import retains its explicit reject/overwrite policy and atomic batch semantics.

## Backup, JSON, and SQLite durability

**File → Import JSON…**, **Verify Notebook**, **Snapshot Database…** and **Export JSON…**
run in the background behind a progress dialog; the notebook is not read by the
window until they finish. Their result messages include completed index repairs
and interrupted-save recovery, even when a subsequent operation fails. Backup
and export also report storage privacy advisories; the active notebook warning
is shown in a banner when applicable. **Dismiss** hides it until a notebook is
next opened or the app restarts; nothing is stored.

**File → Snapshot Database…** runs the full check, then saves a *pair* of verified SQLite copies, named `your_backup.db` and `your_backup.history.sqlite`. Both are required for a complete restoration. The backup command never overwrites existing files. Backups and exports can be written to filesystems supporting either hard links or atomic no-replace renames. USB sticks formatted FAT32/exFAT may support the latter, depending on OS and driver. Unsupported destinations are refused. Active notebooks on removable FAT32/exFAT storage are allowed if the OS/filesystem supports the required SQLite and atomic publication operations, but a normal local disk is recommended. FAT/exFAT does not enforce private Unix permissions; use private or encrypted storage for sensitive research.

**File → Export JSON…** exports the current TiddlyWiki records exactly as imported or edited, including unknown fields and the original tags representation where it remains lossless, but **does not export version history or protection metadata**. Export is not a replacement for the paired database backup. New-file export is always no-replace. An explicitly confirmed replacement uses `os.replace` after checking that the selected file has not changed; there is no portable atomic compare-and-swap of an existing filename, so do not concurrently modify an export destination authorized for replacement. Do not copy just an open `.db` file, because SQLite journaling may be active.

To commit changes to both files in a single SQLite transaction, the application uses `ATTACH` with **DELETE rollback-journal mode** (rather than WAL) and `synchronous=EXTRA`. An unexpected disk or OS failure is still a reason to verify and, if necessary, restore your last verified backup. Store active databases on a normal local disk, not a cloud-sync or network-mounted folder. Two filenames cannot be published as a single filesystem-atomic operation; a crash between publications may leave a detectable incomplete pair. Filesystem publication is not a security boundary against arbitrary external changes in the destination directory.

## Compatibility and limits

The reader, editor, TiddlyWiki JSON format, and supported markup renderer are in place. This is **not a complete TiddlyWiki widget/macro runtime**, encrypted vault, or multi-user server. Notebooks with unsupported schemas are refused with an explanation. Use the explicit copy-only upgrade for T05.4; for older schemas, use JSON export and import with the archive limitations above.

Accent-insensitive search costs time when posts are written: folding takes roughly 1 ms per 20 KB of non-ASCII text (Greek, accented Latin), so large Greek imports take longer than in T05.3.

Import reads the whole JSON file into memory as text and parses one record at a time; export needs memory for one post at a time. T05.6's memory and performance figures are historical measurements, not T06.0 benchmarks. The read-only full check copies the content file to the temporary folder; if there is not enough space it says so (set `TMPDIR`, or use a normal open, which checks in place).

## Testing

From the extracted folder, run without Qt:

```sh
python3 -m unittest discover -s tests -v
python3 start_personal_wiki.py --check
python3 start_personal_wiki.py --prepare
```

Optional synthetic benchmark (creates disposable notebooks and backups). Open
and verification time grows with total bytes, so use `--text-kb` to match your
real posts (LLM conversations are often 10–50 KB):

```sh
python3 tests/benchmark_storage.py 1000 10000 50000
python3 tests/benchmark_storage.py 8000 --text-kb 20
```

Optional desktop smoke test without a display (requires PySide6):

```sh
QT_QPA_PLATFORM=offscreen WIKI_PREVIEW_MODE=qt python3 tests/gui_smoke_offscreen.py
```

See `RELEASE_NOTES.md` for measured results and remaining validation limits.
The authoritative research archive, historical C5 fixtures and prior engineering
checkpoints are not included. The desktop GUI has been exercised offscreen on Linux
(`tests/gui_smoke_offscreen.py`); it has not been acceptance-tested on Windows,
macOS or Raspberry Pi hardware, and the Raspberry Pi OS system SQLite (3.40) was
not available for testing.

See `app/LICENSE` for licensing.

## AI-assistance disclosure

This project was created by a human author with significant assistance from
an AI coding assistant (OpenAI’s ChatGPT / GPT-5.1 Thinking).

The AI was used for:

- Brainstorming the architecture and feature set.
- Iterating on the interpreter logic and JSON runtime design.
- Helping refine the GUI bridge and example scripts.
- Producing and polishing documentation like this README.

All code and decisions were reviewed and accepted by a human before being committed.

