# Sprint velocity and burndown: Team 1 Planner Agent

## What we can and cannot report

Team 1 did not track story points per sprint while the sprints were running. The GitHub Project
was created on 2026-12-09 and populated from `docs/backlog.md`, so GitHub has no per-sprint
history. We are not reconstructing sprint-by-sprint numbers after the fact. What we do have is
below.

## 1. Planned capacity (from `docs/project-plan.md` §5)

Initial velocity assumption: **15 points per sprint**, to be recalibrated after each sprint. We
did not record the recalibration. Five sprints at 15 points is 75 points of assumed capacity.

## 2. Final state of the backlog (from `docs/backlog.md`, matches `board-export.tsv`)

| Epic | Total pts | Done | In progress | Backlog |
|---|---|---|---|---|
| E1 Ticket understanding | 13 | 13 | 0 | 0 |
| E2 Plan generation | 10 | 5 | 5 (S2.1) | 0 |
| E3 Plan validation | 5 | 5 | 0 | 0 |
| E4 Estimation and risk | 7 | 7 | 0 | 0 |
| E5 Contract and integration | 10 | 6 | 0 | 4 (S5.3, S5.4) |
| E6 Evaluation | 32 | 32 | 0 | 0 |
| **Total** | **77** | **68** | **5** | **4** |

68 of 77 points (88%) are done at the end of Sprint 4. This is a project total, not a velocity.

## 3. Per-sprint table

| Sprint | Weeks | Planned pts | Done pts | Source |
|---|---|---|---|---|
| S0 Inception | 4–5 | not recorded | not recorded | n/a |
| S1 Design | 6–7 | not recorded | not recorded | n/a |
| S2 Build | 8–9 | not recorded | not recorded | n/a |
| S3 Integrate | 10–11 | not recorded | not recorded | n/a |
| S4 Harden | 12–13 | not recorded | not recorded | n/a |

Average completed per sprint over the whole project: 68 / 5 = 13.6 points. This is an average
across all five sprints, not a measured per-sprint figure.

## 4. Burn-up chart from GitHub Insights

![GitHub Insights chart](burnup-insights.png) (data: `burnup-chart-data.csv`)

GitHub calls this a burn-up chart. It counts issues, not points, and counts issue open/closed
state, not the board's Status column, so its totals (8 open, 23 completed) differ from the board
(25 Done, 6 not done). Every issue was added on Dec 9, so earlier days show zero. It does not
show how work progressed during the sprints and should not be read that way.

## 5. What we would do differently

Create the board in Sprint 0, assign each story to an iteration, fill the Estimate field as
stories are sized (we only added estimates on 2026-12-09), and export points planned vs done at
each sprint review.
