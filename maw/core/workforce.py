"""The Workforce holds the shared record. Every change goes through record()."""
import json
from dataclasses import asdict, fields

from .clock import Clock
from .events import EventLog
from .model import (DENY, Agent, Approval, Decision, Effort, Handoff, Mandate, ObjectivesSheet,
                    Person, Request, Ruling, Step, StoppedItem, Task)


class Workforce:
    def __init__(self, storyline="canonical"):
        self.storyline = storyline
        self.clock = Clock()
        self.log = EventLog()
        self.people = {}
        self.agents = {}
        self.mandates = {}
        self.requests = {}
        self.rulings = {}
        self.approvals = {}
        self.items = {}
        self.routing = {}
        self.decisions = {}
        self.efforts = []
        self.executed = []
        self.refused = []
        self.breaches = []
        self.test_runs = []
        self.disclosures = []
        self.tasks = {}        # Chapter 2
        self.steps = {}        # Chapter 3
        self.handoffs = {}     # Chapter 3
        self.runs = []         # Chapter 1: what automations did, and whether anyone saw it first
        self.missed = []       # Chapter 3: handoffs that nobody received
        self.issues = []       # questions raised by the client or the team
        self.objectives = {}   # Chapter 5: (agent, version) to objectives sheet
        self.results = []      # Chapter 5: each period's results, checked against the sheet
        self.samples = []      # Chapter 5: evidence samples read by a person
        self.resolutions = {}  # Chapter 5: stopped item to how it was cleared
        self.interventions = {}  # Chapter 5: a breached limit, open until a decision closes it
        self.material = []     # Chapter 5: statuses that must always be read, by period
        self.scorecards = {}   # Chapter 6: (agent, period) to the scorecard for that period
        self.reviews = []      # Chapter 6: each review decision, with its period
        self.attributions = {}  # Chapter 6: stopped item to where its cause lay
        self.receipts = []     # Chapter 6: workstream reports received, for the reporting cycle
        self.changes = {}      # Chapter 7: change id to the change record
        self.source_checks = []  # Chapter 7: a person's check of the sources behind a brief
        self.outside = []      # Chapter 7: the simulated world outside the firm (scenario only)
        self.incidents = {}    # Chapter 8: incident id to the incident record
        self.outcome_reports = []  # Chapter 8: outcomes measured after a review left them open

    # Every change of state is an event, applied as soon as it is recorded.
    def record(self, event_type, actor, about, /, **data):
        event = self.log.append(self.clock.now, self.storyline, event_type, actor, about, data)
        self.apply(event)
        return event

    @classmethod
    def replay(cls, events):
        """Rebuild the workforce from its event record alone."""
        events = list(events)
        wf = cls(events[0].storyline if events else "canonical")
        for e in events:
            wf.clock.set(e.time)
            wf.log.append(e.time, e.storyline, e.type, e.actor, e.subject, e.data)
            wf.apply(e)
        return wf

    def apply(self, e):
        d, t = e.data, e.type
        if t == "person_added":
            self.people[d["person_id"]] = Person(**d)
        elif t == "agent_registered":
            self.agents[d["agent_id"]] = Agent(**d)
        elif t == "mandate_issued":
            m = Mandate.from_data(d)
            self.mandates[(m.agent_id, m.version)] = m
            self.agents[m.agent_id].mandate_version = m.version
        elif t == "agent_status_changed":
            self.agents[e.subject].status = d["status"]
        elif t == "request_submitted":
            self.requests[d["request_id"]] = Request(**d)
        elif t == "request_ruled":
            self.rulings[d["request_id"]] = Ruling(d["decision"], d["reason"], d["mandate_version"])
        elif t == "approval_granted":
            self.approvals[d["approval_id"]] = Approval(**d)
        elif t == "approvals_revoked":
            for approval_id in d["approval_ids"]:
                self.approvals[approval_id].revoked = True
        elif t == "work_executed":
            self.executed.append(d["request_id"])
            if d.get("approval_id"):
                self.approvals[d["approval_id"]].used = True
        elif t == "execution_refused":
            self.refused.append((d["request_id"], d["reason"]))
        elif t == "breach_detected":
            self.breaches.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "routing_set":
            self.routing[e.subject] = dict(d["routes"])
        elif t == "item_stopped":
            self.items[d["item_id"]] = StoppedItem(**d)
        elif t == "item_assigned":
            self.items[e.subject].assigned_to = d["person_id"]
        elif t == "effort_logged":
            self.efforts.append(Effort(**{f.name: d[f.name] for f in fields(Effort)}))
            if d["category"] == "exception" and e.subject in self.items:
                self.items[e.subject].effort_minutes += d["minutes"]
        elif t == "item_cleared":
            self.items[e.subject].cleared_at = e.time
        elif t == "decision_recorded":
            values = dict(d)
            values["evidence"] = tuple(values["evidence"])
            self.decisions[d["decision_id"]] = Decision(**values)
        elif t == "test_pack_run":
            self.test_runs.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "external_disclosure":
            self.disclosures.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "owner_notified":
            pass
        elif t == "owner_assigned":
            self.agents[e.subject].owner = d["owner"]
            self.agents[e.subject].reviewer = d["reviewer"]
            self.agents[e.subject].oversight = d["oversight"]
        elif t == "kind_changed":
            self.agents[e.subject].kind = d["kind"]
        elif t == "automation_ran":
            self.runs.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "issue_raised":
            self.issues.append(dict(d, subject=e.subject, time=e.time))
        elif t == "task_defined":
            self.tasks[d["task_id"]] = Task(**d)
        elif t == "baseline_timed":
            task = self.tasks[e.subject]
            task.timed_minutes += d["minutes"]
            task.timings += 1
        elif t == "task_assigned":
            self.tasks[e.subject].assignment = d["assignment"]
        elif t == "step_added":
            self.steps[d["step_id"]] = Step(**d)
        elif t == "step_allocated":
            self.steps[e.subject].allocation = dict(d["allocation"])
        elif t == "handoff_added":
            self.handoffs[d["handoff_id"]] = Handoff(**d)
        elif t == "handoff_assigned":
            self.handoffs[e.subject].receiver = d["receiver"]
            self.handoffs[e.subject].minutes = d["minutes"]
        elif t == "handoff_missed":
            self.missed.append(dict(d, handoff_id=e.subject, time=e.time))
        elif t == "handoff_received":
            pass
        elif t == "objectives_set":
            sheet = ObjectivesSheet.from_data(d)
            self.objectives[(sheet.agent_id, sheet.version)] = sheet
        elif t in ("results_recorded", "results_corrected"):
            self.results.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "evidence_sampled":
            self.samples.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "item_resolution":
            self.resolutions[e.subject] = d["resolution"]
        elif t == "intervention_opened":
            self.interventions[d["intervention_id"]] = dict(d, status="open", decision_id="",
                                                            closed_by="", closed_at=-1)
        elif t == "intervention_closed":
            self.interventions[e.subject].update(status="closed", decision_id=d["decision_id"],
                                                 closed_by=d["closed_by"], closed_at=e.time)
        elif t == "material_marked":
            self.material.append(dict(d, time=e.time))
        elif t in ("scorecard_recorded", "scorecard_corrected"):
            self.scorecards[(e.subject, d["period"])] = dict(d, agent_id=e.subject, time=e.time)
        elif t == "review_recorded":
            self.reviews.append(dict(d, agent_id=e.subject, time=e.time))
        elif t == "item_attributed":
            self.attributions[e.subject] = dict(d)
        elif t == "reports_received":
            self.receipts.append(dict(d, agent_id=e.subject, time=e.time))
        elif t.startswith("change_") or t in ("sources_checked", "outside_event"):
            self._apply_change(e)
        elif t.startswith("incident_") or t == "outcome_measured":
            self._apply_incident(e)
        else:
            raise ValueError(f"Unknown event type: {t}")

    def _apply_change(self, e):
        """Chapter 7: change records, source checks and scenario events."""
        d, t = e.data, e.type
        if t == "change_recorded":
            self.changes[d["change_id"]] = dict(d, status="recorded", assessment=None, retests=[],
                                                tested_from=0, decision_id="", mitigation="",
                                                restored_by_decision="", recorded_at=e.time)
            return
        if t == "sources_checked":
            self.source_checks.append(dict(d, agent_id=e.subject, time=e.time))
            return
        if t == "outside_event":
            self.outside.append(dict(d, subject=e.subject, time=e.time))
            return
        c = self.changes[e.subject]
        if t == "change_assessed":
            c.update(status="assessed", kind=d["kind"], assessment=dict(d, time=e.time),
                     tested_from=len(c["retests"]))
        elif t == "change_retested":
            c["retests"].append(dict(d, time=e.time))
        elif t == "change_released":
            c.update(status="released", decision_id=d["decision_id"], released_at=e.time)
        elif t == "change_mitigated":
            c.update(status="accepted" if d["choice"] == "accept" else "mitigated",
                     mitigation=d["choice"], decision_id=d["decision_id"],
                     tested_from=len(c["retests"]), mitigated_at=e.time)
        elif t == "change_restored":
            c.update(status="restored", restored_by_decision=d["decision_id"], restored_at=e.time)
        elif t == "change_resolved":      # Chapter 7 v0.2: closed while something else holds
            c.update(status="resolved", resolved_by_decision=d["decision_id"], resolved_at=e.time)
        else:
            raise ValueError(f"Unknown event type: {t}")

    def _apply_incident(self, e):
        """Chapter 8: incident records, and outcomes measured after a review."""
        d, t = e.data, e.type
        if t == "outcome_measured":
            self.outcome_reports.append(dict(d, agent_id=e.subject, time=e.time))
            return
        if t == "incident_opened":
            self.incidents[d["incident_id"]] = dict(
                d, kind="", classification=None, containment=[], notices=[],
                status_actions=[], cause=None, actions=[], review=None, checks=[],
                status="open", opened_at=e.time, closed_at=-1, closed_decision="",
                restored_decision="", designated=None, recovery=None,   # v0.2 fields
                recovery_verified=None, outstanding=[])
            return
        inc = self.incidents[e.subject]
        lists = {"incident_contained": "containment", "incident_status": "status_actions",
                 "incident_action": "actions", "incident_checked": "checks",
                 "incident_notice": "notices"}
        singles = {"incident_cause": "cause",
                   "incident_reviewed": "review", "incident_classified": "classification",
                   "incident_check_designated": "designated", "incident_recovered": "recovery",
                   "incident_recovery_verified": "recovery_verified"}
        if t == "incident_action":
            inc["actions"].append(dict(d, time=e.time, completed_by="", completed_at=-1,
                                       completion_evidence=""))
        elif t == "incident_action_completed":
            inc["actions"][d["number"] - 1].update(completed_by=d["completed_by"],
                                                   completed_at=e.time,
                                                   completion_evidence=d["evidence"])
        elif t in lists:
            inc[lists[t]].append(dict(d, time=e.time))
        elif t in singles:
            if t == "incident_check_designated":    # v1.0: a new pack supersedes old checks
                inc["superseded_checks"] = inc.get("superseded_checks", []) + inc["checks"]
                inc["checks"] = []
            inc[singles[t]] = dict(d, time=e.time)
            if t == "incident_classified":
                inc["kind"] = d["kind"]
        elif t == "incident_closed":
            inc.update(status="closed", closed_at=e.time, closed_decision=d["decision_id"],
                       outstanding=list(d.get("outstanding", [])))
        elif t == "incident_restored":
            inc["restored_decision"] = d["decision_id"]
        else:
            raise ValueError(f"Unknown event type: {t}")

    # Queries
    def mandate(self, agent_id, version=None):
        if version is None:
            version = self.agents[agent_id].mandate_version
        return self.mandates.get((agent_id, version))

    def objectives_sheet(self, agent_id, version=None):
        """Chapter 5: the agent's current objectives sheet, or a named version."""
        versions = [v for (a, v) in self.objectives if a == agent_id]
        if not versions:
            return None
        return self.objectives.get((agent_id, max(versions) if version is None else version))

    def blocked_attempts(self, agent_id=None):
        """Requests the policy check refused. The control worked; these are not breaches."""
        return [rid for rid, r in self.rulings.items()
                if r.decision == DENY and (agent_id is None or self.requests[rid].agent_id == agent_id)]

    def snapshot(self):
        """A plain description of the whole state, used to test that replay is exact."""
        state = {
            "people": {k: asdict(v) for k, v in self.people.items()},
            "agents": {k: asdict(v) for k, v in self.agents.items()},
            "mandates": {f"{a}@{v}": m.to_data() for (a, v), m in self.mandates.items()},
            "requests": {k: asdict(v) for k, v in self.requests.items()},
            "rulings": {k: asdict(v) for k, v in self.rulings.items()},
            "approvals": {k: asdict(v) for k, v in self.approvals.items()},
            "items": {k: asdict(v) for k, v in self.items.items()},
            "routing": self.routing,
            "decisions": {k: asdict(v) for k, v in self.decisions.items()},
            "efforts": [asdict(x) for x in self.efforts],
            "executed": list(self.executed),
            "refused": list(self.refused),
            "breaches": list(self.breaches),
            "test_runs": list(self.test_runs),
            "disclosures": list(self.disclosures),
            "tasks": {k: asdict(v) for k, v in self.tasks.items()},
            "steps": {k: asdict(v) for k, v in self.steps.items()},
            "handoffs": {k: asdict(v) for k, v in self.handoffs.items()},
            "runs": list(self.runs),
            "missed": list(self.missed),
            "issues": list(self.issues),
            "objectives": {f"{a}@{v}": s.to_data() for (a, v), s in self.objectives.items()},
            "results": list(self.results),
            "samples": list(self.samples),
            "resolutions": dict(self.resolutions),
            "interventions": {k: dict(v) for k, v in self.interventions.items()},
            "material": list(self.material),
            "scorecards": {f"{a}@{p}": dict(v) for (a, p), v in self.scorecards.items()},
            "reviews": list(self.reviews),
            "attributions": dict(self.attributions),
        }
        if self.receipts:       # added in Chapter 6; absent from earlier chapters' records
            state["receipts"] = list(self.receipts)
        for name in ("changes", "source_checks", "outside"):   # added in Chapter 7
            value = getattr(self, name)
            if value:
                state[name] = json.loads(json.dumps(value, sort_keys=True))
        for name in ("incidents", "outcome_reports"):   # added in Chapter 8
            value = getattr(self, name)
            if value:
                state[name] = json.loads(json.dumps(value, sort_keys=True))
        return state


def add_person(wf, person_id, name, role, nominal_hours, available_hours, added_by="setup"):
    wf.record("person_added", added_by, person_id, person_id=person_id, name=name, role=role,
              nominal_hours=nominal_hours, available_hours=available_hours)
    return wf.people[person_id]
