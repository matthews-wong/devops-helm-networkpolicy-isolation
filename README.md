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
