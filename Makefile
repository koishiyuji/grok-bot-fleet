# One command to re-check the executable claims in this repository. Needs bash and python3 only.
.PHONY: verify
verify:
	bash scripts/check-redaction.sh .
	bash zero-token-scheduler/examples/weekly-digest-demo/run_demo.sh
	bash lifecycle-starter/run_demo.sh
	PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lifecycle-starter/tests -v
