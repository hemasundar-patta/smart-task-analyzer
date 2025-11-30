from datetime import date, datetime
from typing import List, Dict, Tuple, Set

DEFAULT_IMPORTANCE = 5
DEFAULT_ESTIMATED_HOURS = 1


def _parse_date(value):
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


def detect_circular_dependencies(tasks: List[Dict]) -> Set[str]:
    """
    Detect simple cycles in dependencies using DFS.
    Returns set of external_ids that are part of a cycle.
    """
    graph = {}
    for t in tasks:
        tid = t.get("external_id")
        if not tid:
            continue
        graph[tid] = t.get("dependencies") or []

    visited = {}
    cycle_nodes = set()

    def dfs(node, stack):
        if node in visited:
            return
        visited[node] = "visiting"
        stack.add(node)
        for dep in graph.get(node, []):
            if dep in stack:
                cycle_nodes.update(stack)
            else:
                dfs(dep, stack)
        stack.remove(node)
        visited[node] = "done"

    for node in graph:
        if node not in visited:
            dfs(node, set())
    return cycle_nodes


def calculate_task_score(task: Dict,
                         dependents_count: int = 0,
                         strategy: str = "smart_balance") -> Tuple[float, str]:
    """
    Returns (score, explanation).
    `dependents_count` = how many tasks are blocked by this one.
    """
    today = date.today()

    # --- Safe field extraction with defaults ---
    title = task.get("title") or "Untitled task"
    raw_due = task.get("due_date")
    due_date = _parse_date(raw_due)
    importance = task.get("importance") or DEFAULT_IMPORTANCE
    estimated_hours = task.get("estimated_hours") or DEFAULT_ESTIMATED_HOURS

    explanation_bits = []

    # --- Basic validation / fallbacks ---
    if importance < 1 or importance > 10:
        importance = max(1, min(importance, 10))
        explanation_bits.append("Importance clamped to 1–10.")

    if not due_date:
        # treat missing/invalid date as low urgency
        days_until_due = 999
        explanation_bits.append("Missing/invalid due date → treated as low urgency.")
    else:
        days_until_due = (due_date - today).days

    # --- Urgency ---
    if days_until_due < 0:
        urgency_score = 100 + min(abs(days_until_due), 30)
        explanation_bits.append("Overdue task → very high urgency.")
    elif days_until_due <= 1:
        urgency_score = 70
        explanation_bits.append("Due today/tomorrow → high urgency.")
    elif days_until_due <= 3:
        urgency_score = 50
        explanation_bits.append("Due within 3 days → medium-high urgency.")
    elif days_until_due <= 7:
        urgency_score = 30
        explanation_bits.append("Due within a week → moderate urgency.")
    else:
        urgency_score = 10
        explanation_bits.append("Due later → low urgency.")

    # --- Importance ---
    importance_score = importance * 10
    explanation_bits.append(f"Importance {importance} contributes significantly.")

    # --- Effort (quick wins) ---
    if estimated_hours <= 1:
        effort_score = 25
        explanation_bits.append("Very low effort → strong quick-win bonus.")
    elif estimated_hours <= 3:
        effort_score = 15
        explanation_bits.append("Moderate effort → small quick-win bonus.")
    else:
        effort_score = 0
        explanation_bits.append("High effort → no quick-win bonus.")

    # --- Dependencies – tasks blocking many others get a boost ---
    dependency_score = dependents_count * 15
    if dependents_count > 0:
        explanation_bits.append(f"Unblocks {dependents_count} other task(s).")

    # --- Strategy weights ---
    strategy = (strategy or "smart_balance").lower()

    if strategy == "fastest_wins":
        w_urgency, w_importance, w_effort, w_dep = 0.8, 0.8, 1.5, 1.0
    elif strategy == "high_impact":
        w_urgency, w_importance, w_effort, w_dep = 0.8, 1.7, 0.6, 1.0
    elif strategy == "deadline_driven":
        w_urgency, w_importance, w_effort, w_dep = 1.8, 1.0, 0.5, 1.0
    else:  # smart_balance
        w_urgency, w_importance, w_effort, w_dep = 1.2, 1.3, 0.9, 1.0

    score = (
        urgency_score * w_urgency
        + importance_score * w_importance
        + effort_score * w_effort
        + dependency_score * w_dep
    )

    explanation = " ".join(explanation_bits)
    return score, explanation


def score_tasks(tasks: List[Dict], strategy: str = "smart_balance") -> Dict:
    """
    Takes list of task dicts, computes scores, returns:
    {
      "tasks": [ ... tasks with score + explanation ...],
      "warnings": [...],
    }
    """
    warnings = []

    # Build dependents count: for each task, how many others depend on it.
    id_to_dependents_count = {}
    for t in tasks:
        tid = t.get("external_id")
        if not tid:
            continue
        id_to_dependents_count.setdefault(tid, 0)

    for t in tasks:
        for dep in t.get("dependencies") or []:
            if dep in id_to_dependents_count:
                id_to_dependents_count[dep] += 1

    circular_ids = detect_circular_dependencies(tasks)
    if circular_ids:
        warnings.append(
            f"Circular dependency detected involving: {', '.join(sorted(circular_ids))}"
        )

    scored = []
    for t in tasks:
        tid = t.get("external_id")
        dependents = id_to_dependents_count.get(tid, 0)
        score, explanation = calculate_task_score(
            t, dependents_count=dependents, strategy=strategy
        )

        if tid in circular_ids:
            explanation += " Task is part of a circular dependency; handle with care."

        new_task = dict(t)
        new_task["score"] = round(score, 2)
        new_task["explanation"] = explanation
        scored.append(new_task)

    # sort descending by score
    scored.sort(key=lambda x: x["score"], reverse=True)

    return {
        "tasks": scored,
        "warnings": warnings,
    }
