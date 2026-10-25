from app.graph.nodes import GraphNodes

def test_retry_limit_routes_to_safe_termination_when_external_fallback_is_blocked() -> None:
    assert GraphNodes.after_grading({"graded_documents": [], "retry_count": 2, "external_fallback_allowed": False}) == "insufficient"

def test_retry_limit_can_use_public_web_fallback() -> None:
    assert GraphNodes.after_grading({"graded_documents": [], "retry_count": 2, "external_fallback_allowed": True}) == "web_search"

def test_relevant_evidence_skips_rewrite() -> None:
    assert GraphNodes.after_grading({"graded_documents": [object()], "retry_count": 0}) == "generate"

def test_web_evidence_requires_at_least_one_validated_source() -> None:
    assert GraphNodes.after_web_evaluation({"validated_web_results": []}) == "insufficient"

