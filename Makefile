PY=PYTHONPATH=src python3
.PHONY: data test run bench all
data: ; python3 data/generate_reference_portfolio.py
test: ; $(PY) -m unittest discover -s tests -t . -v
run:  ; $(PY) -m separation_planner.cli run --data data/portfolio --out outputs/demo --reference data/reference/expert_plan.yaml
bench: ; $(PY) benchmarks/real_pypi_graph.py && $(PY) benchmarks/real_stdlib_import_graph.py && $(PY) benchmarks/bench_scc.py && $(PY) benchmarks/bench_ingest.py
all: data test run bench
