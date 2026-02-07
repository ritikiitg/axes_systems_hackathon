"""Topology Preservation - Maintains road network connectivity during displacement."""

from typing import List, Dict, Set, Tuple
import networkx as nx
from shapely.geometry import LineString, Point
from .models import MapFeature


class TopologyPreserver:

    
    def __init__(self, endpoint_tolerance: float = 1.0):
        self.endpoint_tolerance = endpoint_tolerance
    
    def build_graph(self, features: List[MapFeature]) -> nx.Graph:

        graph = nx.Graph()
        endpoints: Dict[Tuple[int, int], str] = {}
        
        for f in features:
            if not isinstance(f.geometry, LineString):
                continue
            graph.add_node(f.id)
            coords = list(f.geometry.coords)
            
            for pt in [coords[0], coords[-1]]:
                key = self._round_point(pt)
                if key in endpoints:
                    graph.add_edge(endpoints[key], f.id)
                endpoints[key] = f.id
        
        return graph
    
    def _round_point(self, point: Tuple[float, float]) -> Tuple[int, int]:
        return (int(point[0] / self.endpoint_tolerance), 
                int(point[1] / self.endpoint_tolerance))
    
    def propagate_displacement(
        self, source_id: str, displacement: Tuple[float, float],
        graph: nx.Graph, decay: float = 0.7, max_depth: int = 3
    ) -> Dict[str, Tuple[float, float]]:
        
        result = {source_id: displacement}
        visited = {source_id}
        queue = [(source_id, displacement, 0)]
        
        while queue:
            node, disp, depth = queue.pop(0)
            if depth >= max_depth:
                continue
            
            factor = decay if depth > 0 else 1.0
            new_disp = (disp[0] * factor, disp[1] * factor)
            
            for neighbor in graph.neighbors(node):
                if neighbor not in visited:
                    visited.add(neighbor)
                    result[neighbor] = new_disp
                    queue.append((neighbor, new_disp, depth + 1))
        
        return result
    
    def validate_topology(
        self, original: List[MapFeature], displaced: List[MapFeature], tolerance: float = None
    ) -> bool:
        """Check if connectivity is preserved (component count unchanged)."""
        tol = tolerance or self.endpoint_tolerance
        orig_graph = self.build_graph(original)
        disp_graph = self.build_graph(displaced)
        return nx.number_connected_components(orig_graph) == nx.number_connected_components(disp_graph)
    
    def get_junctions(self, features: List[MapFeature]) -> List[Point]:
        """Find junction points where multiple features meet."""
        endpoint_count: Dict[Tuple[int, int], List[Tuple[float, float]]] = {}
        
        for f in features:
            if isinstance(f.geometry, LineString):
                coords = list(f.geometry.coords)
                for pt in [coords[0], coords[-1]]:
                    key = self._round_point(pt)
                    if key not in endpoint_count:
                        endpoint_count[key] = []
                    endpoint_count[key].append(pt)
        
        junctions = []
        for key, pts in endpoint_count.items():
            if len(pts) > 1:
                avg_x = sum(p[0] for p in pts) / len(pts)
                avg_y = sum(p[1] for p in pts) / len(pts)
                junctions.append(Point(avg_x, avg_y))
        
        return junctions
