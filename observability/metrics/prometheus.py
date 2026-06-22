"""Prometheus metrics for AI-BOS."""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time

# Counters
commands_total = Counter('aibos_commands_total', 'Total commands processed', ['tenant_id', 'intent'])
leads_generated_total = Counter('aibos_leads_generated_total', 'Total leads generated', ['tenant_id', 'location', 'industry'])
llm_calls_total = Counter('aibos_llm_calls_total', 'Total LLM API calls', ['model', 'tier'])
llm_cost_total = Counter('aibos_llm_cost_usd_total', 'Total LLM cost in USD', ['model', 'tier'])
tasks_completed_total = Counter('aibos_tasks_completed_total', 'Total tasks completed', ['department', 'status'])
emails_sent_total = Counter('aibos_emails_sent_total', 'Total emails sent', ['tenant_id'])

# Histograms
command_latency = Histogram('aibos_command_latency_seconds', 'Command processing latency', ['intent'], buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0])
llm_latency = Histogram('aibos_llm_latency_seconds', 'LLM call latency', ['model'], buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0])
pipeline_latency = Histogram('aibos_pipeline_latency_seconds', 'Full pipeline latency', buckets=[1.0, 5.0, 10.0, 30.0, 60.0])

# Gauges
active_workers = Gauge('aibos_active_workers', 'Number of active workers')
queue_depth = Gauge('aibos_queue_depth', 'Redis queue depth')
budget_used_pct = Gauge('aibos_budget_used_pct', 'Budget used percentage', ['tenant_id'])
hot_leads_gauge = Gauge('aibos_hot_leads_total', 'Total HOT leads in CRM', ['tenant_id'])
total_leads_gauge = Gauge('aibos_total_leads', 'Total leads in CRM', ['tenant_id'])

# Set initial worker count
active_workers.set(3)

def get_metrics():
    return generate_latest()

def get_content_type():
    return CONTENT_TYPE_LATEST
