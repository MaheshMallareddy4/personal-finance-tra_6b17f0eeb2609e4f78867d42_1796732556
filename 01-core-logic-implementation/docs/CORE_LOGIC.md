# Core logic deliverable

`finance/domain.py` is independently runnable with Python 3.12 and no third-party
packages. It contains the abstract immutable Transaction, Income and Expense
subclasses, strict decimal-string parsing and the one-pass Ledger report.

The core ZIP is a subset of the same source in the complete API ZIP. Run
`python examples/core_demo.py` from the extracted core ZIP directory. The complete
API ZIP also includes the domain and integration tests plus actual test evidence.
Aggregation is O(n) time and O(k) space for k category buckets; money uses integer
minor units and serialized decimal strings.
