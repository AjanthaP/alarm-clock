# Alarm Clock (`alarm-clock-aj`) — Plan

A Python CLI alarm clock. A background daemon (`alarm-clock-aj`) owns the alarms and rings
them; the CLI talks to it over a local socket. Alarms are persisted in a JSON file.
Pure standard library — no web UI, no database, no third-party packages.

---

## 0. Try it now (manual test instructions)

Requirements: Python 3.10+.

**One-time setup** (from the repo root). Without it, `python -m alarm_clock` only works when your
current folder is the repo root; from anywhere else you get `No module named alarm_clock`.

```powershell
cd C:\Users\ajant\source\repos\alarm-clock
pip install -e .
```

After that, `python -m alarm_clock ...` and the shorter `alarm-clock ...` work from any folder
(`-e` = editable: code changes take effect without reinstalling). If you skip the install,
just `cd` into the repo root in every terminal you use.

Open **two terminals**.

### Terminal A — start the clock and listen for rings

```powershell
python -m alarm_clock status          # -> No Clock is found
python -m alarm_clock launch          # -> alarm-clock-aj launched (pid ...)
python -m alarm_clock launch          # -> alarm is running
python -m alarm_clock status          # -> running
python -m alarm_clock register        # blocks; ring messages appear here (Ctrl+C to quit)
```

### Terminal B — create, inspect and control alarms

```powershell
# 1. Fixed one-off alarm, 1 minute from now  (format YYYY-MMM-DD HH:MM)
$at = (Get-Date).AddMinutes(1).ToString("yyyy-MMM-dd HH:mm", [cultureinfo]::InvariantCulture)
python -m alarm_clock add "goto doctor" fixed "$at"            # -> Alarm added. id: 1 ...

# 2. Daily recurring alarm, 2 minutes from now
$hm = (Get-Date).AddMinutes(2).ToString("HH:mm")
python -m alarm_clock add "wake-up" recurring daily $hm         # -> Alarm added. id: 2 ...

# 3. Custom weekdays recurring alarm
python -m alarm_clock add "gym" custom "Mon,Tue,Wed" 18:00      # -> Alarm added. id: 3 ...
python -m alarm_clock add "yoga" custom "[Sat, Sun]" 07:30      # brackets/spaces also accepted

python -m alarm_clock list
```

Wait for the first minute to pass. **Terminal A** prints this line, **repeated every 2 seconds**
until you snooze or dismiss the alarm:

```
*** ALARM *** [1] 2026-Dec-10 14:31  goto doctor   (dismiss 1 | snooze 1)
*** ALARM *** [1] 2026-Dec-10 14:31  goto doctor   (dismiss 1 | snooze 1)
...
```

If you already had a clock running from an older version, run `stop` then `launch` so the
background job picks up the latest code.

Then in **Terminal B**, step by step (snooze/dismiss only work on an alarm that is *ringing right now*):

```powershell
# Step 1 - while alarm 1 is ringing: snooze it (default 1 minute)
python -m alarm_clock snooze 1            # -> Snoozed alarm(s) 1 for 1 min (until ...)
python -m alarm_clock list                # alarm 1 -> snoozed

# Step 2 - about 1 minute later Terminal A shows alarm 1 again, and alarm 2 rings too
python -m alarm_clock list                # alarms 1 and 2 -> ringing
python -m alarm_clock dismiss 1           # dismiss only alarm 1
python -m alarm_clock dismiss             # dismiss ALL remaining ringing alarms (same as: dismiss all)

# Step 3 - check the results and clean up
python -m alarm_clock list                # 1 -> completed, 2 -> scheduled for tomorrow, 3 -> next Mon/Tue/Wed
python -m alarm_clock delete 3            # -> Alarm 3 (gym) deleted.
python -m alarm_clock stop                # Terminal A prints "shutting down" + "Disconnected"
python -m alarm_clock status              # -> No Clock is found
```

Other snooze forms (use while something is ringing): `snooze 2 -m 5` (one alarm, 5 minutes),
`snooze` (all ringing alarms, 1 minute), `snooze all -m 10`.

### Error cases worth trying

Run these with the clock running (`launch` again if you stopped it).

