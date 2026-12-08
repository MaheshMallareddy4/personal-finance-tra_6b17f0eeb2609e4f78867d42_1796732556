# Executed test evidence

Generated at 2026-12-08T12:18:54+00:00 using Python 3.12.10 on Windows.
Command: `python -m unittest discover -s tests -v`. Exit code: 0.

The suite covers domain inheritance/immutability, exact money, invalid inputs,
transaction CRUD, authentication and token expiry/revocation, per-user isolation,
category references, date filters/pagination, reports, persistence, SQL constraints,
injection-as-data, parallel writes and use of the date index.

```text
C:\Users\smart\OneDrive\Documents\ChatGPT\fe-next-js\finance-tracker-capstone\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
  from starlette.testclient import TestClient as TestClient  # noqa
test_bad_login_and_missing_token (test_finance.APITests.test_bad_login_and_missing_token) ... ok
test_categories_unique_and_reference_protection (test_finance.APITests.test_categories_unique_and_reference_protection) ... ok
test_complete_transaction_crud (test_finance.APITests.test_complete_transaction_crud) ... ok
test_date_index_available (test_finance.APITests.test_date_index_available) ... ok
test_exact_report_with_filters (test_finance.APITests.test_exact_report_with_filters) ... ok
test_expiry_and_logout (test_finance.APITests.test_expiry_and_logout) ... ok
test_filtered_paginated_order_and_date_boundaries (test_finance.APITests.test_filtered_paginated_order_and_date_boundaries) ... ok
test_health_and_documentation (test_finance.APITests.test_health_and_documentation) ... ok
test_invalid_filters_and_pagination (test_finance.APITests.test_invalid_filters_and_pagination) ... ok
test_invalid_transactions (test_finance.APITests.test_invalid_transactions) ... ok
test_parallel_writes_are_not_lost (test_finance.APITests.test_parallel_writes_are_not_lost) ... ok
test_persistence_after_app_restart (test_finance.APITests.test_persistence_after_app_restart) ... ok
test_registration_duplicate_and_hashing (test_finance.APITests.test_registration_duplicate_and_hashing) ... ok
test_sql_constraints_enforced_independently (test_finance.APITests.test_sql_constraints_enforced_independently) ... ok
test_sql_injection_is_data (test_finance.APITests.test_sql_injection_is_data) ... ok
test_user_isolation_for_every_transaction_operation (test_finance.APITests.test_user_isolation_for_every_transaction_operation) ... ok
test_validation_never_echoes_password (test_finance.APITests.test_validation_never_echoes_password) ... ok
test_domain_rejects_invalid_values (test_finance.DomainTests.test_domain_rejects_invalid_values) ... ok
test_exact_money (test_finance.DomainTests.test_exact_money) ... ok
test_inheritance_and_immutability (test_finance.DomainTests.test_inheritance_and_immutability) ... ok
test_invalid_money (test_finance.DomainTests.test_invalid_money) ... ok
test_streaming_summary_and_empty_ledger (test_finance.DomainTests.test_streaming_summary_and_empty_ledger) ... ok

----------------------------------------------------------------------
Ran 22 tests in 5.017s

OK
```

These are local automated checks. They do not establish a Git commit history,
public deployment, cloud persistence or a published demo video.
