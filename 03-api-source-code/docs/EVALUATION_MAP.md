# Evaluation evidence map

These artifacts address the supplied rubric. Scores are awarded by your evaluator;
the package does not guarantee a score.

| Criterion | Points | Evidence to inspect |
|---|---:|---|
| OOP Design Quality | 25 | `finance/domain.py`: abstract Transaction, immutable fields, Income/Expense inheritance and polymorphic signed amount; repository and auth services encapsulate persistence |
| Algorithm Efficiency | 20 | `Ledger.summarize`: one pass over an iterable, dictionary category buckets, O(n) time/O(k) space; indexed SQL filtering, bounded list pagination |
| Database Schema Integrity | 20 | `docs/DATABASE_DOCUMENTATION.md`, actual schema, composite ownership FK, constraints, indexes, parameterized queries; independent SQL and query-plan tests |
| API Functionality | 20 | full transaction CRUD, authentication, categories and reports; generated `docs/openapi.json`, tests, runnable live smoke script |
| Git Workflow | 10 | `.gitignore`, CI configuration and workflow instructions are supplied; you must supply real repository history and branches |
| Deployment Success | 5 | Docker/native startup and persistence guidance are supplied; you must deploy and verify a real public URL |

## Algorithms and tradeoffs

For n selected transactions and k categories, the report streams the SQL cursor
through a generator into `Ledger.summarize`, accumulating integer totals and a
dictionary keyed by category ID. It does not allocate a list of every transaction.
Expected dictionary lookup is O(1), total report time is O(n), extra aggregation
space is O(k), and serialization of the category output also takes O(k).
The report must read all matching transactions; date filters bound that workload.

The `(user_id, occurred_on DESC, id DESC)` index supports date filtering and stable
list ordering. The category/date index supports category-filtered queries.
For a date-indexed list, seek is O(log N); page traversal includes the requested
offset and limit. Offset pagination gets slower for deep pages and is not a
snapshot across concurrent writes. Category-filtered ordering may require a sort
for tied dates. No universal constant-time claim is made for SQL queries.

Amounts use integer minor units. SQL bounds each amount; Python integers safely
sum many records without float rounding. An expense stores a positive amount;
its polymorphic signed value is negative. Reports expose income, expense and
net balance separately.

## Git workflow evidence

The existing surrounding workspace has no commits or configured remote. The ZIP
does not contain `.git`, and no history has been fabricated. To publish this
project as its own repository, copy the source ZIP into a separate empty directory,
extract it, and work there:

```sh
git init -b main
git add .
git commit -m "Implement finance tracker domain, SQL persistence and API"
git switch -c codex/verify-deployment
```

Make actual changes as you test and deploy; commit them with accurate messages.
Then push the branches to your own repository, open a PR and retain CI evidence.
Do not manufacture milestone history by backdating commits or splitting unchanged
generated files into pretend development work. A source ZIP alone cannot prove
the ten-point Git criterion. If the platform manages Git uploads itself, check
whether it retains the history the evaluator expects.
