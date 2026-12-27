# Dataset documentation

## Domain
A job application tracker: a REST API to manage job applications, their states and interviews. Built with Python, FastAPI, SQLAlchemy and SQLite.

## Initial project
`v000` is an empty FastAPI skeleton without features or tests. The first features are added in step-001.

## Environment
Python 3.13.1, pip 26.3.1. Dependencies are pinned in `project/requirements.txt`.

| Step | Claude Code | Model |
|---|---|---|
| 001 | 2.1.337 | Opus 5.5 |
| 002 | 2.1.341 | Opus 5.5 |
| 003 | 2.1.356 | Opus 5.6 |
| 004 | 2.1.355 | Opus 5.6 |
| 005 | 2.1.355 | Opus 5.6 |
| 006 | 2.1.358 | Opus 5.6 |

## Run and test
Run inside `project/`:

    pip install -r requirements.txt
    uvicorn app.main:app --reload
    python -m pytest

## Notes per step
- **step-002:** The agent saw the names of ground-truth files in Git output. No access to their contents was found.
- **step-003:** The agent created `MoveToInterviewState` and `BlockClosedApplications` as features. By the rule above, they are not in the ground truth. The agent also did not annotate this code with `ChangeState` and `ApplicationState`.
