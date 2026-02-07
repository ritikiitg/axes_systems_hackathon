"""
Data Models for Map Displacement Engine
========================================
Memory-eficient dataclasses for featrues, conflicts, and results.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict, Any
from enum import Enum
from shapely.geometry.base import BaseGeometry
import numpy as np
import random


class FeatureType(Enum):
    """Feature types with display properties: (color, width, priority)"""
    HIGHWAY = ("highway", "#E84C4C", 5.0, 1)         # Red, widest, highest priority
    PRIMARY_ROAD = ("primary_road", "#F6C453", 4.0, 2)    # Gold
    SECONDARY_ROAD = ("secondary_road", "#38D9A9", 3.0, 3) # Teal
    TERTIARY_ROAD = ("tertiary_road", "#8FAADC", 2.5, 4)   # Light blue
    RIVER = ("river", "#4D96FF", 3.0, 5)             # Blue, lowest priority
    
    @property
    def type_name(self) -> str:
        return self.value[0]
    
    @property
    def color(self) -> str:
        return self.value[1]
    
    @property
    def width(self) -> float:
        return self.value[2]
    
    @property
    def priority(self) -> int:
        return self.value[3]
    
    @classmethod
    def random_weighted(cls) -> 'FeatureType':
        """Get random feature type with weighted distribution."""
        weights = [
            (cls.HIGHWAY, 0.1),         # 10%
            (cls.PRIMARY_ROAD, 0.2),    # 20%
            (cls.SECONDARY_ROAD, 0.3),  # 30%
            (cls.TERTIARY_ROAD, 0.3),   # 30%
            (cls.RIVER, 0.1),           # 10%
        ]
        types, probs = zip(*weights)
        return random.choices(types, weights=probs, k=1)[0]


@dataclass
class MapFeature:
    """
    Represents a cartographic feature with display properties.
    
    Attributes:
        id: Unique identifier
        geometry: Shapely geometry (LineString, Polygon, Point)
        feature_type: Type name (highway, road, river, etc.)
        priority: Display priority (1 = highest, stays in place)
        display_width: Width in points when rendered
        properties: Additional metadata
    """
    id: str
    geometry: BaseGeometry
    feature_type: str
    priority: int
    display_width: float
    properties: Dict[str, Any] = field(default_factory=dict)
    
    # Cached buffered geometry for performance
    _buffered: Optional[BaseGeometry] = field(default=None, repr=False)
    
    def get_buffered(self) -> BaseGeometry:
        """Get buffered geometry (cached for performance)."""
        if self._buffered is None:
            self._buffered = self.geometry.buffer(self.display_width / 2)
        return self._buffered
    
    def clear_buffer_cache(self) -> None:
        """Clear cached buffer after geometry modification."""
        self._buffered = None
    
    def __hash__(self) -> int:
        return hash(self.id)
    
    def __eq__(self, other) -> bool:
        if isinstance(other, MapFeature):
            return self.id == other.id
        return False


@dataclass
class Conflict:
    """
    Represents an overlap conflict between two features.
    
    The higher-priority feature (feature_a) stays in place.
    The lower-priority feature (feature_b) will be displaced.
    """
    feature_a: MapFeature  # Higher priority (anchor)
    feature_b: MapFeature  # Lower priority (will move)
    overlap_distance: float  # How much they overlap
    overlap_area: float  # Area of intersection
    resolution_vector: Tuple[float, float]  # Direction and magnitude to move feature_b
    
    @property
    def severity(self) -> float:
        """Calculate conflict severity for prioritization."""
        priority_diff = abs(self.feature_b.priority - self.feature_a.priority)
        return self.overlap_area * (priority_diff + 1)
    
    def __repr__(self) -> str:
        return (f"Conflict({self.feature_a.id} vs {self.feature_b.id}, "
                f"overlap={self.overlap_distance:.2f}pt)")


@dataclass
class DisplacementResult:
    """
    Results from the displacement operation.
    """
    original_features: List[MapFeature]
    displaced_features: List[MapFeature]
    conflicts_before: List[Conflict]
    conflicts_after: List[Conflict]
    displacement_vectors: Dict[str, Tuple[float, float]]  # feature_id -> (dx, dy)
    iterations_used: int
    
    @property
    def conflicts_resolved(self) -> int:
        """Number of conflicts resolved."""
        return len(self.conflicts_before) - len(self.conflicts_after)
    
    @property
    def resolution_rate(self) -> float:
        """Percentage of conflicts resolved."""
        if len(self.conflicts_before) == 0:
            return 100.0
        return (self.conflicts_resolved / len(self.conflicts_before)) * 100
    
    @property
    def avg_displacement(self) -> float:
        """Average displacement distance."""
        if not self.displacement_vectors:
            return 0.0
        distances = [np.sqrt(dx**2 + dy**2) for dx, dy in self.displacement_vectors.values()]
        return np.mean(distances) if distances else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "conflicts_before": len(self.conflicts_before),
            "conflicts_after": len(self.conflicts_after),
            "conflicts_resolved": self.conflicts_resolved,
            "resolution_rate": f"{self.resolution_rate:.1f}%",
            "avg_displacement": f"{self.avg_displacement:.2f}pt",
            "features_displaced": len(self.displacement_vectors),
            "iterations_used": self.iterations_used,
        }
