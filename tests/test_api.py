import pytest

from fastapi.testclient import TestClient

from routeplanner.api import create_app
from routeplanner.graph import load_graph
from routeplanner.generate_network import write_network


@pytest.fixture
def client(tmp_path):
    write_network(data_dir=tmp_path)
    graph = load_graph(data_dir=tmp_path)

    with TestClient(create_app(graph)) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["graph"]["total_nodes"] == 25


def test_network(client):
    response = client.get("/network")
    data = response.json()

    assert response.status_code == 200
    assert len(data["nodes"]) == 25
    assert len(data["edges"]) == 81


def test_fastest_route(client):
    response = client.post("/route", json={
        "source": "N1_0",
        "target": "N1_4",
        "objective": "fastest"
    })

    assert response.status_code == 200

    data = response.json()

    assert data["path"][0] == "N1_0"
    assert data["path"][-1] == "N1_4"
    assert data["metrics"]["time_min"] == pytest.approx(7)


def test_shortest_route(client):
    response = client.post("/route", json={
        "source": "N1_0",
        "target": "N1_4",
        "objective": "shortest",
        "algorithm": "astar"
    })

    assert response.status_code == 200

    data = response.json()

    assert data["metrics"]["distance_km"] == pytest.approx(4)


def test_weighted_route(client):
    response = client.post("/route", json={
        "source": "N1_0",
        "target": "N1_4",
        "objective": "weighted",
        "weights": {
            "time": 0.5,
            "distance": 0.25,
            "toll": 0.15,
            "eco": 0.1
        }
    })

    assert response.status_code == 200
    assert response.json()["objective"] == "weighted"


def test_dynamic_closure(client):
    response = client.post("/route", json={
        "source": "N0_0",
        "target": "N0_4",
        "closures": ["E001"]
    })

    assert response.status_code == 200

    assert "E001" not in (
        response.json()["metrics"]["edge_ids"]
    )


def test_dynamic_traffic(client):
    response = client.post("/route", json={
        "source": "N0_0",
        "target": "N4_4",
        "traffic": {
            "E081": 3.0
        }
    })

    assert response.status_code == 200
    assert response.json()["traffic"]["E081"] == 3.0


def test_turn_penalties(client):
    response = client.post("/route", json={
        "source": "N1_0",
        "target": "N1_4",
        "turn_penalties": {}
    })

    assert response.status_code == 200
    assert response.json()["algorithm"] == "turn_aware"


def test_alternatives(client):
    response = client.post("/alternatives", json={
        "source": "N1_0",
        "target": "N1_4",
        "k_per_objective": 5
    })

    assert response.status_code == 200

    data = response.json()

    assert data["candidate_count"] >= data["pareto_count"]
    assert data["pareto_count"] >= 1


def test_invalid_node(client):
    response = client.post("/route", json={
        "source": "INVALID_NODE",
        "target": "N1_4"
    })

    assert response.status_code == 404


def test_invalid_traffic(client):
    response = client.post("/route", json={
        "source": "N1_0",
        "target": "N1_4",
        "traffic": {
            "E001": -2
        }
    })

    assert response.status_code == 422