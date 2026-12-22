"""Simulated clock. Time is counted in minutes from Monday 00:00 of Week 1."""

MINUTES_PER_DAY = 24 * 60
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def at(week, day, hour=0, minute=0):
    """Minutes since the start of the story. Day 1 is Monday."""
    return ((week - 1) * 7 + (day - 1)) * MINUTES_PER_DAY + hour * 60 + minute


def describe(t):
    days, rem = divmod(t, MINUTES_PER_DAY)
    week, day = divmod(days, 7)
    hours, minutes = divmod(rem, 60)
    return f"Week {week + 1}, {DAYS[day]} {hours:02d}:{minutes:02d}"


def day_of_week(t):
    """1 for Monday through 7 for Sunday."""
    return (t // MINUTES_PER_DAY) % 7 + 1


def minute_of_day(t):
    return t % MINUTES_PER_DAY


class Clock:
    def __init__(self, now=0):
        self.now = now

    def set(self, t):
        if t < self.now:
            raise ValueError("The simulated clock cannot go backwards")
        self.now = t

    def advance(self, minutes):
        self.set(self.now + minutes)
