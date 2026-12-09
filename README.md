# alarm-clock

A Python CLI alarm clock. A background job, **`alarm-clock-aj`**, owns the alarms, saves them in
a JSON file, and pushes ring messages to every terminal that has run `register`.
Standard library only: no web UI, no database, no third-party packages.

## Quick start

Requires Python 3.10+.

```powershell
cd C:\Users\ajant\source\repos\alarm-clock
pip install -e .                      # one time; lets you run the CLI from any folder
```

Terminal A (receives rings):

```powershell
alarm-clock launch                    # start the background job  -> "alarm-clock-aj launched (pid ...)"
alarm-clock status                    # -> "running"
alarm-clock register                  # wait here for rings (Ctrl+C to leave)
```

Terminal B (manages alarms):

```powershell
alarm-clock add "goto doctor" fixed "2026-Dec-25 09:30"
alarm-clock add "wake-up" recurring daily 07:00
alarm-clock add "gym" custom "Mon,Tue,Wed" 18:00
alarm-clock list
alarm-clock snooze 2 -m 5             # while alarm 2 is ringing
alarm-clock dismiss                   # dismiss all ringing alarms
alarm-clock delete 3
alarm-clock stop
```

`python -m alarm_clock ...` works the same as `alarm-clock ...`. For the full step-by-step
walkthrough, edge cases and the test plan, see [PLAN.md](PLAN.md).

## Commands

| Command | What it does |
|---|---|
| `launch` | Starts `alarm-clock-aj` in the background; prints `alarm is running` if it already is. |
| `status` | `running` (plus pid, alarm/ringing/listener counts) or `No Clock is found`. |
| `register` | Subscribes this terminal to ring messages until Ctrl+C or the clock stops. |
| `add MESSAGE fixed "YYYY-MMM-DD HH:MM"` | One-off alarm; prints the new id. |
| `add MESSAGE recurring daily HH:MM` | Every day. |
| `add MESSAGE custom Mon,Tue,Wed HH:MM` | Selected weekdays. |
| `list` | Every alarm with id, type, schedule, next ring and status. |
| `delete ID` | Removes an alarm. |
| `dismiss [all\|ID]` | Stops ringing alarms (default: all). |
| `snooze [all\|ID] [-m MINUTES]` | Postpones ringing alarms (default: all, 1 minute). |
| `stop` | Stops the background job. |
| `daemon` | Runs the job in the foreground (debugging). |

## Architecture

```
 ┌─────────── CLI (thin client) ───────────┐  JSON lines over   ┌──────── alarm-clock-aj (daemon) ────────┐
 │ launch ── spawns detached process ──────┼───────────────────▶│ ThreadingTCPServer ─▶ CommandDispatcher │
 │ status/add/list/delete/dismiss/         │ TCP 127.0.0.1:port │                           │             │
 │ snooze/stop ── one request, one reply ──┼───────────────────▶│                       AlarmService      │
 │ register ── long-lived connection ◀─────┼──── push "ring" ───│ AlarmScheduler (1 s tick) │  (one lock) │
 └─────────────────────────────────────────┘                    └───────────────────────────┼─────────────┘
                                                                                            ▼
                                                                     alarms.json (JsonAlarmRepository)
```

| Layer | Package | Responsibility |
|---|---|---|
| Domain | `alarm_clock/domain` | `Alarm` and its state changes, the `Schedule` types, parsing user input, `Clock`. No I/O. |
| Storage | `alarm_clock/storage` | `AlarmRepository` interface, JSON implementation, serializers. |
| IPC | `alarm_clock/ipc` | Wire format, socket line reader, runtime-file discovery, `DaemonClient`. |
| Daemon | `alarm_clock/daemon` | Use cases (`AlarmService`), scheduler, ring repeats, listeners, TCP server, wiring. |
| CLI | `alarm_clock/cli` | argparse, `CliController` (one method per command), output formatting, launcher. |

Dependencies point inwards: CLI and daemon depend on the domain, never the other way.
Objects are wired together only in two places: `daemon/daemon_app.py` and `cli/main.py`.

### Alarm lifecycle

