import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "./App.css";

const API = "http://127.0.0.1:8000";

const OBJECTIVES = {
  fastest: "Fastest route",
  shortest: "Shortest route",
  cheapest: "Lowest toll",
  eco: "Eco-friendly route",
  weighted: "Weighted objective",
};

async function apiRequest(endpoint, options = {}) {
  const response = await fetch(`${API}${endpoint}`, options);
  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail)
    );
  }

  return data;
}

function RoadMap({ network, route, source, target }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    const map = L.map(containerRef.current, {
      crs: L.CRS.Simple,
      minZoom: 0,
      maxZoom: 9,
      zoomSnap: 0.25,
    }).setView([2, 2], 6);

    mapRef.current = map;
    layerRef.current = L.layerGroup().addTo(map);

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!network || !mapRef.current || !layerRef.current) {
      return;
    }

    const map = mapRef.current;
    const layers = layerRef.current;

    layers.clearLayers();

    const nodes = Object.fromEntries(
      network.nodes.map((node) => [
        node.node_id,
        node.coordinates,
      ])
    );

    const roads = new Map();

    network.edges.forEach((edge) => {
      const key = [edge.source, edge.target]
        .sort()
        .join("|");

      if (!roads.has(key)) {
        roads.set(key, []);
      }

      roads.get(key).push(edge);
    });

    roads.forEach((edges) => {
      const edge = edges[0];
      const oneWay = edges.length === 1;
      const tollRoad = edge.toll_inr > 0;

      const color = tollRoad
        ? "#f59e0b"
        : oneWay
        ? "#8b5cf6"
        : "#94a3b8";

      L.polyline(
        [nodes[edge.source], nodes[edge.target]],
        {
          color,
          weight: tollRoad ? 7 : 4,
          opacity: 0.85,
          dashArray: oneWay ? "8 6" : undefined,
        }
      )
        .bindTooltip(
          `${edges.map((e) => e.edge_id).join(" / ")}`
          + ` | ${edge.road_type}`
          + (oneWay
            ? ` | One-way: ${edge.source} to ${edge.target}`
            : "")
        )
        .addTo(layers);
    });

    if (route) {
      network.edges.forEach((edge) => {
        if (route.traffic?.[edge.edge_id] > 1) {
          L.polyline(
            [nodes[edge.source], nodes[edge.target]],
            {
              color: "#f97316",
              weight: 8,
              dashArray: "5 8",
              opacity: 0.9,
            }
          )
            .bindTooltip(`Traffic: ${edge.edge_id}`)
            .addTo(layers);
        }

        if (route.closures?.includes(edge.edge_id)) {
          L.polyline(
            [nodes[edge.source], nodes[edge.target]],
            {
              color: "#dc2626",
              weight: 8,
              dashArray: "8 8",
            }
          )
            .bindTooltip(
              `Closed direction: ${edge.source} to ${edge.target}`
            )
            .addTo(layers);
        }
      });

      if (route.coordinates.length > 1) {
        L.polyline(route.coordinates, {
          color: "#ffffff",
          weight: 12,
          interactive: false,
        }).addTo(layers);

        L.polyline(route.coordinates, {
          color: "#2563eb",
          weight: 7,
          opacity: 1,
          interactive: false,
        }).addTo(layers);
      }
    }

    network.nodes.forEach((node) => {
      const isSource = node.node_id === source;
      const isTarget = node.node_id === target;

      const color = isSource
        ? "#16a34a"
        : isTarget
        ? "#dc2626"
        : "#334155";

      L.circleMarker(node.coordinates, {
        radius: isSource || isTarget ? 9 : 5,
        color: "#ffffff",
        weight: 2,
        fillColor: color,
        fillOpacity: 1,
      })
        .bindTooltip(node.node_id, {
          permanent: true,
          direction: "top",
          offset: [0, -7],
          className: "node-label",
        })
        .addTo(layers);
    });

    map.fitBounds(
      network.nodes.map((node) => node.coordinates),
      {
        padding: [45, 45],
        maxZoom: 7,
      }
    );
  }, [network, route, source, target]);

  return <div className="road-map" ref={containerRef} />;
}

function Metric({ label, value, unit }) {
  return (
    <div className="metric-card">
      <span>{label}</span>

      <strong>
        {value ?? "—"}
        {value != null && <small> {unit}</small>}
      </strong>
    </div>
  );
}

