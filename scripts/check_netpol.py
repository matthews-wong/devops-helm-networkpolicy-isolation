"""Check that a rendered release isolates its pods by default and still reaches DNS."""
import sys

import yaml

DNS_PORT = 53
ANY_SOURCE = {}


def policies_of(docs):
    policies = [doc for doc in docs if doc and doc.get("kind") == "NetworkPolicy"]
    if not policies:
        raise ValueError("no NetworkPolicy in the rendered manifests")
    return policies


def workload_labels(docs):
    for doc in docs:
        if doc and doc.get("kind") == "Deployment":
            return doc["spec"]["template"]["metadata"]["labels"]
    raise ValueError("no Deployment in the rendered manifests")


def is_default_deny(policy):
    spec = policy["spec"]
    return (
        spec.get("podSelector") == {}
        and {"Ingress", "Egress"} <= set(spec.get("policyTypes", []))
        and not spec.get("ingress")
        and not spec.get("egress")
    )


def selects(policy, labels):
    wanted = policy["spec"]["podSelector"].get("matchLabels", {})
    return all(labels.get(key) == value for key, value in wanted.items())


def check(policies, labels):
    problems = []
    if not any(is_default_deny(p) for p in policies):
        problems.append("no default-deny policy: need podSelector {} with Ingress and Egress and no rules")

    allow = [p for p in policies if not is_default_deny(p)]
    for policy in allow:
        name = policy["metadata"]["name"]
        if not selects(policy, labels):
            problems.append(f"{name}: podSelector does not match the workload labels")
        for rule in policy["spec"].get("ingress", []):
            sources = rule.get("from")
            if not sources or ANY_SOURCE in sources:
                problems.append(f"{name}: ingress rule allows every source")
        for rule in policy["spec"].get("egress", []):
            if not rule.get("to"):
                problems.append(f"{name}: egress rule allows every destination")

    dns_ports = {
        port.get("port")
        for p in allow
        for rule in p["spec"].get("egress", [])
        for port in rule.get("ports", [])
    }
    if DNS_PORT not in dns_ports:
        problems.append(f"no egress to port {DNS_PORT}: pods cannot resolve names")
    return problems


def main(argv):
    if len(argv) != 2:
        print("usage: check_netpol.py <rendered.yaml>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        docs = list(yaml.safe_load_all(handle))
    problems = check(policies_of(docs), workload_labels(docs))
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
