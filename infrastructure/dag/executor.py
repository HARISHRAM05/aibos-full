"""
DAG Task Executor — Directed Acyclic Graph based parallel execution.
Replaces sequential T1→T2→T3 with intelligent parallel execution.
Tasks without dependencies run in parallel, dependent tasks wait.
"""
import asyncio
from observability.logging.logger import get_logger
logger = get_logger(__name__)

class DAGExecutor:
    """
    Executes tasks as a DAG — parallel where possible, sequential where needed.
    
    Example DAG:
    Research (T1) ──→ Sales (T2) ──→ CRM (T3)
                 ↘──→ Marketing (T4) [runs parallel with Sales]
    """

    def build_dag(self, tasks: list) -> dict:
        """Build dependency graph from tasks."""
        dag = {}
        for task in tasks:
            task_id = task.get("task_id")
            params = task.get("parameters", {})
            depends_on = params.get("depends_on", None)
            dag[task_id] = {
                "task": task,
                "depends_on": depends_on,
                "status": "pending",
                "output": None,
            }
        return dag

    def get_ready_tasks(self, dag: dict) -> list:
        """Get tasks that are ready to execute (dependencies completed)."""
        ready = []
        for task_id, node in dag.items():
            if node["status"] != "pending":
                continue
            dep = node["depends_on"]
            if dep is None:
                ready.append(task_id)
            elif isinstance(dep, str) and dag.get(dep, {}).get("status") == "completed":
                ready.append(task_id)
            elif isinstance(dep, list) and all(dag.get(d, {}).get("status") == "completed" for d in dep):
                ready.append(task_id)
        return ready

    async def execute(self, tasks: list, agent_map: dict, tenant_id: str, db) -> dict:
        """Execute tasks as DAG — parallel where possible."""
        dag = self.build_dag(tasks)
        all_outputs = {}
        max_iterations = 20
        iteration = 0

        while iteration < max_iterations:
            iteration += 1
            ready = self.get_ready_tasks(dag)
            if not ready:
                # Check if all done
                pending = [t for t, n in dag.items() if n["status"] == "pending"]
                if not pending:
                    break
                # Deadlock — run remaining sequentially
                for task_id in pending:
                    dag[task_id]["depends_on"] = None
                continue

            # Execute ready tasks in PARALLEL
            logger.info(f"DAG: Running {len(ready)} tasks in parallel: {ready}")

            async def run_task(task_id):
                node = dag[task_id]
                task = node["task"]
                dep = node["depends_on"]

                # Inject dependency outputs
                dep_outputs = {}
                if dep:
                    deps = [dep] if isinstance(dep, str) else dep
                    for d in deps:
                        if d in all_outputs:
                            dep_outputs[d] = all_outputs[d]

                task["dependency_outputs"] = dep_outputs
                task["tenant_id"] = tenant_id

                department = task.get("department", "crm")
                import importlib
                AGENT_MAP = {
                    "research": "services.research.agent",
                    "marketing": "services.marketing.agent",
                    "sales": "services.sales.agent",
                    "crm": "services.crm.agent",
                    "finance": "services.finance.agent",
                    "hr": "services.hr.agent",
                    "analytics": "services.analytics.agent",
                }
                agent_module = AGENT_MAP.get(department, "services.crm.agent")
                try:
                    mod = importlib.import_module(agent_module)
                    result = await asyncio.wait_for(mod.agent.execute(task), timeout=300)
                    dag[task_id]["status"] = "completed"
                    dag[task_id]["output"] = result
                    all_outputs[task_id] = result
                    logger.info(f"DAG: ✅ {task_id} ({department}) completed")
                    return result
                except Exception as e:
                    logger.error(f"DAG: ❌ {task_id} failed: {e}")
                    dag[task_id]["status"] = "failed"
                    return {"status": "failed", "error": str(e)}

            # Run all ready tasks concurrently
            await asyncio.gather(*[run_task(tid) for tid in ready])

        completed = [t for t, n in dag.items() if n["status"] == "completed"]
        failed = [t for t, n in dag.items() if n["status"] == "failed"]
        logger.info(f"DAG execution complete: {len(completed)} done, {len(failed)} failed")

        return {
            "completed": completed,
            "failed": failed,
            "outputs": all_outputs,
        }

dag_executor = DAGExecutor()
