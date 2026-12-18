CHART := charts/netpol-web
K8S_VERSION := 1.33.0
ENVS := dev prod

.PHONY: validate lint render test

validate: lint render test

lint:
	helm lint $(CHART) $(foreach e,$(ENVS),-f $(CHART)/values-$(e).yaml)

render:
	@for env in $(ENVS); do \
		helm template np $(CHART) -f $(CHART)/values-$$env.yaml > /tmp/np-$$env.yaml || exit 1; \
		kubeconform -strict -summary -kubernetes-version $(K8S_VERSION) /tmp/np-$$env.yaml || exit 1; \
		python3 scripts/check_netpol.py /tmp/np-$$env.yaml || exit 1; \
	done

test:
	python3 -m unittest discover -s tests -t .
