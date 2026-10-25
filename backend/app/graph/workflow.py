from langgraph.graph import END, START, StateGraph
from app.graph.nodes import GraphNodes
from app.graph.state import AgentState
class AgenticWorkflow:
    def __init__(self, nodes: GraphNodes) -> None:
        builder = StateGraph(AgentState)
        builder.add_node("router", nodes.route); builder.add_node("retriever", nodes.retrieve); builder.add_node("grader", nodes.grade); builder.add_node("rewriter", nodes.rewrite); builder.add_node("web_search", nodes.web_search); builder.add_node("evaluate_web", nodes.evaluate_web); builder.add_node("generate", nodes.generate_answer); builder.add_node("provenance", nodes.validate_provenance); builder.add_node("insufficient", nodes.insufficient)
        builder.add_edge(START, "router")
        builder.add_conditional_edges("router", nodes.after_router, {"retrieve": "retriever", "generate": "generate", "web_search": "web_search"})
        builder.add_edge("retriever", "grader")
        builder.add_conditional_edges("grader", nodes.after_grading, {"generate": "generate", "rewrite": "rewriter", "web_search": "web_search", "insufficient": "insufficient"})
        builder.add_edge("rewriter", "retriever"); builder.add_edge("web_search", "evaluate_web")
        builder.add_conditional_edges("evaluate_web", nodes.after_web_evaluation, {"generate": "generate", "insufficient": "insufficient"})
        builder.add_edge("generate", "provenance"); builder.add_edge("provenance", END); builder.add_edge("insufficient", END)
        self.graph = builder.compile()
    def invoke(self, query: str, user: object, max_retries: int) -> AgentState:
        return self.graph.invoke({"original_query": query, "authenticated_user": user, "retry_count": 0, "errors": []}, {"recursion_limit": max_retries * 3 + 10})
