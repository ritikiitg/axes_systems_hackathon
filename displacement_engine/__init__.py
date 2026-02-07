"""
Map Displacement Engine
=======================
A high-performance cartographic feature displacement system.

Features:
- O(n log n) overlap detection using R-Tree spatial indexing
- Force-based displacement with topology preservation
- Memory-efficient NumPy-based geometry operations
- Color-coded feature visualization
"""

from .models import MapFeature, Conflict, DisplacementResult, FeatureType
from .detector import OverlapDetector
from .displacer import DisplacementEngine
from .topology import TopologyPreserver
from .visualizer import MapVisualizer
from .junction import JunctionManager

__version__ = "1.0.0"
__all__ = [
    "MapFeature",
    "Conflict", 
    "DisplacementResult",
    "FeatureType",
    "OverlapDetector",
    "DisplacementEngine",
    "TopologyPreserver",
    "MapVisualizer",
    "JunctionManager",
]
