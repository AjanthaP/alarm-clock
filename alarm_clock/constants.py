"""Application-wide constants."""

JOB_NAME = "alarm-clock-aj"
HOME_ENV_VAR = "ALARM_CLOCK_HOME"
DATETIME_DISPLAY_FORMAT = "%Y-%b-%d %H:%M"
TIME_DISPLAY_FORMAT = "%H:%M"
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LOCAL_HOST = "127.0.0.1"
DEFAULT_SNOOZE_MINUTES = 1
SCHEDULER_TICK_SECONDS = 1.0
RING_REPEAT_SECONDS = 2.0  # a ringing alarm is re-sent to listeners this often
