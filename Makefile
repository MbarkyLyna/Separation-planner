PY=PYTHONPATH=src python3
AS_OF=2026-12-06
START=2027-01-11
.PHONY: data test lint run bench all sync neo4j-up test-integration
data: ; python3 data/generate_reference_portfolio.py
test: ; $(PY) -m unittest discover -s tests -t . -v
lint: ; ruff check src tests benchmarks scripts
sync: ; python3 scripts/sync_templates.py
# demo output is pinned (as-of + start) so it is reproducible; it is stamped DEMO because data/portfolio/provenance.yaml says so
run:  ; $(PY) -m separation_planner.cli run --data data/portfolio --out outputs/demo --reference data/reference/expert_plan.yaml --as-of $(AS_OF) --start $(START)
bench: ; $(PY) benchmarks/real_pypi_graph.py && $(PY) benchmarks/real_stdlib_import_graph.py && $(PY) benchmarks/bench_scc.py && $(PY) benchmarks/bench_ingest.py
all: data test run bench
neo4j-up: ; NEO4J_PASSWORD=$${NEO4J_PASSWORD:?set NEO4J_PASSWORD} docker compose -f neo4j/docker-compose.yml up -d --wait
test-integration: ; NEO4J_URI=$${NEO4J_URI:-bolt://localhost:7687} NEO4J_USER=$${NEO4J_USER:-neo4j} NEO4J_PASSWORD=$${NEO4J_PASSWORD:?set NEO4J_PASSWORD} $(PY) -m unittest tests.test_neo4j_integration tests.test_llm_resolver tests.test_mcp_sdk_client -v
