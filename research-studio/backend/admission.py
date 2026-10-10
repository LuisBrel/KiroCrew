"""One transactional admission contract for new, resumed and composed work.

Every caller must hold Store.mutate's BEGIN IMMEDIATE transaction. Checking a
snapshot before the transaction creates a race and is not an authorization.
"""
from .common import require

ACTIVE = frozenset({'queued', 'running', 'pausing', 'cancelling'})


def unresolved(job):
    resolution = job.get('resolution')
    return job.get('status') == 'interrupted' and not (
        isinstance(resolution, dict) and resolution.get('confirmed_stopped') is True
    )


def admit(tx, *, excluding=None):
    p = tx.project()
    require(not p.get('archived_at'), 'project_archived',
            'Restore the archived project before starting work.', 409)
    require(not p.get('quarantined'), 'project_quarantined',
            'Inspect and explicitly accept the imported project before using it.', 409)
    jobs = tx.list('job')
    require(not any(j['id'] != excluding and j.get('status') in ACTIVE for j in jobs),
            'project_busy', 'Another job is already active in this project.', 409)
    require(not any(unresolved(j) for j in jobs), 'unresolved_execution',
            'Inspect and resolve interrupted work before starting or resuming another job in this project.', 409)
    return p


def require_quiescent(tx):
    """Administrative mutations cannot change the ground under live/unknown work."""
    jobs = tx.list('job')
    require(not any(j.get('status') in ACTIVE for j in jobs), 'project_busy',
            'Pause or cancel active work first.', 409)
    require(not any(unresolved(j) for j in jobs), 'unresolved_execution',
            'Inspect and resolve interrupted work first.', 409)
