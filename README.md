# Cooperative Society — Loan Repayment Register

**Problem, in two lines:** A cooperative society works out each member's loan
balance by hand and it often disagrees with the member's own record, and
nobody can tell which accounts are overdue without checking every page.
This register keeps one running balance per loan and flags overdue accounts
automatically, so the secretary never has to recompute anything by hand.

---

## 1. How to run it

**Requirements:** Python 3.9+ (no paid tools, no external services).

```bash
# 1. Go into the backend folder
cd backend

# 2. Install the one dependency
pip install -r requirements.txt

# 3. Load the sample dataset into a fresh database
python seed.py

# 4. Start the app
python app.py
```

Open **http://127.0.0.1:5000** in a browser. The same Flask process serves
both the screens and the API, so there is nothing else to configure.

To start over with a clean dataset at any point, delete `backend/register.db`
and run `python seed.py` again.

---

## 2. What each field means

The sample dataset lives at `dataset/sample_dataset.csv` (20 records) and its
field documentation is written directly into that file. Summary:

| Field | Type | Meaning |
|---|---|---|
| `entry_id` | integer | Auto-generated primary key for one loan record. |
| `member_id` | text | Code assigned to a member (e.g. `MEM-001`). A member may take more than one loan, so this is not unique across entries. |
| `member_name` | text | Member's full name. Not guaranteed unique — two different members can share a name (see the duplicate-name case below). |
| `loan_amount` | decimal | Original amount sanctioned. Must be greater than 0. |
| `repayment` | decimal | Cumulative amount repaid so far. Must be 0 or more and cannot exceed `loan_amount`. |
| `due_date` | date | Date by which the loan is expected to be fully repaid. |
| `balance` | decimal, **derived** | `loan_amount − repayment`, floored at 0. Never entered directly. |
| `days_overdue` | integer, **derived** | Days between `due_date` and today, counted only while a balance is still outstanding. |
| `status` | text, **derived** | `Closed` (balance is 0), `Overdue` (balance > 0 and past due date), or `Active` (balance > 0, not yet due). |

### Awkward cases included on purpose (Task 1)
- **Missing repayment** — entry `MEM-007` has no repayment recorded in the
  source ledger. Business rule: a blank repayment means *no payment made
  yet* and is treated as 0 (see `seed.py`).
- **Unusually old due date** — entry `MEM-006` is due `2025-05-10`, deeply
  overdue, used to confirm `days_overdue` still computes correctly over a
  long gap.
- **Duplicate name** — `MEM-003` and `MEM-010` are both named *Anitha Devi*
  under different member IDs, used to confirm search and the register
  itself never assume the name is a unique key.

---

## 3. How the derived values are calculated

All three derived values are computed in **one place**,
`backend/database.py → compute_derived()`, and recalculated fresh every time
a record is read — never trusted from a stale stored value. This is what
keeps the secretary's screen and the member's own numbers from ever
disagreeing.

```
balance      = max(0, loan_amount - repayment)
days_overdue = (today - due_date).days   -- only if balance > 0 and today > due_date, else 0
status       = "Closed"  if balance == 0
             = "Overdue" if balance > 0 and days_overdue > 0
             = "Active"  otherwise
```

**Hand-verified example** (Task 5 requirement): member `MEM-006`, due
`2025-05-10`, checked against today's date of `2026-07-26`:
365 days to reach `2026-05-10`, plus 21 remaining days in May, 30 in June,
and 26 in July = **442 days overdue**. The application returns exactly 442
for this record.

Every add and update goes through the same server-side validation before
anything is saved (`backend/app.py → validate_payload`):
- member ID and member name are required
- loan amount must be a number greater than 0
- repayment must be a number, 0 or greater, and cannot exceed the loan amount
- due date must be a real date in `YYYY-MM-DD` format

Invalid input is rejected with a specific message and nothing is written to
the database.

---

## 4. What the screens do

- **Main view** — a summary strip (total records, overdue count, active
  count, total outstanding balance) followed by the full ledger table.
  Search matches member name or member ID; a dropdown filters by status.
  Below ~720px width the table becomes a stacked card list so it stays
  usable on a phone.
- **Add / Edit** — a modal form for the clerk to add a new record or edit an
  existing one. Balance, overdue days and status are never entered by hand —
  they are always recalculated by the server from `loan_amount`,
  `repayment`, and `due_date`.
- **Loading / empty / error / no-results states** — the main view always
  shows exactly one of: a loading spinner, an empty-register message with a
  call to action, a "no matching records" message when a search/filter finds
  nothing, or an error panel with a retry button when the API call fails.
  There is no blank screen and no silent failure — every save either
  confirms success with a toast message or shows the exact reason it
  failed.

---

## 5. End-to-end test performed (Task 5)

Using the seeded dataset:
1. Added a new record (`MEM-099`, loan 5000, repaid 2000, due 2026-01-01) →
   appeared immediately in the table with balance 3000 and status Overdue.
2. Edited it to repayment 5000 → balance recalculated to 0 and status
   changed to Closed automatically.
3. Searched `Anitha` → both duplicate-name records returned correctly.
4. Filtered by `Overdue` → only overdue accounts shown.
5. Reloaded the page → the edited record's Closed status persisted,
   confirming it was actually saved to the database and not just held in
   memory.
6. Hand-verified `days_overdue` for `MEM-006` as shown in section 3 above.

---

## 6. What is not finished

- No login/authentication — the brief does not ask for it, and it is out of
  scope for an Easy-level assessment. All clerk/secretary users currently
  share the same view.
- No delete function — only add and update were required by the problem
  statement, so it was left out to keep the solution simple rather than
  add scope not asked for.
- Screenshots and the demonstration video are not included in this archive
  and should be captured from the running application before upload to
  GitHub, as instructed in the assessment brief.

---

## Project structure

```
.
├── README.md
├── dataset/
│   └── sample_dataset.csv        # Task 1 — sample data + field documentation
└── backend/
    ├── app.py                    # Flask routes, validation (Task 3, 4)
    ├── database.py                # schema + single source of truth for derived values
    ├── seed.py                    # loads sample_dataset.csv into register.db
    ├── requirements.txt
    └── static/
        ├── index.html             # main view + add/edit modal (Task 2)
        ├── style.css              # responsive, mobile-first styling
        └── app.js                 # fetch calls, search/filter, states (Task 2, 4)
```


## Demo video
LINK HERE[https://drive.google.com/file/d/1cbc0vE0cT0Hf-VlmgxotddAbTsDTy4Oq/view?usp=sharing]
## Demo Screenshorts:
  refer it in repo
