import math
import json

from itertools import islice

import networkx as nx

from routeplanner.graph import load_graph

from routeplanner.costs import (
    time_cost,
    distance_cost,
    toll_cost,
    eco_cost,
    get_weight_function,
    path_metrics
)

from routeplanner.routing import (
    calculate_route,
    validate_endpoints,
    prepare_weight,
    path_coordinates
)


DEFAULT_WEIGHTS = {
    "time": 0.50,
    "distance": 0.25,
    "toll": 0.15,
    "eco": 0.10
}


COST_SCALES = {
    "time": 10.0,
    "distance": 5.0,
    "toll": 50.0,
    "eco": 5.0
}


METRIC_KEYS = {
    "time": "time_min",
    "distance": "distance_km",
    "toll": "toll_inr",
    "eco": "eco_cost"
}


def normalize_weights(weights=None):

    if weights is None:

        weights = DEFAULT_WEIGHTS

    unknown = (
        set(weights)
        - set(DEFAULT_WEIGHTS)
    )

    if unknown:

        raise ValueError(
            f"Unknown weight keys: {sorted(unknown)}"
        )

    normalized = {}

    for key in DEFAULT_WEIGHTS:

        value = float(
            weights.get(key, 0.0)
        )

        if (
            not math.isfinite(value)
            or value < 0
        ):

            raise ValueError(
                "Weights must be finite "
                "and nonnegative"
            )

        normalized[key] = value

    total = sum(
        normalized.values()
    )

    if (
        total <= 0
        or not math.isfinite(total)
    ):

        raise ValueError(
            "At least one weight must be positive"
        )

    return {
        key: value / total

        for key, value in normalized.items()
    }


def weighted_cost_function(weights=None):

    weights = normalize_weights(
        weights
    )

    def weight(
        source,
        target,
        attributes
    ):
        return (

            weights["time"]
            * time_cost(
                source,
                target,
                attributes
            )
            / COST_SCALES["time"]

            +

            weights["distance"]
            * distance_cost(
                source,
                target,
                attributes
            )
            / COST_SCALES["distance"]

            +

            weights["toll"]
            * toll_cost(
                source,
                target,
                attributes
            )
            / COST_SCALES["toll"]

            +

            weights["eco"]
            * eco_cost(
                source,
                target,
                attributes
            )
            / COST_SCALES["eco"]
        )

    return weight


def weighted_metrics_score(
    metrics,
    weights=None
):
    weights = normalize_weights(
        weights
    )

    return sum(

        weights[key]
        * metrics[METRIC_KEYS[key]]
        / COST_SCALES[key]

        for key in weights
    )


def weighted_route(
    graph,
    source,
    target,
    weights=None,
    algorithm="dijkstra"
):
    normalized = normalize_weights(
        weights
    )

    weight = weighted_cost_function(
        normalized
    )

    result = calculate_route(
        graph,

        source,

        target,

        objective="weighted",

        algorithm=algorithm,

        weight=weight
    )

    result["weights"] = normalized

    result["cost_scales"] = dict(
        COST_SCALES
    )

    return result


def k_shortest_paths(
    graph,
    source,
    target,
    weight,
    k=5
):
    if (
        not isinstance(k, int)
        or k <= 0
    ):

        raise ValueError(
            "K must be a positive integer"
        )

    validate_endpoints(
        graph,
        source,
        target
    )

    validated_weight = prepare_weight(
        graph,
        weight
    )

    # COPY THE GRAPH TO ATTACH
    # TEMPORARY EDGE COSTS

    working_graph = graph.copy()

    for first, second, attributes in working_graph.edges(
        data=True
    ):

        attributes["_candidate_cost"] = (
            validated_weight(
                first,
                second,
                attributes
            )
        )

    generator = nx.shortest_simple_paths(
        working_graph,

        source,

        target,

        weight="_candidate_cost"
    )

    return list(
        islice(
            generator,
            k
        )
    )


def dominates(
    first,
    second,
    tolerance=1e-9
):
    keys = list(
        METRIC_KEYS.values()
    )

    no_worse = all(

        first[key] <= (
            second[key] + tolerance
        )

        for key in keys
    )

    strictly_better = any(

        first[key] < (
            second[key] - tolerance
        )

        for key in keys
    )

    return (
        no_worse
        and strictly_better
    )


def pareto_filter(candidates):

    frontier = []

    for index, candidate in enumerate(
        candidates
    ):

        dominated = any(

            dominates(
                other["metrics"],
                candidate["metrics"]
            )

            for other_index, other in enumerate(
                candidates
            )

            if other_index != index
        )

        if not dominated:

            frontier.append(
                candidate
            )

    return frontier


def generate_candidates(
    graph,
    source,
    target,
    k=5,
    weights=None
):
    normalized = normalize_weights(
        weights
    )

    objectives = {
        objective: get_weight_function(
            objective
        )

        for objective in [
            "fastest",
            "shortest",
            "cheapest",
            "eco"
        ]
    }

    objectives["weighted"] = (
        weighted_cost_function(
            normalized
        )
    )

    candidates = {}

    for objective, weight in objectives.items():

        paths = k_shortest_paths(
            graph,

            source,

            target,

            weight,

            k=k
        )

        for path in paths:

            key = tuple(path)

            if key not in candidates:

                metrics = path_metrics(
                    graph,
                    path
                )

                candidates[key] = {
                    "path": path,

                    "coordinates": path_coordinates(
                        graph,
                        path
                    ),

                    "metrics": metrics,

                    "weighted_score": (
                        weighted_metrics_score(
                            metrics,
                            normalized
                        )
                    ),

                    "sources": []
                }

            candidates[key][
                "sources"
            ].append(objective)

    return list(
        candidates.values()
    )


def pareto_routes(
    graph,
    source,
    target,
    k=5,
    weights=None
):
    normalized = normalize_weights(
        weights
    )

    candidates = generate_candidates(
        graph,

        source,

        target,

        k=k,

        weights=normalized
    )

    frontier = pareto_filter(
        candidates
    )

    frontier.sort(
        key=lambda route: (
            route["weighted_score"],
            tuple(route["path"])
        )
    )

    for index, route in enumerate(
        frontier,
        start=1
    ):

        route["rank"] = index

    return {
        "source": source,

        "target": target,

        "k_per_objective": k,

        "candidate_count": len(
            candidates
        ),

        "pareto_count": len(
            frontier
        ),

        "weights": normalized,

        "cost_scales": dict(
            COST_SCALES
        ),

        "alternatives": frontier
    }


if __name__ == "__main__":

    graph = load_graph()

    source = "N1_0"

    target = "N1_4"

    print("\nBalanced weighted route")

    print(
        json.dumps(
            weighted_route(
                graph,
                source,
                target
            ),
            indent=4
        )
    )

    print("\nPareto alternatives")

    print(
        json.dumps(
            pareto_routes(
                graph,
                source,
                target,
                k=5
            ),
            indent=4
        )
    )