```powershell
python -m alarm_clock add "past" fixed "2020-Jan-01 10:00"     # Error: ... is in the past
python -m alarm_clock add "bad" recurring daily 25:00           # Error: invalid time
python -m alarm_clock add "bad" custom "Funday" 10:00           # Error: unknown weekday
python -m alarm_clock delete 999                                # Error: Alarm 999 not found
python -m alarm_clock dismiss 2                                 # Error: Alarm 2 is not ringing (status: scheduled)
python -m alarm_clock dismiss                                   # Error: No alarm is ringing right now
```

Persistence check: `stop`, then `launch` again, then `list` — the alarms are still there.

### Edge cases worth trying

```powershell
# A. Nobody registered -> no error, alarm is marked "skipped"
#    (close every `register` terminal first)
$at = (Get-Date).AddMinutes(1).ToString("yyyy-MMM-dd HH:mm", [cultureinfo]::InvariantCulture)
python -m alarm_clock add "nobody hears me" fixed "$at"
# ...wait for that minute to pass...
python -m alarm_clock list        # status: skipped, next ring: -  (recurring alarms show skipped + next occurrence)

# B. Several listeners -> every one receives the ring
#    run `python -m alarm_clock register` in two or more terminals, then:
$hm = (Get-Date).AddMinutes(1).ToString("HH:mm")
python -m alarm_clock add "everyone" recurring daily $hm
python -m alarm_clock status      # shows "listeners 2"; both terminals print the *** ALARM *** line
```

