import math
import heapq

from itertools import count

import networkx as nx

from routeplanner.costs import (
    time_cost,
    get_weight_function,
    path_metrics
)

from routeplanner.routing import (
    validate_endpoints,
    prepare_weight,
    path_cost,
    path_coordinates
)

from routeplanner.multicriteria import (
    normalize_weights,
    weighted_cost_function,
    COST_SCALES
)


DEFAULT_TURN_PENALTIES = {
    "straight": 0.0,
    "left": 0.50,
    "right": 0.25,
    "uturn": 2.0
}


def normalize_turn_penalties(
    penalties=None
):
    penalties = (
        {} if penalties is None
        else penalties
    )

    unknown = (
        set(penalties)
        - set(DEFAULT_TURN_PENALTIES)
    )

    if unknown:

        raise ValueError(
            f"Unknown turn types: {sorted(unknown)}"
        )

    result = dict(
        DEFAULT_TURN_PENALTIES
    )

    for name, value in penalties.items():

        value = float(value)

        if (
            not math.isfinite(value)
            or value < 0
        ):

            raise ValueError(
                "Turn penalties must be "
                "finite and nonnegative"
            )

        result[name] = value

    return result


def classify_turn(
    graph,
    previous,
    current,
    following
):
    if previous is None:

        return "start"

    a = graph.nodes[previous]

    b = graph.nodes[current]

    c = graph.nodes[following]

    incoming_x = (
        b["x_km"] - a["x_km"]
    )

    incoming_y = (
        b["y_km"] - a["y_km"]
    )

    outgoing_x = (
        c["x_km"] - b["x_km"]
    )

    outgoing_y = (
        c["y_km"] - b["y_km"]
    )

    cross = (
        incoming_x * outgoing_y
        - incoming_y * outgoing_x
    )

    dot = (
        incoming_x * outgoing_x
        + incoming_y * outgoing_y
    )

    angle = math.degrees(
        math.atan2(cross, dot)
    )

    if abs(angle) <= 15:

        return "straight"

    if abs(angle) >= 165:

        return "uturn"

    if angle > 0:

        return "left"

    return "right"


def get_turn_delay(
    graph,
    previous,
    current,
    following,
    penalties
):
    if previous is None:

        return 0.0

    turn = classify_turn(
        graph,
        previous,
        current,
        following
    )

    return penalties[
        turn
    ]


def turn_aware_path(
    graph,
    source,
    target,
    weight=time_cost,
    turn_penalties=None,
    turn_weight=1.0
):
    validate_endpoints(
        graph,
        source,
        target
    )

    if (
        not math.isfinite(turn_weight)
        or turn_weight < 0
    ):

        raise ValueError(
            "Turn weight must be "
            "finite and nonnegative"
        )

    penalties = normalize_turn_penalties(
        turn_penalties
    )

    validated_weight = prepare_weight(
        graph,
        weight
    )

    start_state = (
        None,
        source
    )

    distances = {
        start_state: 0.0
    }

    parents = {
        start_state: None
    }

    sequence = count()

    queue = [
        (
            0.0,
            next(sequence),
            start_state
        )
    ]

    # CUSTOM DIJKSTRA SEARCH

    while queue:

        current_cost, _, state = (
            heapq.heappop(queue)
        )

        if current_cost > distances[state]:

            continue

        previous, current = state

        # DESTINATION REACHED

        if current == target:

            path = []

            while state is not None:

                path.append(
                    state[1]
                )

                state = parents[
                    state
                ]

            return list(
                reversed(path)
            )

        # EXPLORE NEIGHBOURING ROADS

        for following in graph.successors(
            current
        ):

            attributes = graph.edges[
                current,
                following
            ]

            road_cost = validated_weight(
                current,
                following,
                attributes
            )

            delay = get_turn_delay(
                graph,
                previous,
                current,
                following,
                penalties
            )

            new_cost = (
                current_cost
                + road_cost
                + turn_weight * delay
            )

            new_state = (
                current,
                following
            )

            if new_cost < distances.get(
                new_state,
                math.inf
            ):

                distances[
                    new_state
                ] = new_cost

                parents[
                    new_state
                ] = state

                heapq.heappush(
                    queue,
                    (
                        new_cost,
                        next(sequence),
                        new_state
                    )
                )

    raise nx.NetworkXNoPath(
        f"No path between {source} and {target}"
    )


def turn_details(
    graph,
    path,
    penalties
):
    details = []

    for previous, current, following in zip(
        path,
        path[1:],
        path[2:]
    ):

        turn = classify_turn(
            graph,
            previous,
            current,
            following
        )

        details.append({
            "intersection": current,

            "turn_type": turn,

            "penalty_min": penalties[
                turn
            ]
        })

    return details


def turn_aware_route(
    graph,
    source,
    target,
    objective="fastest",
    weights=None,
    turn_penalties=None
):
    normalized_weights = None

    if objective == "weighted":

        normalized_weights = (
            normalize_weights(weights)
        )

        weight = weighted_cost_function(
            normalized_weights
        )

        turn_weight = (
            normalized_weights["time"]
            / COST_SCALES["time"]
        )

    else:

        weight = get_weight_function(
            objective
        )

        turn_weight = (
            1.0

            if objective == "fastest"

            else 0.0
        )

    penalties = normalize_turn_penalties(
        turn_penalties
    )

    path = turn_aware_path(
        graph,

        source,

        target,

        weight=weight,

        turn_penalties=penalties,

        turn_weight=turn_weight
    )

    details = turn_details(
        graph,
        path,
        penalties
    )

    total_delay = sum(
        turn["penalty_min"]

        for turn in details
    )

    metrics = path_metrics(
        graph,
        path
    )

    metrics["road_time_min"] = metrics[
        "time_min"
    ]

    metrics["turn_delay_min"] = (
        total_delay
    )

    metrics["time_min"] += (
        total_delay
    )

    result = {
        "source": source,

        "target": target,

        "algorithm": "turn_aware",

        "objective": objective,

        "path": path,

        "coordinates": path_coordinates(
            graph,
            path
        ),

        "cost": (
            path_cost(
                graph,
                path,
                weight
            )
            + turn_weight * total_delay
        ),

        "metrics": metrics,

        "turns": details,

        "turn_penalties": penalties
    }

    if normalized_weights is not None:

        result["weights"] = (
            normalized_weights
        )

        result["cost_scales"] = dict(
            COST_SCALES
        )

    return result