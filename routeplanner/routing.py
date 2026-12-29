import math
import json

import networkx as nx

from routeplanner.graph import load_graph

from routeplanner.costs import (
    time_cost,
    get_weight_function,
    path_metrics
)


def validate_endpoints(
    graph,
    source,
    target
):
    if source not in graph:

        raise nx.NodeNotFound(
            f"Unknown starting node: {source}"
        )

    if target not in graph:

        raise nx.NodeNotFound(
            f"Unknown destination node: {target}"
        )


def prepare_weight(graph, weight):

    if not callable(weight):

        raise TypeError(
            "Weight must be a callable function"
        )

    costs = {}

    for source, target, attributes in graph.edges(
        data=True
    ):

        value = float(
            weight(
                source,
                target,
                attributes
            )
        )

        if (
            not math.isfinite(value)
            or value < 0
        ):

            raise ValueError(
                "Edge weights must be finite "
                "and nonnegative"
            )

        costs[
            (source, target)
        ] = value

    def validated_weight(
        source,
        target,
        attributes
    ):
        return costs[
            (source, target)
        ]

    return validated_weight


def straight_line_distance(
    graph,
    first,
    second
):
    a = graph.nodes[first]

    b = graph.nodes[second]

    return math.hypot(
        b["x_km"] - a["x_km"],
        b["y_km"] - a["y_km"]
    )


def make_time_heuristic(graph):

    maximum_speed = max(
        (
            attributes["speed_kmh"]
            / attributes.get(
                "traffic_multiplier",
                1.0
            )

            for _, _, attributes in graph.edges(
                data=True
            )
        ),

        default=0.0
    )

    def heuristic(node, target):

        if maximum_speed <= 0:

            return 0.0

        distance = straight_line_distance(
            graph,
            node,
            target
        )

        return (
            distance / maximum_speed
        ) * 60

    return heuristic


def dijkstra_path(
    graph,
    source,
    target,
    weight=time_cost
):
    validate_endpoints(
        graph,
        source,
        target
    )

    validated_weight = prepare_weight(
        graph,
        weight
    )

    return nx.dijkstra_path(
        graph,

        source=source,

        target=target,

        weight=validated_weight
    )


def astar_path(
    graph,
    source,
    target,
    weight=time_cost,
    heuristic=None
):
    validate_endpoints(
        graph,
        source,
        target
    )

    validated_weight = prepare_weight(
        graph,
        weight
    )

    if heuristic is None:

        if weight is time_cost:

            heuristic = make_time_heuristic(
                graph
            )

        else:

            def heuristic(node, target):

                return 0.0

    return nx.astar_path(
        graph,

        source=source,

        target=target,

        weight=validated_weight,

        heuristic=heuristic
    )


def path_cost(
    graph,
    path,
    weight
):
    validated_weight = prepare_weight(
        graph,
        weight
    )

    total = 0.0

    for source, target in zip(
        path,
        path[1:]
    ):

        total += validated_weight(
            source,
            target,
            graph.edges[source, target]
        )

    return total


def path_coordinates(
    graph,
    path
):
    coordinates = []

    for node in path:

        attributes = graph.nodes[
            node
        ]

        coordinates.append([
            attributes["y_km"],
            attributes["x_km"]
        ])

    return coordinates


def calculate_route(
    graph,
    source,
    target,
    objective="fastest",
    algorithm="dijkstra",
    weight=None,
    heuristic=None
):
    algorithm = algorithm.lower()

    objective = objective.lower()

    if weight is None:

        weight = get_weight_function(
            objective
        )

    if algorithm == "dijkstra":

        path = dijkstra_path(
            graph,
            source,
            target,
            weight=weight
        )

    elif algorithm == "astar":

        path = astar_path(
            graph,
            source,
            target,
            weight=weight,
            heuristic=heuristic
        )

    else:

        raise ValueError(
            f"Unsupported algorithm: {algorithm}"
        )

    return {
        "source": source,

        "target": target,

        "algorithm": algorithm,

        "objective": objective,

        "path": path,

        "coordinates": path_coordinates(
            graph,
            path
        ),

        "cost": path_cost(
            graph,
            path,
            weight
        ),

        "metrics": path_metrics(
            graph,
            path
        )
    }


if __name__ == "__main__":

    graph = load_graph()

    source = "N1_0"

    target = "N1_4"

    for objective in [
        "fastest",
        "shortest",
        "cheapest",
        "eco"
    ]:

        result = calculate_route(
            graph,
            source,
            target,
            objective=objective,
            algorithm="dijkstra"
        )

        print(f"\nObjective: {objective}")

        print(
            json.dumps(
                result,
                indent=4
            )
        )

    print("\nA-Star fastest route")

    result = calculate_route(
        graph,
        source,
        target,
        objective="fastest",
        algorithm="astar"
    )

    print(
        json.dumps(
            result,
            indent=4
        )
    )