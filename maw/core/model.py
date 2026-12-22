"""The records that make up the shared workforce model."""
from dataclasses import dataclass, fields
from decimal import Decimal

ALLOW = "ALLOW"
DENY = "DENY"
REVIEW = "HUMAN_REVIEW"

AGENT_STATUSES = ("proposed", "active", "restricted", "suspended", "retired")
CANNOT_EXECUTE = ("proposed", "suspended", "retired")
STOP_REASONS = ("missing_evidence", "conflicting_sources", "outside_mandate", "other")
EFFORT_CATEGORIES = ("verification", "rework", "administration", "exception")
WORKING_HOURS = (9 * 60, 18 * 60)  # 09:00 to 18:00, Monday to Friday

# Chapter 1: what kind of thing is it, judged by how it selects and carries out its actions?
# The kind decides what management it needs.
KINDS = ("assistant", "workflow", "agent")
# Chapter 1: recorded beside the kind, never as part of it.
INITIATIONS = ("person", "schedule", "event")     # who or what starts it
OVERSIGHT = ("approval", "review", "none")        # a person approves before effect, reviews after, or neither
# Chapter 2: how a task is assessed and who is chosen to do it.
CONSEQUENCES = ("low", "medium", "high")
ASSIGNMENTS = ("person", "agent with review", "agent", "measure first")
# Chapter 3: a step is either work or the review of someone else's work.
STEP_KINDS = ("work", "review")


@dataclass
class Person:
    person_id: str
    name: str
    role: str
    nominal_hours: int
    available_hours: int


@dataclass
class Agent:
    agent_id: str
    name: str
    kind: str
    purpose: str
    owner: str
    reviewer: str
    status: str = "proposed"
    mandate_version: int = 0
    origin: str = "kellbrook"       # Chapter 1: the firm's own, or the client's
    built_by: str = ""              # Chapter 1: who set it up, if anyone knows
    acts_externally: bool = False   # Chapter 1: can its output reach the client unseen?
    initiation: str = ""            # Chapter 1: who or what starts it (not part of the kind)
    oversight: str = ""             # Chapter 1: approval, review or none (not part of the kind)


_SET_FIELDS = ("permitted_tasks", "permitted_data", "prohibited_tasks",
               "approval_tasks", "restricted_tasks", "approvers")


@dataclass(frozen=True)
class Mandate:
    """Never edited. A change creates a new version."""
    agent_id: str
    version: int
    purpose: str
    permitted_tasks: frozenset
    permitted_data: frozenset
    prohibited_tasks: frozenset
    approval_tasks: frozenset
    restricted_tasks: frozenset
    approvers: frozenset
    spending_limit: Decimal
    stopping_rule: str
    review_week: int
    issued_by: str

    def to_data(self):
        data = {f.name: getattr(self, f.name) for f in fields(self)}
        for name in _SET_FIELDS:
            data[name] = sorted(data[name])
        data["spending_limit"] = str(self.spending_limit)
        return data

    @classmethod
    def from_data(cls, data):
        values = dict(data)
        for name in _SET_FIELDS:
            values[name] = frozenset(values[name])
        values["spending_limit"] = Decimal(values["spending_limit"])
        return cls(**values)


@dataclass(frozen=True)
class Request:
    request_id: str
    agent_id: str
    task: str
    data_scope: str
    estimated_cost: str
    submitted_at: int


@dataclass(frozen=True)
class Ruling:
    decision: str
    reason: str
    mandate_version: int


@dataclass
class Approval:
    """Bound to one request, one agent and one mandate version. Used once."""
    approval_id: str
    request_id: str
    agent_id: str
    mandate_version: int
    task: str
    data_scope: str
    estimated_cost: str
    approver: str
    granted_at: int
    used: bool = False
    revoked: bool = False


# LISTING 4.2 START
@dataclass
class StoppedItem:
    item_id: str
    agent_id: str
    reason: str
    description: str
    opened_at: int
    assigned_to: str = ""
    effort_minutes: int = 0   # minutes people actually worked on it
    cleared_at: int = -1      # -1 while the item is still open

    @property
    def elapsed_minutes(self):
        """How long the item waited, from stopping to clearing."""
        if self.cleared_at < 0:
            return None
        return self.cleared_at - self.opened_at
