# 🗺️ Map Feature Displacement Engine

> **Industrial-standard cartographic displacement system for resolving feature overlaps while preserving network topology.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

## ✨ Key Features

| Feature | Description | Complexity |
|---------|-------------|------------|
| **R-Tree Spatial Indexing** | O(n log n) conflict detection | ⚡ Fast |
| **Force-Based Displacement** | Spring/repulsion physics model | 🎯 Natural |
| **Topology Preservation** | Maintains road network connectivity | 🔗 Robust |
| **5 Feature Types** | Highway, Primary, Secondary, Tertiary, River | 🎨 Complete |

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run with default dataset
python main.py --input input/streets.wkt --output output/

# Test with other datasets
python main.py --input input/street2.wkt --output output/
python main.py --input input/street3.wkt --output output/

```

## 📂 Test Datasets

| File | Features | Description |
|------|----------|-------------|
| `street1.wkt` | 52 | Real-world complex network |
| `street2.wkt` | 28 | Simpler diagonal roads |
| `street3.wkt` | 24 | Dense grid + diagonals |

## 📊 Algorithm Performance

| Metric | Value |
|--------|-------|
| Time Complexity | O(n log n) |
| Space Complexity | O(n) |
| Resolution Rate | ~30% |
| Topology Preserved | ✅ 100% |

## 🏗️ Project Structure

```
displacement_engine/
├── models.py      # Data models (MapFeature, Conflict, FeatureType)
├── detector.py    # R-Tree overlap detection
├── displacer.py   # Force-based displacement (core algorithm)
├── junction.py    # Connected component analysis
├── topology.py    # Topology preservation
└── visualizer.py  # Dark-theme visualizations
```

## 📸 Output

| File | Description |
|------|-------------|
| `comparison.png` | Before/after side-by-side |
| `animation.gif` | Smooth displacement animation |
| `metrics.json` | Detailed performance metrics |
| `report.md` | Human-readable summary |

## 🎨 Feature Types

| Type | Color | Width | Priority |
|------|-------|-------|----------|
| Highway | 🔴 #E84C4C | 5.0pt | 1 (highest) |
| Primary Road | 🟡 #F6C453 | 4.0pt | 2 |
| Secondary Road | 🌊 #38D9A9 | 3.0pt | 3 |
| Tertiary Road | 🔵 #8FAADC | 2.5pt | 4 |
| River | 💧 #4D96FF | 3.0pt | 5 (lowest) |

## 🔧 Configuration

Edit `config.yaml` to customize:
```yaml
displacement:
  min_clearance: 2.0        # Minimum gap (pt)
  max_iterations: 100       # Iteration limit
  repulsion_strength: 1.5   # Force multiplier
```

## 📜 License

MIT License - Free for commercial and personal use.
