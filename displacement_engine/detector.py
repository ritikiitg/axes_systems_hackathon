"""Overlap Detector with R-Tree Sptaial Indexing - O(n log n) performance."""

from typing import List, Tuple, Optional, Set
from shapely.geometry.base import BaseGeometry
from shapely.geometry import LineString
from shapely import STRtree
import numpy as np
from .models import MapFeature, Conflict


class OverlapDetector:
    
    def __init__(self, min_clearance: float = 2.0):
        self.min_clearance = min_clearance
    
    def detect_all(self, features: List[MapFeature]) -> List[Conflict]:
        
        if len(features) < 2:
            return []
        
        buffered = [f.get_buffered() for f in features]
        tree = STRtree(buffered)
        processed: Set[Tuple[str, str]] = set()
        conflicts = []
        
        for i, f in enumerate(features):
            for j in tree.query(buffered[i]):
                if i >= j:
                    continue
                pair = (min(f.id, features[j].id), max(f.id, features[j].id))
                if pair in processed:
                    continue
                processed.add(pair)
                
                conflict = self._check_overlap(f, features[j], buffered[j])
                if conflict:
                    conflicts.append(conflict)
        
        return sorted(conflicts, key=lambda c: c.severity, reverse=True)
    
    def _check_overlap(self, a: MapFeature, b: MapFeature, buf_b: BaseGeometry) -> Optional[Conflict]:
        
        buf_a = a.get_buffered()
        if not buf_a.intersects(buf_b):
            return None
        
        inter = buf_a.intersection(buf_b)
        if inter.is_empty:
            return None
        
        required = (a.display_width + b.display_width) / 2 + self.min_clearance
        actual = a.geometry.distance(b.geometry)
        overlap = max(0, required - actual)
        
        if overlap <= 0:
            return None
        
        anchor, mover = (a, b) if a.priority <= b.priority else (b, a)
        vec = self._calc_vector(anchor.geometry, mover.geometry, overlap)
        
        return Conflict(anchor, mover, overlap, inter.area, vec)
    
    def _calc_vector(self, anchor: BaseGeometry, mover: BaseGeometry, dist: float) -> Tuple[float, float]:
        
        if isinstance(anchor, LineString):
            ap = anchor.interpolate(anchor.project(mover.centroid))
        else:
            ap = anchor.centroid
        
        dx = mover.centroid.x - ap.x
        dy = mover.centroid.y - ap.y
        length = np.sqrt(dx**2 + dy**2)
        
        if length < 1e-10:
            if isinstance(anchor, LineString) and len(anchor.coords) >= 2:
                c = list(anchor.coords)
                dx, dy = -(c[1][1] - c[0][1]), c[1][0] - c[0][0]
                length = np.sqrt(dx**2 + dy**2) or 1.0
            else:
                dx, dy, length = 1.0, 0.0, 1.0
        
        return (dx * dist / length, dy * dist / length)
    
    def count_conflicts(self, features: List[MapFeature]) -> int:
        return len(self.detect_all(features))
