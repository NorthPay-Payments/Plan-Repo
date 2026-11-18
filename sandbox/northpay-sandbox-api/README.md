# NorthPay Sandbox API (STAND-IN)

> **Temporary placeholder.** The instructor's real starter repo link was not available.
> Replace this folder (or point `NORTHPAY_REPO_PATH` at the real clone) when the link arrives.

A deliberately flawed payments API, mirroring the gaps described in the capstone brief:

- money stored as floating-point numbers
- no idempotency keys on `POST /payments`
- no refunds
- no audit log
- thin tests

Endpoints: `POST /payments`, `GET /payments/{id}`, `POST /payments/{id}/capture`.
Synthetic data only.
