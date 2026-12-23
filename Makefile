# Everything runs on the Python standard library: no install, no key, no network.
PY ?= python3

.PHONY: all check test clean
all: check

check:
	$(PY) src/checker.py
	$(PY) src/rewrite.py
	$(PY) src/evaluate.py
	$(PY) src/report.py

test:
	$(PY) src/build_corpus.py
	$(PY) src/checker.py

clean:
	rm -f out/results.json out/scores.json out/report.html
