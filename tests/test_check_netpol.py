import copy
import subprocess
import unittest

import yaml

from scripts.check_netpol import check, policies_of, workload_labels

CHART = "charts/netpol-web"


def render(*args):
    cmd = ["helm", "template", "np", CHART, *args]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return list(yaml.safe_load_all(out))


def problems_for(docs):
    return check(policies_of(docs), workload_labels(docs))


class RenderedChartTest(unittest.TestCase):
    def test_defaults_pass(self):
        self.assertEqual(problems_for(render()), [])

    def test_env_values_pass(self):
        for env in ("dev", "prod"):
            self.assertEqual(problems_for(render("-f", f"{CHART}/values-{env}.yaml")), [])

    def test_disabled_policy_renders_none(self):
        docs = render("--set", "networkPolicy.enabled=false")
        with self.assertRaises(ValueError):
            policies_of(docs)

    def test_empty_ingress_list_drops_the_rule(self):
        docs = render("--set", "networkPolicy.ingressNamespaces=null")
        allow = [p for p in policies_of(docs) if p["spec"]["podSelector"]]
        self.assertNotIn("ingress", allow[0]["spec"])
        self.assertEqual(problems_for(docs), [])

    def test_extra_egress_is_rendered_as_ipblock(self):
        docs = render("-f", f"{CHART}/values-prod.yaml")
        allow = [p for p in policies_of(docs) if p["spec"]["podSelector"]][0]
        cidrs = [t["ipBlock"]["cidr"] for r in allow["spec"]["egress"] for t in r["to"] if "ipBlock" in t]
        self.assertEqual(cidrs, ["10.20.0.0/24"])


class RegressionTest(unittest.TestCase):
    def setUp(self):
        self.docs = render()

    def mutate(self, edit):
        docs = copy.deepcopy(self.docs)
        edit(docs)
        return problems_for(docs)

    def policy(self, docs, suffix):
        return next(d for d in docs if d and d["metadata"]["name"].endswith(suffix))

    def test_missing_default_deny_reported(self):
        docs = [d for d in self.docs if not d["metadata"]["name"].endswith("-default-deny")]
        self.assertTrue(any("default-deny" in p for p in problems_for(docs)))

    def test_default_deny_without_egress_type_reported(self):
        def edit(docs):
            self.policy(docs, "-default-deny")["spec"]["policyTypes"] = ["Ingress"]

        self.assertTrue(any("default-deny" in p for p in self.mutate(edit)))

    def test_open_ingress_reported(self):
        def edit(docs):
            del self.policy(docs, "-allow")["spec"]["ingress"][0]["from"]

        self.assertTrue(any("every source" in p for p in self.mutate(edit)))

    def test_open_egress_reported(self):
        def edit(docs):
            self.policy(docs, "-allow")["spec"]["egress"].append({"ports": [{"port": 443}]})

        self.assertTrue(any("every destination" in p for p in self.mutate(edit)))

    def test_missing_dns_reported(self):
        def edit(docs):
            self.policy(docs, "-allow")["spec"]["egress"] = []

        self.assertTrue(any("port 53" in p for p in self.mutate(edit)))

    def test_selector_drift_reported(self):
        def edit(docs):
            self.policy(docs, "-allow")["spec"]["podSelector"]["matchLabels"]["app.kubernetes.io/name"] = "other"

        self.assertTrue(any("does not match" in p for p in self.mutate(edit)))


if __name__ == "__main__":
    unittest.main()