function App() {
  const [network, setNetwork] = useState(null);
  const [route, setRoute] = useState(null);

  const [source, setSource] = useState("N1_0");
  const [target, setTarget] = useState("N1_4");
  const [objective, setObjective] = useState("fastest");
  const [algorithm, setAlgorithm] = useState("dijkstra");

  const [trafficEdge, setTrafficEdge] = useState("");
  const [trafficMultiplier, setTrafficMultiplier] = useState(2);
  const [closureEdge, setClosureEdge] = useState("");
  const [turnAware, setTurnAware] = useState(false);

  const [weights, setWeights] = useState({
    time: 50,
    distance: 25,
    toll: 15,
    eco: 10,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    apiRequest("/network", {
      signal: controller.signal,
    })
      .then(setNetwork)
      .catch((err) => {
        if (err.name !== "AbortError") {
          setError(
            "Unable to connect to the backend. "
            + "Make sure FastAPI is running on port 8000."
          );
        }
      });

    return () => controller.abort();
  }, []);

  function change(setter) {
    return (event) => {
      setter(event.target.value);
      setRoute(null);
      setError("");
    };
  }

  async function calculateRoute(event) {
    event.preventDefault();

    setLoading(true);
    setError("");
    setRoute(null);

    const request = {
      source,
      target,
      objective,
      algorithm: turnAware ? "turn_aware" : algorithm,

      weights: objective === "weighted"
        ? weights
        : null,

      traffic: trafficEdge
        ? {
            [trafficEdge]: Number(trafficMultiplier),
          }
        : {},

      closures: closureEdge ? [closureEdge] : [],

      turn_penalties: turnAware ? {} : null,
    };

    try {
      const result = await apiRequest("/route", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(request),
      });

      setRoute(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function resetControls() {
    setSource("N1_0");
    setTarget("N1_4");
    setObjective("fastest");
    setAlgorithm("dijkstra");
    setTrafficEdge("");
    setTrafficMultiplier(2);
    setClosureEdge("");
    setTurnAware(false);

    setWeights({
      time: 50,
      distance: 25,
      toll: 15,
      eco: 10,
    });

    setRoute(null);
    setError("");
  }

  const metrics = route?.metrics;

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Intelligent Route Planner</h1>
          <p>Graph-based route optimization</p>
        </div>

        <div
          className={`connection ${network ? "online" : "offline"}`}
        >
          <span className="status-dot" />
          {network ? "API Connected" : "API Unavailable"}
        </div>
      </header>

      <main className="dashboard">
        <aside className="control-panel">
          <h2>Plan your route</h2>

          <form onSubmit={calculateRoute}>
            <fieldset disabled={loading || !network}>
              <label>Starting intersection</label>
              <select
                value={source}
                onChange={change(setSource)}
              >
                {network?.nodes.map((node) => (
                  <option key={node.node_id}>
                    {node.node_id}
                  </option>
                ))}
              </select>

              <label>Destination</label>
              <select
                value={target}
                onChange={change(setTarget)}
              >
                {network?.nodes.map((node) => (
                  <option key={node.node_id}>
                    {node.node_id}
                  </option>
                ))}
              </select>

              <label>Routing objective</label>
              <select
                value={objective}
                onChange={change(setObjective)}
              >
                {Object.entries(OBJECTIVES).map(
                  ([value, text]) => (
                    <option key={value} value={value}>
                      {text}
                    </option>
                  )
                )}
              </select>

              <label>Graph algorithm</label>
              <select
                value={algorithm}
                onChange={change(setAlgorithm)}
                disabled={turnAware}
              >
                <option value="dijkstra">
                  Dijkstra
                </option>
                <option value="astar">
                  A* Search
                </option>
              </select>

              {objective === "weighted" && (
                <div className="weight-controls">
                  <h3>Relative weights</h3>

                  {Object.entries(weights).map(
                    ([name, value]) => (
                      <div key={name}>
                        <label className="weight-label">
                          {name}
                          <span>{value}</span>
                        </label>

                        <input
                          type="range"
                          min="0"
                          max="100"
                          value={value}
                          onChange={(event) => {
                            setWeights({
                              ...weights,
                              [name]: Number(
                                event.target.value
                              ),
                            });

                            setRoute(null);
                          }}
                        />
                      </div>
                    )
                  )}
                </div>
              )}

              <div className="section-divider" />

              <h3>Road conditions</h3>

              <label>Traffic-affected road</label>
              <select
                value={trafficEdge}
                onChange={change(setTrafficEdge)}
              >
                <option value="">No additional traffic</option>

                {network?.edges.map((edge) => (
                  <option
                    key={edge.edge_id}
                    value={edge.edge_id}
                  >
                    {edge.edge_id}: {edge.source} → {edge.target}
                  </option>
                ))}
              </select>

              {trafficEdge && (
                <>
                  <label>Travel-time multiplier</label>

                  <input
                    type="number"
                    min="1"
                    max="20"
                    step="0.5"
                    required
                    value={trafficMultiplier}
                    onChange={change(setTrafficMultiplier)}
                  />
                </>
              )}

              <label>Road closure</label>
              <select
                value={closureEdge}
                onChange={change(setClosureEdge)}
              >
                <option value="">No road closures</option>

                {network?.edges.map((edge) => (
                  <option
                    key={edge.edge_id}
                    value={edge.edge_id}
                  >
                    {edge.edge_id}: {edge.source} → {edge.target}
                  </option>
                ))}
              </select>

              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={turnAware}
                  onChange={(event) => {
                    setTurnAware(event.target.checked);
                    setRoute(null);
                  }}
                />

                Enable turn penalties
              </label>

              <button
                className="primary-button"
                type="submit"
              >
                {loading
                  ? "Calculating..."
                  : "Calculate route"}
              </button>

              <button
                className="secondary-button"
                type="button"
                onClick={resetControls}
              >
                Reset preferences
              </button>
            </fieldset>
          </form>

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}
        </aside>

        <section className="results-panel">
          <div className="metrics-grid">
            <Metric
              label="Distance"
              value={metrics?.distance_km.toFixed(2)}
              unit="km"
            />

            <Metric
              label="Travel time"
              value={metrics?.time_min.toFixed(2)}
              unit="min"
            />

            <Metric
              label="Toll cost"
              value={metrics?.toll_inr.toFixed(2)}
              unit="INR"
            />

            <Metric
              label="Eco score"
              value={metrics?.eco_cost.toFixed(2)}
              unit="units"
            />
          </div>

          <section className="map-panel">
            <div className="map-heading">
              <div>
                <h2>Road network</h2>
                <p>
                  {network?.nodes.length ?? 0} intersections
                  {" · "}
                  {network?.edges.length ?? 0} directed roads
                </p>
              </div>
            </div>

            <RoadMap
              network={network}
              route={route}
              source={source}
              target={target}
            />

            <div className="legend">
              <span><i className="local" /> Local road</span>
              <span><i className="toll" /> Toll avenue</span>
              <span><i className="one-way" /> One-way</span>
              <span><i className="selected" /> Selected route</span>
              <span><i className="traffic" /> Traffic</span>
              <span><i className="closed" /> Closure</span>
              <span><i className="start" /> Start</span>
              <span><i className="destination" /> Destination</span>
            </div>
          </section>

          <section className="route-details">
            <h2>Route details</h2>

            {route ? (
              <>
                <div className="route-summary">
                  <span>
                    Objective: <b>{OBJECTIVES[route.objective]}</b>
                  </span>

                  <span>
                    Algorithm: <b>{route.algorithm}</b>
                  </span>

                  <span>
                    Roads: <b>{metrics.edge_count}</b>
                  </span>

                  <span>
                    Turn delay:{" "}
                    <b>
                      {metrics.turn_delay_min.toFixed(2)} min
                    </b>
                  </span>
                </div>

                <div className="path">
                  {route.path.map((node, index) => (
                    <span
                      className="path-step"
                      key={`${node}-${index}`}
                    >
                      <span className="path-node">{node}</span>

                      {index < route.path.length - 1 && (
                        <span className="arrow">→</span>
                      )}
                    </span>
                  ))}
                </div>
              </>
            ) : (
              <p className="empty-message">
                Select your preferences and calculate a route
                to view the path.
              </p>
            )}
          </section>

          <footer>
            Synthetic road network · Graph algorithms project
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;