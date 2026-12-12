<!--
NorthPay engineering conventions (simulated). This plays the role of a team's API guidelines /
long-term project memory. The Planner retrieves only the sections relevant to a ticket.
Format: "## <title>" then a "keywords:" line, then the rules. Keep each section short.
"check:" lines are executable lint rules (regex over acceptance criteria) and are NOT shown to the
model; a violation is sent back as a repair request quoting the hint.
NOTE: these rules overlap with the plan-quality answer keys; see ADR 0008 before quoting scores.
-->

## Money
keywords: amount, money, payment, refund, capture, price, $, cents, balance
- Store and compute money as integer minor units (`amount_cents`), never floating point.
- Amounts must be > 0. Reject more than 2 decimal places at the API edge with 422 on new
  endpoints. Never change the status code an existing endpoint already returns: its existing
  tests must keep passing.
- State boundaries explicitly in acceptance criteria: the exact limit and one cent past it.

## Refunds
keywords: refund
- Only captured payments can be refunded; otherwise 409. Unknown payment id: 404.
- Sum of refunds must never exceed the captured amount: refundable balance =
  captured amount minus earlier refunds. Over the balance: 422 and nothing is created.
- A refund equal to the refundable balance exactly is accepted; one cent more is rejected.
- Check-and-create must be atomic per payment (lock) so concurrent refunds cannot over-refund.
  Put this in a task's description and the plan's risks, not in acceptance criteria: the
  Tester calls the app one HTTP request at a time and cannot race two refunds.
- Successful refund: 201 with `refund_id`, `amount_cents`, `remaining_refundable`.

## Idempotency
keywords: idempoten, duplicate payment, double charge, charged twice
- Clients send an `Idempotency-Key` HTTP header; the server never generates the key.
- Keys are scoped per merchant (`merchant_id` + key).
- Same key + same request body: replay the original status code and response body; create
  nothing new.
- Same key + different body: 422 with error code `idempotency_key_reused`. How bodies are
  compared (a SHA-256 hash of the canonical body) is a task detail, not an acceptance criterion.
- While the first request with a key is still in flight: 409 with a `Retry-After` header.
  This needs two requests at the same moment, which the Tester cannot send: put it in a task
  and the risks, and check "safe under retries" with requests sent one after another.
- Keys expire after 24 hours. Record this as an assumption, not an acceptance criterion: a test
  cannot wait 24 hours.
check: require ;; an identical retry returns the original response ;; (?=.*(same|identical|repeat|retr|duplicate))(?=.*(original|replay|previous|first|existing))(?=.*(return|replay|respond)) ;; add: "WHEN a request repeats an Idempotency-Key with an identical body, THE SYSTEM SHALL return the original status code and response body and create no new payment"
check: forbid ;; an identical retry is rejected with an error ;; (?=.*(duplicate|same (idempotency[- ])?key|reus|retr|repeat))(?=.*(409|422|reject|error)) ;; (different|mismatch|changed|another|in[- ]flight|still (being )?process|concurrent|first request) ;; replace it: only "IF a request reuses an Idempotency-Key with a different body, THEN THE SYSTEM SHALL return 422" is an error; an identical retry is replayed, never rejected

## Audit log
keywords: audit, compliance, log entry, trail
- The audit log is append-only: entries are never updated or deleted, and there is no capacity
  limit that overwrites entries.
- Each entry: `event`, `actor`, `timestamp`, related ids, `amount_cents`.
- Entries are read with `GET /audit-log` (optionally `?refund_id=`). Acceptance criteria check
  audit entries through that endpoint, since a test can only see what the API returns.
- Never store card numbers, `card_token`, API keys or secrets in audit entries.
- If the audit write fails, the business operation is not committed (return 500). Record this
  as a risk, not an acceptance criterion: a test over HTTP cannot make the write fail.
check: require ;; the audit log is append-only ;; (append[- ]only|immutable|never (be )?(updated|deleted|modified|overwritten)|cannot be (updated|deleted|modified)) ;; add: "IF a client tries to update or delete an audit entry, THEN THE SYSTEM SHALL return 405 because the audit log is append-only"
check: forbid ;; audit entries are overwritten or deleted ;; (?=.*(overwrit|delet|purg|rotat|modif))(?=.*(audit|log|entr)) ;; \b(never|not|cannot|no|without|reject\w*|forbid\w*|prevent\w*|block\w*|405|403)\b ;; remove it: audit entries are never overwritten, rotated or deleted, and the log has no capacity limit

## Approvals
keywords: approv, approver, threshold, second, sign-off, four-eyes
- Threshold rules name the exact comparison and test both sides (e.g. "over $500" means
  50000 cents is allowed without approval and 50001 cents needs approval).
- Items needing approval are created as `pending_approval` and have no financial effect
  until approved.
- The approver must be a different user from the requester (self-approval: 403).
check: require ;; the requester cannot approve their own item ;; (?=.*(same user|requester|own refund|own request|self[- ]approv|different (user|person|approver)))(?=.*(403|reject|must|not|different)) ;; add: "IF the requester tries to approve their own item, THEN THE SYSTEM SHALL return 403"
- Approve and reject are explicit endpoints; both write audit entries naming the approver.

## Webhooks
keywords: webhook, callback, signed, signature, event delivery
- Sign with HMAC-SHA256 over `timestamp + "." + body` using a per-merchant secret; send it in a
  `NorthPay-Signature` header with the timestamp so receivers can reject replays (5 minutes).
- Non-2xx response or 5 s timeout: retry with exponential backoff, at most 5 attempts, then mark
  the event `failed` for manual replay.
- Never log webhook secrets.
