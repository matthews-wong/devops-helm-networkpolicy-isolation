# devops-helm-networkpolicy-isolation

A small Helm chart for an nginx-served web service that is isolated at the
network layer. Every pod is covered by a default-deny `NetworkPolicy`; the
chart then opens only what the service needs:

- ingress to the container port from selected namespaces (for example the
  ingress controller)
- egress to cluster DNS on port 53 (UDP and TCP)
- egress to explicitly listed CIDRs and ports, nothing else

## Layout

```
charts/netpol-web/        the chart (values-dev.yaml, values-prod.yaml per environment)
scripts/check_netpol.py   asserts the rendered policy is deny-by-default and matches the pods
tests/                    unittest suite that renders the chart and mutates the result
```

## Usage

```
helm template np charts/netpol-web -f charts/netpol-web/values-prod.yaml
```

## Values

| Key | Purpose |
| --- | --- |
| `networkPolicy.enabled` | render both policies (default `true`) |
| `networkPolicy.ingressNamespaces` | namespaces allowed to reach the container port |
| `networkPolicy.dns` | namespace and pod labels of cluster DNS |
| `networkPolicy.egress` | extra `cidr` + `ports` entries; empty by default |

## Design notes

- Two policies, one concern each: `-default-deny` selects every pod and has
  no rules; `-allow` selects only this release's pods and adds the openings.
  Kubernetes policies are additive, so removing an opening never needs the
  deny policy to change.
- An empty `from` list matches every source. The chart therefore drops the
  whole ingress rule when `ingressNamespaces` is empty, which means deny.
- DNS egress is scoped to the DNS pods, not to port 53 everywhere.
- Policies only take effect with a CNI that enforces them (Calico, Cilium,
  and similar); on one that does not, they are silently ignored.

## Validation

```
make validate
```

Runs `helm lint`, renders each environment through `kubeconform -strict`
(Kubernetes 1.33.0), runs `scripts/check_netpol.py` on the output, and then
the unit tests. Checked with Helm 4.3.0 and kubeconform 0.6.7. Enforcement
itself needs a real cluster and is not tested here.
