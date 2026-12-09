# alarm-clock

A Python CLI alarm clock. A background job (`alarm-clock-aj`) keeps the alarms in a JSON
file and pushes ring messages to every terminal that ran `register`.

```powershell
python -m alarm_clock launch
python -m alarm_clock add "wake-up" recurring daily 07:00
python -m alarm_clock register
```

For the full design, try-it-now steps and the test plan, see [PLAN.md](PLAN.md).