# LISTING 4.2 END


@dataclass(frozen=True)
class Decision:
    decision_id: str
    kind: str
    subject: str
    choice: str
    rationale: str
    evidence: tuple
    decided_by: str
    decided_at: int
    conditions: str = ""
    checker: str = ""


@dataclass(frozen=True)
class Effort:
    """One block of human time, logged in exactly one category."""
    person_id: str
    agent_id: str
    category: str
    minutes: int
    at: int
    note: str = ""


# LISTING 2.2 START
@dataclass
class Task:
    task_id: str
    description: str
    consequence: str          # low, medium or high
    reversible: bool          # can a mistake be undone before it does harm?
    weekly_volume: int        # how many times a week the work is done
    learning_value: str       # low, some or high: what people learn from it
    timed_minutes: int = 0    # total of the timings taken by hand
    timings: int = 0          # how many times the work was timed
    assignment: str = ""      # person, agent with review, agent, measure first

    @property
    def baseline_minutes(self):
        """Average minutes per unit, measured by hand. None until measured."""
        if self.timings == 0:
            return None
        return self.timed_minutes / self.timings
# LISTING 2.2 END


@dataclass
class Step:
    """One piece of work on the map, done by a person, an agent or another party."""
    step_id: str
    description: str
    done_by: str
    kind: str = "work"
    workstream: str = ""
    allocation: dict = None   # person to minutes a week; empty for agents and other parties

    def __post_init__(self):
        if self.allocation is None:
            self.allocation = {}


@dataclass
class Handoff:
    """Work or information passing from one step to the next."""
    handoff_id: str
    from_step: str
    to_step: str
    what: str
    receiver: str = ""        # the person on the receiving end; empty if nobody
    minutes: int = 0          # minutes a week the receiver spends receiving and acting on it


# Chapter 5: what success means for an agent, and what must not be traded for it.
MEASURE_KINDS = ("target", "balancing", "limit")
DIRECTIONS = ("at_most", "at_least")
# What happens when a measure is missed. Each kind has a default; block_release is chosen
# only for a balancing measure or limit that must stop publication.
MEASURE_CONSEQUENCES = ("record_shortfall", "mark_provisional", "require_intervention", "block_release")
DEFAULT_CONSEQUENCE = {"target": "record_shortfall", "balancing": "mark_provisional",
                       "limit": "require_intervention"}
# How a stopped item was cleared. Only "word_only" leaves a status without evidence.
RESOLUTIONS = ("evidence", "refused", "unresolved", "word_only")


# LISTING 5.1 START
@dataclass(frozen=True)
class Measure:
    """One line on an agent's objectives sheet."""
    measure_id: str
    name: str
    kind: str               # target, balancing or limit
    direction: str          # at_most or at_least
    threshold: Decimal      # the result must stay on the right side of this
    consequence: str        # if missed: record_shortfall, mark_provisional,
                            # require_intervention or block_release
    reader: str             # the named person who reads it and acts on it
    balances: str = ""      # the target it protects; empty for the target itself
    percent: bool = False   # a percentage: every value must lie from 0 to 100
# LISTING 5.1 END


@dataclass(frozen=True)
class ObjectivesSheet:
    """Never edited. A change creates a new version, like a mandate."""
    agent_id: str
    version: int
    purpose: str
    measures: tuple
    set_by: str
    review_week: int
    decision_id: str

    def to_data(self):
        data = {f.name: getattr(self, f.name) for f in fields(self)}
        data["measures"] = [dict({g.name: getattr(m, g.name) for g in fields(m)},
                                 threshold=str(m.threshold)) for m in self.measures]
        return data

    @classmethod
    def from_data(cls, data):
        values = dict(data)
        values["measures"] = tuple(Measure(**dict(m, threshold=Decimal(m["threshold"])))
                                   for m in data["measures"])
        return cls(**values)
