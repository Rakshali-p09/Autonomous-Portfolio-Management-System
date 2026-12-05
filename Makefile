.PHONY: run test benchmark
run:
	PYTHONPATH=src python -m portfolio_system --clients 50 --months 24 --seed 2026

test:
	python -m pytest -q

benchmark:
	PYTHONPATH=src python benchmarks/run.py
