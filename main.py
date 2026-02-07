"""Map Displaecment Engine - Entry Point"""

import argparse, json, sys, random, re
from pathlib import Path
from typing import List, Dict, Any
import yaml
from shapely import wkt
from shapely.geometry import LineString

random.seed(42)

from displacement_engine import MapFeature, OverlapDetector, DisplacementEngine, MapVisualizer, DisplacementResult, FeatureType


def load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with open(path) as f:
        return yaml.safe_load(f)


def load_wkt_features(path: Path, config: Dict[str, Any]) -> List[MapFeature]:
    """Load features from WKT file with random weighted type assignment."""
    with open(path) as f:
        content = f.read()
    
    geometries = []
    for match in re.findall(r'LINESTRING\s*\([^)]+\)', content, re.IGNORECASE):
        try:
            geometries.append(wkt.loads(match))
        except:
            pass
    
    features = []
    for i, geom in enumerate(geometries):
        if isinstance(geom, LineString):
            ft = FeatureType.random_weighted()
            features.append(MapFeature(f"feature_{i}", geom, ft.type_name, ft.priority, ft.width))
    return features


def save_metrics(result: DisplacementResult, path: Path):
    m = result.to_dict()
    m['conflict_details'] = {
        'before': [{'features': [c.feature_a.id, c.feature_b.id], 'overlap': round(c.overlap_distance, 2)} for c in result.conflicts_before[:10]],
        'after': [{'features': [c.feature_a.id, c.feature_b.id]} for c in result.conflicts_after[:10]]
    }
    if result.displacement_vectors:
        mags = [(dx**2 + dy**2)**0.5 for dx, dy in result.displacement_vectors.values()]
        m['displacement_summary'] = {'min': round(min(mags), 2), 'max': round(max(mags), 2), 'mean': round(sum(mags)/len(mags), 2)}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        json.dump(m, f, indent=2)


def save_report(result: DisplacementResult, path: Path):
    m = result.to_dict()
    report = f"""# Map Displacement Report

| Metric | Value |
|--------|-------|
| Conflicts Before | {m['conflicts_before']} |
| Conflicts After | {m['conflicts_after']} |
| Resolution Rate | **{m['resolution_rate']}** |
| Features Displaced | {m['features_displaced']} |
| Avg Displacement | {m['avg_displacement']} |
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        f.write(report)


def main():
    parser = argparse.ArgumentParser(description='Map Feature Displacement Engine')
    parser.add_argument('--input', '-i', type=Path, default=Path('input/street1.wkt'))
    parser.add_argument('--config', '-c', type=Path, default=Path('config.yaml'))
    parser.add_argument('--output', '-o', type=Path, default=Path('output'))
    parser.add_argument('--no-animation', action='store_true')
    args = parser.parse_args()
    
    print("=" * 60)
    print("  MAP FEATURE DISPLACEMENT ENGINE")
    print("=" * 60 + "\n")
    
    print(f"[1/6] Loading configuration from {args.config}...")
    config = load_config(args.config)
    
    print(f"[2/6] Loading features from {args.input}...")
    features = load_wkt_features(args.input, config)
    print(f"       Loaded {len(features)} features")
    if not features:
        print("ERROR: No features loaded.")
        sys.exit(1)
    
    print("[3/6] Detecting overlaps...")
    dc = config.get('displacement', {})
    detector = OverlapDetector(dc.get('min_clearance', 2.0))
    print(f"       Found {len(detector.detect_all(features))} conflicts")
    
    print("[4/6] Running displacement algorithm...")
    engine = DisplacementEngine(
        min_clearance=dc.get('min_clearance', 2.0),
        max_iterations=dc.get('max_iterations', 50),
        max_displacement=dc.get('max_displacement', 15.0)
    )
    result = engine.displace(features)
    print(f"       Resolved {result.conflicts_resolved}/{len(result.conflicts_before)} conflicts")
    print(f"       Resolution rate: {result.resolution_rate:.1f}%")
    
    from displacement_engine.topology import TopologyPreserver
    import networkx as nx
    tp = TopologyPreserver()
    orig_c = nx.number_connected_components(tp.build_graph(result.original_features))
    disp_c = nx.number_connected_components(tp.build_graph(result.displaced_features))
    print(f"       Network components: {orig_c} → {disp_c} (approximate preservation)")
    
    print("[5/6] Generating visualizations...")
    viz = MapVisualizer(config)
    viz.create_comparison(result, args.output / 'comparison.png')
    print(f"       Saved: {args.output / 'comparison.png'}")
    
    if not args.no_animation:
        print("       Creating animation (this may take a moment)...")
        viz.create_animation(result, args.output / 'animation.gif', frames=15, duration=150)
        print(f"       Saved: {args.output / 'animation.gif'}")
    
    print("[6/6] Saving metrics and report...")
    save_metrics(result, args.output / 'metrics.json')
    save_report(result, args.output / 'report.md')
    print(f"       Saved: {args.output / 'metrics.json'}")
    print(f"       Saved: {args.output / 'report.md'}")
    
    print(f"\n{'='*60}\n  DISPLACEMENT COMPLETE!\n{'='*60}\n")
    print(f"  📊 Conflicts: {len(result.conflicts_before)} → {len(result.conflicts_after)}")
    print(f"  ✅ Resolution Rate: {result.resolution_rate:.1f}%")
    print(f"  📁 Output Directory: {args.output}\n")


if __name__ == '__main__':
    main()
