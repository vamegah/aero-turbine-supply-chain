
# Copilot Instructions for AeroTurbine Supply Chain

## Project Overview
Enterprise-grade, multi-agent supply chain system using Microsoft Semantic Kernel and Azure AI Foundry. Automates BOM generation, inventory checks, supplier analysis, and PO creation. All I/O is async for high throughput.

## Architecture & Patterns
- **Orchestrator-Worker Pattern:** `src/agents/orchestrator_agent.py` delegates to specialized agents for each workflow step.
- **Specialized Agents:**
  - BOM Generator (`src/agents/bom_generator_agent.py`): prompt chaining for BOM creation
  - Inventory Agent (`src/agents/inventory_agent.py`): parallel stock checks
  - Supplier Analyzer (`src/agents/supplier_analyzer_agent.py`): evaluator-optimizer for supplier selection
  - PO Creator (`src/agents/po_creator_agent.py`): purchase order generation
  - Validator Agent (`src/agents/validator_agent.py`): compliance/quality
  - Resource Manager (`src/agents/resource_manager_agent.py`): resource allocation/validation
- **Workflow Orchestration:** Main logic in `src/workflows/supply_chain_orchestrator.py` (see for agent coordination and async patterns).
- **Services:** Business logic and integrations in `src/services/` (Azure, Cosmos DB, monitoring, caching).
- **Plugins:** Integrations in `src/plugins/` (ERP, inventory, supplier, logging). Add new integrations here.
- **Config:** Centralized in `src/config/` (YAML, Python modules). Use for agent settings, prompt templates, health checks.
- **Data Models:** Pydantic schemas in `src/data_models/`.

## Developer Workflows
- **Run workflow:**
  - `make run-workflow` or `python -m src.workflows.supply_chain_orchestrator`
- **Testing:**
  - All: `make test`  
  - Unit: `make test-unit`  
  - Integration: `make test-integration`  
  - E2E: `make test-e2e`  
  - Coverage: `pytest --cov=src --cov-report=html`
  - Performance: `make test-performance`
  - Test with markers: see Makefile for `test-slow`, `test-azure`, etc.
- **Docker:**
  - Build: `make docker-build`  
  - Up: `make docker-up`  
  - Logs: `docker-compose logs -f`  
  - Test: `make docker-test`
- **Kubernetes/Terraform:** See `infrastructure/` for deployment configs.

## Project Conventions & Patterns
- **Async everywhere:** All I/O and agent calls use `async def`/`await`.
- **Prompt chaining:** Agents decompose tasks into sequential LLM calls (see BOM Generator).
- **Evaluator-optimizer:** Supplier analysis iteratively refines and selects best options.
- **Parallel agent execution:** Inventory and other checks run concurrently for speed.
- **Config-driven:** All settings, templates, and thresholds in YAML or Python config files.
- **Extensible plugins:** Add new system integrations in `src/plugins/`.
- **Agent persona/config:** Each agent defined with persona, capabilities, and parameters (see `src/agents/__init__.py`).
- **Monitoring:** Real-time metrics, logs, and health checks via `/health` endpoint and `src/services/monitoring_service.py`.
- **Security:** JWT auth, Azure Key Vault, Pydantic validation, audit logging.

## Integration Points
- **Azure AI/Foundry:** LLM calls and agent logic
- **Cosmos DB:** Data persistence
- **ERP/Inventory/Supplier:** Via plugins
- **Monitoring:** Metrics, logs, and health checks

## Key Files & Directories
- `src/agents/` — agent implementations and configs
- `src/workflows/` — workflow orchestration
- `src/services/` — business logic and integrations
- `src/plugins/` — external system plugins
- `src/config/` — configuration (YAML, Python)
- `src/data_models/` — data schemas
- `tests/` — test suite (unit, integration, e2e)
- `infrastructure/` — deployment configs (Docker, K8s, Terraform)

## Example: Adding a New Agent
1. Create agent in `src/agents/` (subclass `BaseAgent`).
2. Register in orchestrator/workflow and `src/agents/__init__.py`.
3. Add config in `src/config/` if needed.
4. Add tests in `tests/unit/` and/or `tests/integration/`.

---
For unclear or missing conventions, review `README.md`, Makefile, and agent review docs, or ask maintainers.
