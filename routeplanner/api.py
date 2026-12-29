from contextlib import asynccontextmanager
from typing import Literal

import networkx as nx

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from routeplanner.graph import load_graph, graph_summary
from routeplanner.dynamic import dynamic_route
from routeplanner.traffic import apply_road_conditions
from routeplanner.multicriteria import pareto_routes


class RouteRequest(BaseModel):
    source: str
    target: str

    objective: Literal[
        "fastest",
        "shortest",
        "cheapest",
        "eco",
        "weighted"
    ] = "fastest"

    algorithm: Literal[
        "dijkstra",
        "astar",
        "turn_aware"
    ] = "dijkstra"

    weights: dict[str, float] | None = None

    traffic: dict[str, float] = Field(
        default_factory=dict
    )

    closures: list[str] = Field(
        default_factory=list
    )

    turn_penalties: dict[str, float] | None = None


class AlternativesRequest(BaseModel):
    source: str
    target: str

    weights: dict[str, float] | None = None

    traffic: dict[str, float] = Field(
        default_factory=dict
    )

    closures: list[str] = Field(
        default_factory=list
    )

    k_per_objective: int = Field(
        default=5,
        ge=1,
        le=20
    )


def create_app(graph=None):

    @asynccontextmanager
    async def lifespan(app):
        app.state.graph = (
            graph if graph is not None
            else load_graph()
        )
        yield

    app = FastAPI(
        title="Intelligent Route Planner",
        description=(
            "Graph-based route planning using Dijkstra, "
            "A*, weighted routing and Pareto alternatives."
        ),
        version="1.0.0",
        lifespan=lifespan
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        allow_methods=["GET", "POST"],
        allow_headers=["*"]
    )

    @app.get("/")
    def home():
        return {
            "application": "Intelligent Route Planner",
            "status": "running",
            "documentation": "/docs"
        }

    @app.get("/health")
    def health():
        return {
            "status": "healthy",
            "graph": graph_summary(app.state.graph)
        }

    @app.get("/network")
    def network():
        graph = app.state.graph

        nodes = [
            {
                "node_id": node,
                "x_km": data["x_km"],
                "y_km": data["y_km"],
                "coordinates": [
                    data["y_km"],
                    data["x_km"]
                ]
            }
            for node, data in graph.nodes(data=True)
        ]

        edges = [
            {
                "source": source,
                "target": target,
                **data
            }
            for source, target, data
            in graph.edges(data=True)
        ]

        return {
            "nodes": nodes,
            "edges": edges
        }

    @app.post("/route")
    def route(request: RouteRequest):
        try:
            return dynamic_route(
                app.state.graph,
                request.source,
                request.target,
                objective=request.objective,
                algorithm=request.algorithm,
                weights=request.weights,
                traffic=request.traffic,
                closures=request.closures,
                turn_penalties=request.turn_penalties
            )

        except nx.NodeNotFound as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            ) from error

        except nx.NetworkXNoPath as error:
            raise HTTPException(
                status_code=404,
                detail="No available route found."
            ) from error

        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail=str(error)
            ) from error

    @app.post("/alternatives")
    def alternatives(request: AlternativesRequest):
        try:
            updated_graph = apply_road_conditions(
                app.state.graph,
                traffic=request.traffic,
                closures=request.closures
            )

            result = pareto_routes(
                updated_graph,
                request.source,
                request.target,
                k=request.k_per_objective,
                weights=request.weights
            )

            result["traffic"] = request.traffic
            result["closures"] = request.closures

            return result

        except nx.NodeNotFound as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            ) from error

        except nx.NetworkXNoPath as error:
            raise HTTPException(
                status_code=404,
                detail="No alternative routes found."
            ) from error

        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail=str(error)
            ) from error

    return app


app = create_app()