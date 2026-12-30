---
name: security-review
description: Use when changing authentication, authorization, secret handling, data boundaries, uploads or external integrations.
---

# Security review

1. Trace input from its caller to the privileged action and stored result. Identify the principal, resource owner, sensitive fields and every place authority changes.
2. Derive scope on the server. Check ownership on each read, write, download and background job. Limit credentials and keep private data out of rendered errors and logs.
3. For incoming files, bound size and processing time, verify content, assign storage names and isolate untrusted content. Authorize downloads separately.
4. Exercise a permitted action and adjacent denials with synthetic identities in an isolated environment. Check the final state and diagnostics after each denial.

Report the boundary, observed decisions and any unresolved exposure. If a live credential surfaces, keep it out of the report and initiate rotation.