Sandbox tip: set `$env:ALARM_CLOCK_HOME = "$PWD\.sandbox"` to keep state/log files out of
your home directory (default: `~\.alarm-clock-aj\`). The daemon log is `alarm-clock-aj.log` there.

---

## 1. Scope

| Command | Behaviour |
|---|---|
| `launch` | Start background job `alarm-clock-aj` if it is not running; otherwise print `alarm is running`. |
| `status` | Print `running` if the job answers a ping, otherwise `No Clock is found`. |
| `register` | Subscribe this terminal to ring messages (alarm time + message). Blocks until Ctrl+C or the clock stops. |
| `add MESSAGE fixed "YYYY-MMM-DD HH:MM"` | One-off alarm. Prints the new alarm id. |
| `add MESSAGE recurring daily HH:MM` | Daily recurring alarm. |
| `add MESSAGE custom Mon,Tue,Wed HH:MM` | Recurring on selected weekdays. |
| `list` | All alarms: id, message, type, schedule, next ring, status. |
| `delete ID` | Delete an alarm. |
| `dismiss [all\|ID]` | Dismiss ringing alarms (default: all). |
| `snooze [all\|ID] [-m MINUTES]` | Postpone ringing alarms (default: all, 1 minute). |
| `stop` | Stop the daemon (extra — needed for clean shutdown and testing). |
| `daemon` | Run the daemon in the foreground (internal; used by `launch`, handy for debugging). |

Out of scope: sound playback, time zones (local wall-clock time is used), multiple clocks,
authentication on the local socket.

---

## 2. Architecture (from the whiteboard)

```
 ┌──────────────── CLI (UI) ───────────────┐   JSON lines over    ┌──── Background service ────┐
 │ launch  ── spawns detached process ─────┼──────────────────────▶ alarm-clock-aj (daemon)    │
 │ status / add / delete / list /          │   TCP 127.0.0.1:<port>│  ThreadingTCPServer        │
 │ dismiss / snooze / stop ── request ─────┼──────────────────────▶│  CommandDispatcher         │
 │ register ── long-lived connection ◀─────┼──── push "ring" ──────│  AlarmScheduler (1s tick)  │
 └─────────────────────────────────────────┘                       └────────────┬───────────────┘
                                                                                │ load / save
                                                                       ┌────────▼────────┐
                                                                       │ JSON data store │
                                                                       │  alarms.json    │
                                                                       └─────────────────┘
```

* **Discovery.** The daemon binds to `127.0.0.1` on an OS-chosen port and writes
  `alarm-clock-aj.runtime.json` (`name`, `pid`, `port`, `started_at`). Clients read it and
  `ping`; "running" means the ping is answered *and* the name is `alarm-clock-aj`. A stale
  runtime file (crashed daemon) is treated as "not running" and is overwritten by `launch`.
* **Protocol.** One JSON object per line.
  Request `{"command": "add", "args": {...}}` → response `{"ok": true, "data": {...}}` or
  `{"ok": false, "error": "..."}`. `register` keeps the connection open; the daemon pushes
  `{"event": "ring", ...}` and `{"event": "shutdown"}`.
* **Why TCP and not a Unix socket / named pipe:** works identically on Windows, macOS and Linux
  with the standard library.
* **Concurrency.** `AlarmService` guards all state with one lock. Each listener connection
  has its own write lock so scheduler broadcasts and replays never interleave.

### Alarm lifecycle

```
 add ──▶ SCHEDULED ──(next_ring_at <= now)──▶ broadcast to listeners
            ▲  ▲                                 │
            │  │       delivered to >= 1 ────────┤──── delivered to 0 listeners
            │  │                                 ▼                 ▼
            │  │                              RINGING           SKIPPED (recurring: waits for next
            │  │                     dismiss ───┤  │ snooze         occurrence; fixed: stays skipped)
            │  └── recurring: next occurrence ◀─┘  ▼
            │      fixed: COMPLETED             SNOOZED ──(snooze time reached)──▶ broadcast again
            └───────────────────────────────────────────────────────────────────────────────────┘
```

* A ringing alarm stays ringing until dismissed or snoozed (it survives daemon restarts), and
  its ring message is **re-sent to every listener every 2 seconds** (`RING_REPEAT_SECONDS`).
  `RingRepeater` tracks the last send time per alarm in memory; the scheduler ticks every second.
* Alarms missed while the daemon was down ring as soon as it starts again.
* When a listener registers it immediately receives every alarm that is currently ringing.

### Edge cases

| Case | Behaviour |
|---|---|
| **No CLI registered when an alarm fires** | Not an error. The broadcast reaches 0 listeners, so the alarm is marked `skipped` (logged as a warning in the daemon log). A fixed alarm stays `skipped` and never rings again. A recurring/custom alarm shows `skipped` with its next occurrence and rings normally next time. Skipped alarms are not replayed to listeners that register later, and `dismiss`/`snooze` on them reports "not ringing". |
| **All listeners leave while an alarm is ringing** | The first ring was heard, so the alarm keeps ringing. Its 2-second repeats reach nobody (no error), and a terminal that registers again gets it straight away. Only an unheard *first* ring marks an alarm `skipped`. |
| **Several CLIs registered** | Every registered terminal receives every ring (`ListenerRegistry.broadcast`). Each connection has its own write lock, so pushes never interleave. |
| **A listener's terminal was closed without Ctrl+C** | Its send fails, it is dropped from the registry, and the others still receive the ring. If it was the only one, the alarm counts as unheard and is skipped. |
| **Daemon was down when an alarm was due** | Rings (or is skipped, if nobody is listening) right after the next `launch`. |
| **`stop` while listeners are connected** | Listeners get a `shutdown` event, then print "Disconnected". |

---

## 3. Code layout (one class per file)

```
alarm_clock/
  __main__.py                     python -m alarm_clock entry point
  constants.py                    JOB_NAME, formats, defaults
  config/app_paths.py             AppPaths            – state/runtime/log file locations
  domain/
    alarm.py                      Alarm               – entity + state transitions
    alarm_status.py               AlarmStatus         – enum
    alarm_error.py                AlarmError          – user-facing domain error
    clock.py                      Clock               – injectable "now" (testability)
    schedule.py                   Schedule            – abstract: next_occurrence/describe/to_dict
    fixed_schedule.py             FixedSchedule       – one-off datetime
    daily_schedule.py             DailySchedule       – every day at HH:MM
    weekly_schedule.py            WeeklySchedule      – chosen weekdays at HH:MM
    schedule_parser.py            ScheduleParser      – CLI tokens -> Schedule
  storage/
    schedule_serializer.py        ScheduleSerializer  – Schedule <-> dict
    alarm_serializer.py           AlarmSerializer     – Alarm <-> dict
    alarm_repository.py           AlarmRepository     – abstract persistence port
    json_alarm_repository.py      JsonAlarmRepository – atomic JSON file implementation
  ipc/
    message_codec.py              MessageCodec        – JSON-lines encode/decode
    socket_line_reader.py         SocketLineReader    – Ctrl+C friendly line reader
    runtime_info.py               RuntimeInfo         – pid/port record
    runtime_info_store.py         RuntimeInfoStore    – read/write/clear runtime file
    clock_not_found_error.py      ClockNotFoundError
    daemon_client.py              DaemonClient        – request/response + listen
  daemon/
    alarm_service.py              AlarmService        – use cases (add/list/delete/dismiss/snooze/ring)
    listener_channel.py           ListenerChannel     – one registered CLI connection
    listener_registry.py          ListenerRegistry    – set of channels + broadcast
    alarm_notifier.py             AlarmNotifier       – builds ring events, broadcasts/replays
    alarm_scheduler.py            AlarmScheduler      – background tick thread (ring + repeat)
    ring_repeater.py              RingRepeater        – which ringing alarms are due a 2 s repeat
    command_dispatcher.py         CommandDispatcher   – command name -> handler
    connection_handler.py         ConnectionHandler   – per-connection socket handler
    alarm_daemon_server.py        AlarmDaemonServer   – ThreadingTCPServer + dependencies
    daemon_app.py                 DaemonApp           – composition root + run loop
  cli/
    cli_parser_builder.py         CliParserBuilder    – argparse definition
    daemon_launcher.py            DaemonLauncher      – spawn detached daemon, wait for ready
    output_formatter.py           OutputFormatter     – tables and ring lines
    cli_controller.py             CliController       – one method per command
    main.py                       main()              – CLI composition root
```

### SOLID mapping

* **S** – every class has one reason to change (e.g. parsing vs. serialising vs. persisting a schedule are three classes).
* **O** – new alarm types are added by writing a new `Schedule` subclass and registering it in
  `ScheduleParser` / `ScheduleSerializer`; `Alarm`, `AlarmService` and the scheduler are untouched.
  New commands are a new handler entry in `CommandDispatcher` + `CliController`.
* **L** – all `Schedule` subclasses honour the same contract (`next_occurrence(after)` returns a
  datetime strictly after `after`, or `None`).
* **I** – small interfaces: `AlarmRepository` (5 methods), `Schedule` (3 methods), `Clock` (1 method).
* **D** – `AlarmService` depends on the `AlarmRepository` abstraction and an injected `Clock`;
  concrete wiring lives only in the composition roots (`DaemonApp`, `cli/main.py`).

### Coding standards applied

Modular packages; one class per file; no function/method over 50 lines; descriptive names
(`next_ring_at`, `schedule_tokens`, `listener_registry` rather than `t`, `x`, `lst`); type hints throughout.

---

## 4. Persisted state (`alarms.json`)

```json
{
  "last_id": 3,
  "alarms": [
    {"alarm_id": 1, "message": "goto doctor", "status": "scheduled",
     "next_ring_at": "2026-12-11T09:30:00",
     "schedule": {"type": "fixed", "ring_at": "2026-12-11T09:30:00"}},
    {"alarm_id": 2, "message": "wake-up", "status": "scheduled",
     "next_ring_at": "2026-12-11T07:00:00",
     "schedule": {"type": "recurring", "time": "07:00"}},
    {"alarm_id": 3, "message": "gym", "status": "scheduled",
     "next_ring_at": "2026-12-14T18:00:00",
     "schedule": {"type": "custom", "days": ["Mon", "Tue", "Wed"], "time": "18:00"}}
  ]
}
```

Writes are atomic (`write tmp` + `os.replace`). A corrupt file is moved to `alarms.json.corrupt`
and the daemon starts with an empty store (logged).

---

## 5. Tests to be added (pytest)

The automated suite is planned but **not written yet**. Proposed layout `tests/`, with a
`FakeClock(Clock)` and `tmp_path`-based `ALARM_CLOCK_HOME` so no real time or home dir is used.

### Unit — domain
| Test | Expectation |
|---|---|
| `FixedSchedule.next_occurrence` before/after ring time | returns ring time / `None` |
| `DailySchedule` before HH:MM, exactly at HH:MM, after HH:MM | today / tomorrow / tomorrow |
| `WeeklySchedule` same day earlier, same day later, wrap to next week | correct weekday, never `<= after` |
| `WeeklySchedule` with duplicate days / empty days | de-duplicated / `ValueError` |
| `ScheduleParser` fixed `2026-Dec-25 09:30`, lowercase month, `datetime[...]` wrapper | parsed |
| `ScheduleParser` fixed in the past / bad format | `AlarmError` with helpful message |
| `ScheduleParser` recurring `daily 07:00`, `07:00`, `25:00`, `7:5` | ok, ok, error, error |
| `ScheduleParser` custom `Mon,Tue,Wed`, `[Mon, Tue]`, `Monday`, `Funday`, missing time | ok, ok, ok, error, error |
| `ScheduleParser` unknown type | `AlarmError` listing supported types |
| `Alarm.is_due` per status | only SCHEDULED/SNOOZED with `next_ring_at <= now` |
| `Alarm.dismiss` fixed vs recurring | COMPLETED vs SCHEDULED at next occurrence |
| `Alarm.snooze` | SNOOZED, `next_ring_at = until` |
| `Alarm.skip` fixed vs recurring | SKIPPED with `next_ring_at = None` (never due again) vs SKIPPED with next occurrence (due again) |

### Unit — storage / IPC
| Test | Expectation |
|---|---|
| `AlarmSerializer` / `ScheduleSerializer` round-trip for all 3 types | equal objects |
| `JsonAlarmRepository` save → new instance → find_all | persisted; ids keep increasing after delete |
| `JsonAlarmRepository` corrupt file | backed up, empty store |
| `MessageCodec` encode/decode; non-object JSON | round-trip; `ValueError` |
| `SocketLineReader` partial chunks, multiple lines per chunk, EOF | correct lines, `None` at EOF |
| `RuntimeInfoStore` write/read/clear; missing/garbled file | round-trip; `None` |

### Unit — service / daemon
| Test | Expectation |
|---|---|
| `AlarmService.add_alarm` | sequential ids, `next_ring_at` set, empty message rejected |
| `ring_due_alarms` with FakeClock advanced | due alarms become RINGING exactly once |
| `dismiss(None)` with nothing ringing | `AlarmError("No alarm is ringing")` |
| `dismiss(id)` on non-ringing alarm | `AlarmError` |
| `snooze` default 1 min, custom minutes, `minutes < 1` | correct `next_ring_at`; error |
| `delete_alarm` unknown id | `AlarmError` |
| `CommandDispatcher` unknown command / missing args / AlarmError | `{"ok": false, "error": ...}` |
| `ListenerRegistry.broadcast` with a broken channel | broken channel removed, others still receive |
| `ListenerRegistry.broadcast` with 3 channels | all 3 receive the identical message; returns 3 |
| `AlarmNotifier` ring event shape | `event, alarm_id, message, ring_time, alarm_type` |
| `AlarmNotifier.notify_ringing` with 0 listeners | no exception; returns the alarm's id as unheard |
| `AlarmScheduler.tick` with 0 listeners | fixed alarm -> SKIPPED, recurring -> SKIPPED + next occurrence; no exception |
| `AlarmService.skip_unheard` on an alarm already dismissed | left unchanged (only RINGING alarms are skipped) |
| `RingRepeater.due_for_repeat` with fake monotonic clock at +1 s / +2 s / +4 s | not due / due / due |
| `RingRepeater` alarm with no record (ringing before restart) | due immediately |
| `RingRepeater` alarm dismissed then rings again later | old record forgotten; treated as new |
| `AlarmScheduler.tick` x3 with a ringing alarm (fake clocks) | first ring + 1 repeat per 2 s; repeats stop after dismiss/snooze |
| `AlarmScheduler` repeat with 0 listeners | alarm stays RINGING (not skipped), no exception |

### Integration (in-process daemon on port 0, temp dir)
* `DaemonClient` add → list → delete round-trip.
* Registered listener receives a `ring` event when FakeClock passes the alarm time.
* Two registered listeners both receive the same `ring` event; `ping` reports `listener_count == 2`.
* No listener registered: alarm becomes `skipped`, daemon keeps running, `list` shows it.
* Listener registering while an alarm is already ringing receives it immediately.
* `stop` → listener receives `shutdown`, runtime file removed, `ping` returns `None`.

### End-to-end (subprocess, slow marker)
* `status` → "No Clock is found"; `launch` → launched; `launch` → "alarm is running";
  `status` → "running"; `stop`.
* Stale runtime file (dead pid / closed port) → `status` says not found, `launch` succeeds.
* Persistence across `stop`/`launch`.

### Code-standard checks
* AST scan of `alarm_clock/`: no function longer than 50 lines; at most one top-level class per module.

---

## 6. Limitations & future work

* Ring is a console message (+ terminal bell); no audio file playback.
* Auto-dismiss (or auto-skip) after ringing for N minutes; today an unanswered alarm repeats indefinitely.
* Configurable repeat interval per alarm (currently the global `RING_REPEAT_SECONDS = 2`).
* `edit` command; per-alarm snooze defaults; `list --active` filter.
* Single-instance launch race (two `launch` calls in the same instant) is not locked.
* Local socket is unauthenticated (any local user process could talk to it).