```
 add ─▶ SCHEDULED ──due──▶ first ring heard by ≥1 listener ─▶ RINGING ──(repeat every 2 s)──┐
          ▲                        │                            │   │                       │
          │                        └─ heard by nobody ─▶ SKIPPED│   └─snooze─▶ SNOOZED ─due─┘
          │                     (fixed: final; recurring:       │
          │                      waits for next occurrence)  dismiss
          └──────── recurring: next occurrence ◀────────────────┤
                    fixed: COMPLETED ◀──────────────────────────┘
```

## Architecture decisions

Each decision lists what we chose, why, and what it costs.

### AD-1 · A background daemon plus a thin CLI

- **Decision:** a long-running process (`alarm-clock-aj`) holds all alarms and does the timing; every CLI call is a short client of it.
- **Why:** alarms have to ring while no command is running, and several terminals must see the same alarms. A single owner of the state avoids two processes racing on the file.
- **Cost:** the user has to `launch` the clock first; every command other than `launch`/`status` reports `No Clock is found` until they do.

### AD-2 · Localhost TCP on a port the OS picks, found through a runtime file

- **Decision:** the daemon binds `127.0.0.1:0` and writes `alarm-clock-aj.runtime.json` (`name`, `pid`, `port`, `started_at`). Clients read that file to connect.
- **Why:** behaves the same on Windows, macOS and Linux with the standard library. Unix sockets and named pipes differ per OS. Letting the OS choose the port avoids clashes.
- **Cost:** any local process can connect (no authentication), and a crashed daemon leaves a stale runtime file behind (handled by AD-4).

### AD-3 · JSON lines: request/response plus one push stream

- **Decision:** one JSON object per line. Ordinary commands send `{"command", "args"}` and get `{"ok", "data" | "error"}`. `register` keeps its connection open, and the daemon pushes `{"event": "ring" | "shutdown"}` down it.
- **Why:** easy to read in a log, easy to debug, and push delivery means listeners never have to poll.
- **Cost:** no versioning of the protocol, so the CLI and daemon must come from the same checkout (restart the daemon after upgrading).

### AD-4 · "Running" means a ping answered by the right name

- **Decision:** `status`/`launch` read the runtime file, connect and `ping`. The daemon counts as running only if it replies with name `alarm-clock-aj`. Anything else is "No Clock is found", and `launch` starts a fresh daemon over the stale file.
- **Why:** a pid check alone is unreliable (pids are reused). A ping proves the daemon actually answers.
- **Cost:** two `launch` commands at exactly the same instant could start two daemons (not locked).

### AD-5 · One JSON file, written atomically

- **Decision:** `alarms.json` holds `last_id` and every alarm. Each change writes a temp file, then `os.replace`. A corrupt file is renamed to `alarms.json.corrupt` and the daemon starts empty (logged).
- **Why:** the brief rules out a database. An atomic replace means a crash mid-write never leaves a half-written file.
- **Cost:** the whole file is rewritten on every change. That's fine for hundreds of alarms, not for millions.

### AD-6 · Validation and rules live in the daemon

- **Decision:** the CLI sends the raw schedule words (`daily 07:00`, `Mon,Tue 18:00`). `ScheduleParser` inside the daemon validates them and returns readable errors.
- **Why:** one source of truth; any future client gets the same rules for free.
- **Cost:** a typo needs a round trip to the daemon, so `add` with a bad date fails only when the clock is running.

### AD-7 · Polymorphic schedules with registries (Open/Closed)

- **Decision:** a `Schedule` base class has `next_occurrence(after)`, `describe()` and `to_dict()`, implemented by `FixedSchedule`, `DailySchedule` and `WeeklySchedule`. `ScheduleParser` and `ScheduleSerializer` map type names to classes.
- **Why:** a new alarm type (e.g. "monthly") is one new class plus one registry line. `Alarm`, `AlarmService` and the scheduler don't change.
- **Cost:** three small places to touch per new type (class, parser entry, serializer entry).

### AD-8 · A one-second polling tick instead of per-alarm timers

- **Decision:** `AlarmScheduler` wakes every second, asks `AlarmService` for alarms with `next_ring_at <= now`, and rings them.
- **Why:** very simple. It survives system sleep and wall-clock changes, and alarms that came due while the daemon was down ring as soon as it starts.
- **Cost:** a ring can be up to about 1 second late, and the process wakes every second even when idle (negligible).

### AD-9 · Ringing persists, repeating every 2 seconds until answered

