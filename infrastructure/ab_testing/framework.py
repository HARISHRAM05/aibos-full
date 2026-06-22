"""
A/B Testing Framework — compares different AI models for quality and cost.
Randomly assigns requests to model variants and tracks performance.
"""
import random
import time
from observability.logging.logger import get_logger

logger = get_logger(__name__)

# Model variants to test
VARIANTS = {
    "control": {
        "model": "gemini-2.5-flash",
        "tier": "cheap",
        "description": "Gemini Flash — fast and cheap",
        "cost_per_1k_tokens": 0.000075,
    },
    "variant_a": {
        "model": "gemini-2.5-flash",
        "tier": "medium",
        "description": "Gemini Pro — better quality",
        "cost_per_1k_tokens": 0.00125,
    },
}

# Traffic split — 80% control, 20% variant_a
TRAFFIC_SPLIT = {"control": 0.80, "variant_a": 0.20}

class ABTestingFramework:
    def __init__(self):
        self.results = {}  # variant → list of results
        self.assignments = {}  # request_id → variant

    def assign_variant(self, request_id: str) -> str:
        """Assign a variant to a request based on traffic split."""
        if request_id in self.assignments:
            return self.assignments[request_id]

        rand = random.random()
        cumulative = 0
        assigned = "control"
        for variant, pct in TRAFFIC_SPLIT.items():
            cumulative += pct
            if rand <= cumulative:
                assigned = variant
                break

        self.assignments[request_id] = assigned
        return assigned

    def get_model_for_variant(self, variant: str) -> dict:
        return VARIANTS.get(variant, VARIANTS["control"])

    def record_result(self, variant: str, request_id: str, latency_ms: int,
                      tokens_used: int, quality_score: float = None, success: bool = True):
        if variant not in self.results:
            self.results[variant] = []
        self.results[variant].append({
            "request_id": request_id,
            "latency_ms": latency_ms,
            "tokens_used": tokens_used,
            "quality_score": quality_score,
            "success": success,
            "timestamp": time.time(),
        })
        logger.debug(f"A/B Test: variant={variant} latency={latency_ms}ms tokens={tokens_used}")

    def get_stats(self) -> dict:
        stats = {}
        for variant, results in self.results.items():
            if not results:
                continue
            latencies = [r["latency_ms"] for r in results]
            tokens = [r["tokens_used"] for r in results]
            successes = [r for r in results if r["success"]]
            model_info = VARIANTS.get(variant, {})
            total_cost = sum(t * model_info.get("cost_per_1k_tokens", 0) / 1000 for t in tokens)

            stats[variant] = {
                "model": model_info.get("model", "unknown"),
                "description": model_info.get("description", ""),
                "total_requests": len(results),
                "success_rate": round(len(successes) / len(results) * 100, 1),
                "avg_latency_ms": round(sum(latencies) / len(latencies)),
                "min_latency_ms": min(latencies),
                "max_latency_ms": max(latencies),
                "avg_tokens": round(sum(tokens) / len(tokens)),
                "total_cost_usd": round(total_cost, 6),
                "traffic_pct": TRAFFIC_SPLIT.get(variant, 0) * 100,
            }

        # Determine winner
        winner = None
        if len(stats) >= 2:
            # Winner = best success rate, then lowest latency
            sorted_variants = sorted(
                stats.items(),
                key=lambda x: (-x[1]["success_rate"], x[1]["avg_latency_ms"])
            )
            winner = sorted_variants[0][0]

        return {
            "variants": stats,
            "winner": winner,
            "total_assignments": len(self.assignments),
            "traffic_split": TRAFFIC_SPLIT,
        }

    def get_recommendation(self) -> str:
        stats = self.get_stats()
        if not stats["variants"]:
            return "Not enough data yet — run more commands to collect A/B test results."

        winner = stats.get("winner")
        if winner:
            w = stats["variants"][winner]
            return f"Winner: {winner} ({w['model']}) — {w['success_rate']}% success rate, {w['avg_latency_ms']}ms avg latency, ${w['total_cost_usd']} total cost"
        return "Collecting data..."

ab_framework = ABTestingFramework()
