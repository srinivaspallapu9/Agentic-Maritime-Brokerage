import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.agents.route_agent.loader import RouteDatasetLoader
from app.agents.route_agent.agent import RouteOptimizationAgent
from app.agents.route_agent.schemas import RouteOptimizationRequest, OptimizationPriority
from app.agents.route_agent.matcher import normalize_port_name

# Test 1: Loader loads active dataset from DB
loader = RouteDatasetLoader.get_instance()
df = loader.load_active_dataset(force_reload=True)
print(f"Loader loaded: {len(df)} routes, version: {loader.get_version()}, dataset_id: {loader.get_dataset_id()}")

# Test 2: Coordinate normalization
print("Coord test 1 (Chennai):", normalize_port_name("13.08, 80.27"))
print("Coord test 2 (Singapore):", normalize_port_name("1.29, 103.82"))
print("Coord test 3 (DMS):", normalize_port_name("13°05'N, 80°17'E"))
print("Coord test 4 (Rotterdam):", normalize_port_name("51.92, 4.48"))
print("UNLOCODE test:", normalize_port_name("INMAA"), "->", normalize_port_name("SGSIN"))

# Test 3: Chennai -> Singapore corridor evaluation
req = RouteOptimizationRequest(
    origin="Chennai",
    destination="Singapore",
    container_quantity=1,
    priority=OptimizationPriority.BALANCED,
)
res = RouteOptimizationAgent.optimize_route(req)
print(f"\nCORRIDOR RESULT: {res.origin} -> {res.destination}")
print(f"Total candidates found: {res.total_candidates_found}")
print(f"Cheapest: {res.cheapest_route.route_id} (${res.cheapest_route.base_freight_usd})")
print(f"Fastest: {res.fastest_route.route_id} ({res.fastest_route.transit_days} days)")
print(f"Balanced: {res.balanced_route.route_id} (Score: {res.balanced_route.balanced_score})")
for alt in res.alternatives:
    print(f"  Candidate {alt.route_id}: cost=${alt.base_freight_usd}, transit={alt.transit_days}d, trans={alt.transshipments}, dist={alt.distance_nm}nm, score={alt.score}")

# Test 4: Coordinate-based request evaluation
req_coords = RouteOptimizationRequest(
    origin="13.08, 80.27",
    destination="1.29, 103.82",
    container_quantity=2,
    priority=OptimizationPriority.BALANCED,
)
res_coords = RouteOptimizationAgent.optimize_route(req_coords)
print(f"\nCOORDINATE REQUEST RESULT: {res_coords.origin} -> {res_coords.destination}")
print(f"Selected: {res_coords.selected_route.route_id}, total for 2 TEU: ${res_coords.selected_route.estimated_total_usd}")

# Test 5: Check reverse direction (Singapore -> Chennai) in active dataset
req_rev = RouteOptimizationRequest(
    origin="Singapore",
    destination="Chennai",
    container_quantity=1,
    priority=OptimizationPriority.BALANCED,
)
try:
    res_rev = RouteOptimizationAgent.optimize_route(req_rev)
    print(f"\nREVERSE CORRIDOR (Singapore -> Chennai): Found {res_rev.total_candidates_found} routes")
    for alt in res_rev.alternatives:
        print(f"  {alt.route_id}: ${alt.base_freight_usd}, {alt.transit_days} days")
except Exception as e:
    print(f"\nREVERSE CORRIDOR (Singapore -> Chennai): {e}")