- **Decision:** a ringing alarm stays `ringing` (saved to disk) until `dismiss` or `snooze`. `RingRepeater` re-sends it to all listeners every 2 seconds (`RING_REPEAT_SECONDS`). It tracks the last send time in memory only.
- **Why:** behaves like a real alarm; it keeps going until someone acts. A terminal that registers late gets the ringing alarms straight away.
- **Cost:** an unanswered alarm repeats forever (auto-stop is future work). After a daemon restart, repeats resume immediately.

### AD-10 · Every listener gets every ring; an unheard first ring is "skipped"

- **Decision:** each ring is broadcast to all registered terminals. If the *first* ring reaches nobody, the alarm is marked `skipped`: a fixed alarm stays skipped, and a recurring one moves to its next occurrence. If later repeats reach nobody, the alarm is *not* skipped.
- **Why:** having no listener is normal, not an error, but the user should be able to see in `list` that an alarm went unheard. Once someone has heard it, it stays ringing until they act.
- **Cost:** a skipped alarm can't be dismissed or snoozed (it isn't ringing); it simply shows up in `list`.

### AD-11 · Threads with one service lock and a write lock per listener

- **Decision:** a `ThreadingTCPServer` (one thread per connection) plus one scheduler thread. Every `AlarmService` method takes one re-entrant lock, and each `ListenerChannel` has its own write lock.
- **Why:** the simplest correct model for a handful of connections. The per-listener lock stops a scheduler push and a register replay from mixing their bytes.
- **Cost:** doesn't scale to thousands of listeners (not a goal).

### AD-12 · Local wall-clock time, minute precision

- **Decision:** times are naive local datetimes; schedules are `HH:MM`, with seconds dropped.
- **Why:** matches how people set alarms and keeps the input format short.
- **Cost:** no time zones. Around a daylight-saving change, an alarm can ring an hour early/late or twice.

### AD-13 · Ids are never reused

- **Decision:** `last_id` is saved and only ever increases, so deleting alarm 4 means the next alarm is 5.
- **Why:** an old command like `dismiss 4` can never hit a different, newer alarm by accident.
- **Cost:** ids leave gaps.

### AD-14 · A truly detached launch; the pid is reported by the daemon

- **Decision:** `launch` runs `python -m alarm_clock daemon` with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` on Windows (`start_new_session` elsewhere). Its output goes to `alarm-clock-aj.log`. `launch` waits until the daemon answers a ping and prints the pid from that reply.
- **Why:** the clock must outlive the terminal that started it. The pid comes from the ping because, on Windows, a venv's `python.exe` is a stub that starts the real interpreter, so the spawned pid is the wrong one.
- **Cost:** startup errors go to the log file, not the console; `launch` names the log on failure.

### AD-15 · Ctrl+C-friendly sockets on Windows

- **Decision:** the client waits on its socket with short timeouts (0.5 s), using its own `SocketLineReader` so a timeout never loses buffered data. The daemon waits for `stop` in 0.5 s slices.
- **Why:** on Windows, a socket blocked indefinitely doesn't respond to Ctrl+C until data arrives.
- **Cost:** a few extra wake-ups per second while `register` is waiting.

### AD-16 · Code standards: SOLID, one class per file, ≤ 50 lines per function

- **Decision:** each class sits in its own file and has a single responsibility. Collaborators are injected, including `Clock` (so tests can control time) and the repository interface. No function exceeds 50 lines (the longest is about 20). Names describe what a value is (`next_ring_at`, `schedule_tokens`, `listener_registry`).
- **Why:** the brief's standards, and it keeps each part testable on its own.
- **Cost:** more files (about 40 small modules) than a single-script approach.

## Files at runtime

Stored in `~\.alarm-clock-aj\`; set the `ALARM_CLOCK_HOME` environment variable to use a different folder.

| File | Purpose |
|---|---|
| `alarms.json` | Saved alarms and the last id handed out. |
| `alarm-clock-aj.runtime.json` | pid and port of the running daemon (deleted on `stop`). |
| `alarm-clock-aj.log` | Daemon log: start/stop, rings, skipped alarms, errors. |

## Known limitations

- Rings are console text plus the terminal bell; no audio playback.
- No time zones (AD-12), no auth on the local socket (AD-2), no launch lock (AD-4).
- Automated tests are planned (see PLAN.md, section 5) but not written yet.
