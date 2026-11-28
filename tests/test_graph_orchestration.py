from agent.graph_multi import build_graph as build_multi_graph
from agent.graph_single import build_graph as build_single_graph


def test_multi_agent_graph_routes_critic_back_to_evidence():
    graph = build_multi_graph().get_graph()

    assert {"supervisor", "evidence_round", "critic", "finalize", "finish_capped"} <= set(graph.nodes)
    assert any(edge.source == "critic" and edge.target == "evidence_round" for edge in graph.edges)


def test_single_agent_graph_has_report_and_budget_paths():
    graph = build_single_graph().get_graph()

    assert {"investigate", "finish_report", "finish_capped"} <= set(graph.nodes)
