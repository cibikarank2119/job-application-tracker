from models.job_application import JobApplication, jobstatus
from models.status_history import StatusHistory

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
RESPONDED = {jobstatus.INTERVIEW.value, jobstatus.OFFER.value}


def get_analytics(user_id):
    applications = JobApplication.query.filter_by(user_id=user_id).all()
    rows = (
        StatusHistory.query.join(JobApplication, StatusHistory.application_id == JobApplication.id)
        .filter(JobApplication.user_id == user_id)
        .order_by(StatusHistory.changed_at, StatusHistory.id)
        .all()
    )
    history = {}
    for row in rows:
        history.setdefault(row.application_id, []).append(row)

    by_status = {item.value: 0 for item in jobstatus}
    weekday_total = [0] * 7
    weekday_responded = [0] * 7
    for application in applications:
        by_status[application.status.value] += 1
        day = application.applied_date.weekday()
        weekday_total[day] += 1
        seen = {entry.status for entry in history.get(application.id, [])}
        seen.add(application.status.value)
        if seen & RESPONDED:
            weekday_responded[day] += 1

    durations = {item.value: [] for item in jobstatus}
    for entries in history.values():
        for current, following in zip(entries, entries[1:]):
            days = (following.changed_at - current.changed_at).total_seconds() / 86400
            durations[current.status].append(days)

    total = len(applications)
    responded = sum(weekday_responded)
    candidates = [day for day in range(7) if weekday_responded[day]]
    best = max(
        candidates,
        key=lambda day: (weekday_responded[day] / weekday_total[day], weekday_total[day]),
        default=None,
    )
    return {
        "total_applications": total,
        "by_status": by_status,
        "response_rate": round(responded / total * 100, 1) if total else 0.0,
        "avg_days_per_status": {
            status: round(sum(values) / len(values), 1) if values else None
            for status, values in durations.items()
        },
        "best_weekday": WEEKDAYS[best] if best is not None else None,
    }