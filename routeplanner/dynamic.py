import json

from routeplanner.graph import load_graph

from routeplanner.traffic import (
    apply_road_conditions
)

from routeplanner.routing import (
    calculate_route
)

from routeplanner.multicriteria import (
    weighted_route
)

from routeplanner.turns import (
    turn_aware_route
)


def dynamic_route(
    graph,
    source,
    target,
    objective="fastest",
    algorithm="dijkstra",
    weights=None,
    traffic=None,
    closures=None,
    turn_penalties=None
):
    objective = objective.lower()

    algorithm = algorithm.lower()

    if algorithm not in (
        "dijkstra",
        "astar",
        "turn_aware"
    ):

        raise ValueError(
            f"Unsupported algorithm: {algorithm}"
        )

    working_graph = apply_road_conditions(
        graph,

        traffic=traffic,

        closures=closures
    )

    if (
        turn_penalties is not None
        or algorithm == "turn_aware"
    ):

        result = turn_aware_route(
            working_graph,

            source,

            target,

            objective=objective,

            weights=weights,

            turn_penalties=turn_penalties
        )

    elif objective == "weighted":

        result = weighted_route(
            working_graph,

            source,

            target,

            weights=weights,

            algorithm=algorithm
        )

    else:

        result = calculate_route(
            working_graph,

            source,

            target,

            objective=objective,

            algorithm=algorithm
        )

    # CONSISTENT TIME METADATA

    result["metrics"].setdefault(
        "road_time_min",
        result["metrics"]["time_min"]
    )

    result["metrics"].setdefault(
        "turn_delay_min",
        0.0
    )

    result.setdefault(
        "turns",
        []
    )

    result.setdefault(
        "turn_penalties",
        None
    )

    result["requested_algorithm"] = (
        algorithm
    )

    result["traffic"] = {
        edge_id: float(multiplier)

        for edge_id, multiplier in (
            traffic or {}
        ).items()
    }

    result["closures"] = sorted(
        set(closures or [])
    )

    return result


if __name__ == "__main__":

    graph = load_graph()

    source = "N1_0"

    target = "N1_4"

    toll_traffic = {
        attributes["edge_id"]: 3.0

        for _, _, attributes in graph.edges(
            data=True
        )

        if attributes["road_type"] == "toll_avenue"
    }

    scenarios = {

        "normal": {},

        "heavy_traffic": {
            "traffic": toll_traffic
        },

        "turn_aware": {
            "algorithm": "turn_aware"
        }
    }

    for name, options in scenarios.items():

        result = dynamic_route(
            graph,

            source,

            target,

            **options
        )

        print(f"\nScenario: {name}")

        print(
            json.dumps(
                result,
                indent=4
            )
        )