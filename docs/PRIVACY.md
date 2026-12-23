# Privacy-Aware Design (Feature S)

## What data this system uses, and why

| Field | Purpose | Notes |
|---|---|---|
| `customer_id` | Link returns to a trust profile | Synthetic in the demo dataset; in production this should be an internal, non-reusable ID, not an email or phone number |
| `customer_name` | Demo readability only | **Not used by the model.** Stored only so the dashboard is legible during a demo. See "What we'd change for production" below |
| `device_id` | Network/ring detection | A hashed device fingerprint in production, not a raw identifier |
| `pincode` | Geographic risk signal | Coarse-grained (6-digit postal code), not a street address |
| Order/return behavioral fields (`return_ratio_30d`, `order_value`, `days_to_return`, etc.) | Core model features | Behavioral, not identity data |

## What this system deliberately does NOT use

- No payment card numbers, CVVs, or any PCI-scope data
- No full shipping address -- pincode only
- No biometric, health, or other special-category data
- No permanent ban lists or cross-merchant identity sharing

## Separation of identifiers from behavioral features

The model itself (`app/ml/`) never receives `customer_id`, `customer_name`,
or `device_id` as input features -- see `feature_columns.json`. Those
identifiers are used only by the persistence and network-analysis layers
(`app/services/trust_service.py`, `app/services/network_service.py`) to
group behavioral records together. The risk score is computed purely from
behavioral/transactional signals.

## What we'd change before production

This is a hackathon-scale prototype and should not be deployed as-is with
real customer data. Before production use:

1. **Hash `customer_id` and `device_id`** at ingestion, keeping the mapping
   in a separate, access-controlled service -- not in the same database as
   behavioral scores.
2. **Drop `customer_name` entirely** from the risk pipeline; it exists here
   only for demo readability.
3. **Add row-level access control** in the database so only authorized
   reviewers can see a specific merchant's cases.
4. **Add data retention limits** -- audit logs and resolved cases should
   expire, not accumulate indefinitely.
5. **Encrypt the SQLite file at rest**, or move to a managed database with
   encryption-at-rest as a platform feature.
