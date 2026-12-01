# Admission availability

## Measured behavior (Day 12)

With the Kyverno admission controller scaled to zero:

- The `kyverno-resource-validating-webhook-cfg` configuration is removed. It holds the 
  `ivpol` signature check for the operator image.
- Only `kyverno-cleanup-validating-webhook-cfg` and `kyverno-ttl-validating-webhook-cfg` remain.
- A pod using `ghcr.io/infrastructure-thesis/kubernetes-fintech-operator:latest` is admitted 
  without a signature check.

With the controller running, the same pod without a pinned digest is denied (Day 9).

## Implication

The signature gate fails open during controller downtime. `failurePolicy: Fail` only applies 
while the webhook is registered.

## Mitigations under consideration

- Run more than one admission controller replica with a PodDisruptionBudget. Not yet verified 
  that this keeps the webhook registered during a single-pod failure.
- Verify the signature in the deploy path (Helm or CI) before applying the chart.
  This does not cover direct `kubectl apply`.
- Apply when the admission controller is down or has no endpoints.

## Current configuration (kyverno chart 3.10.0, Kyverno v1.20.0)

- admissionController replicas: not set in values (chart default). Kyverno warns at install
  that fewer than 2 replicas is not high availability, so the effective count is 1.
- admissionController PodDisruptionBudget: minAvailable 1. With one replica this blocks
  voluntary evictions only, not crashes.
- admissionController memory limit: 384Mi. A second replica would double admission memory use.
- Autoscaling: disabled.
