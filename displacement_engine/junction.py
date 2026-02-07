"""Junction-Aware Displacement - Preserves network topology by moving connected roads together."""

from typing import List, Dict, Set, Tuple
from dataclasses import dataclass, field
import networkx as nx
from shapely.geometry import LineString
from shapely import affinity
from .models import MapFeature


@dataclass
class Junction:
    """A junction where multiple roads meet."""
    id: str
    position: Tuple[float, float]
    feature_ids: Set[str] = field(default_factory=set)


class JunctionManager:
    
    def __init__(self, tolerance: float = 1.0):
        self.tolerance = tolerance
        self.junctions: Dict[str, Junction] = {}
        self.feature_endpoints: Dict[str, Dict[str, str]] = {}
        self._grid: Dict[Tuple[int, int], str] = {}
        self.graph: nx.Graph = nx.Graph()
    
    def _grid_key(self, point: Tuple[float, float]) -> Tuple[int, int]:
        return (int(point[0] / self.tolerance), int(point[1] / self.tolerance))
    
    def build_from_features(self, features: List[MapFeature]) -> None:

        self.junctions.clear()
        self._grid.clear()
        self.graph.clear()
        junction_id = 0
        
        for f in features:
            if not isinstance(f.geometry, LineString) or len(f.geometry.coords) < 2:
                continue
            
            self.graph.add_node(f.id)
            self.feature_endpoints[f.id] = {}
            coords = list(f.geometry.coords)
            
            for etype, pt in [('start', coords[0]), ('end', coords[-1])]:
                key = self._grid_key(pt)
                if key in self._grid:
                    jid = self._grid[key]
                    self.junctions[jid].feature_ids.add(f.id)
                else:
                    jid = f"j_{junction_id}"
                    junction_id += 1
                    self.junctions[jid] = Junction(jid, pt, {f.id})
                    self._grid[key] = jid
                self.feature_endpoints[f.id][etype] = jid
        
        # Build edges from shared junctions
        for j in self.junctions.values():
            fids = list(j.feature_ids)
            for i in range(len(fids)):
                for k in range(i + 1, len(fids)):
                    self.graph.add_edge(fids[i], fids[k])
    
    def get_connected_component(self, feature_id: str) -> Set[str]:

        if feature_id not in self.graph:
            return {feature_id}
        for comp in nx.connected_components(self.graph):
            if feature_id in comp:
                return comp
        return {feature_id}


def apply_junction_aware_displacement(
    feature: MapFeature, dx: float, dy: float,
    junction_manager: JunctionManager, feature_map: Dict[str, MapFeature]
) -> Set[str]:
    """Move feature and its entire connected component together."""
    component = junction_manager.get_connected_component(feature.id)
    
    for fid in component:
        if fid in feature_map:
            f = feature_map[fid]
            f.geometry = affinity.translate(f.geometry, xoff=dx, yoff=dy)
            f.clear_buffer_cache()
    
    return component
