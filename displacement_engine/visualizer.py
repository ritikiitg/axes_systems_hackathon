"""Map Visulaizer - Dark-theme with buffer visualization and progress bar."""

from typing import List, Dict, Tuple, Optional, Any
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgba
from shapely.geometry import LineString, Point
from PIL import Image
import io
from .models import MapFeature, Conflict, DisplacementResult, FeatureType

# Professional color palette
COLORS = {
    'background': '#16213e',
    'panel': '#1a1a2e',
    'text': '#e0e0e0',
    'grid': '#4a4a6a',
}

FEATURE_COLORS = {
    'highway': '#E84C4C',
    'primary_road': '#F6C453',
    'secondary_road': '#38D9A9',
    'tertiary_road': '#8FAADC',
    'river': '#4D96FF',
}


class MapVisualizer:
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        plt.style.use('dark_background')
    
    def _get_color(self, feature_type: str) -> str:
        return FEATURE_COLORS.get(feature_type, '#FFFFFF')
    
    def _plot_features(self, ax, features: List[MapFeature], show_buffers: bool = True):

        for f in sorted(features, key=lambda x: -x.priority):
            color = self._get_color(f.feature_type)
            coords = list(f.geometry.coords)
            
            # Draw buffer (semi-transparent fill)
            if show_buffers:
                buffered = f.geometry.buffer(f.display_width / 2, cap_style=2)
                if buffered.geom_type == 'Polygon':
                    x, y = buffered.exterior.xy
                    ax.fill(x, y, alpha=0.3, color=color)
            
            # Draw line
            xs, ys = zip(*coords)
            ax.plot(xs, ys, color=color, linewidth=f.display_width * 0.5,
                    solid_capstyle='round', alpha=0.9)
    
    def _style_axis(self, ax, title: str):

        ax.set_facecolor(COLORS['panel'])
        ax.set_title(title, fontsize=14, color='white', fontweight='bold')
        ax.tick_params(colors='white')
        for spine in ax.spines.values():
            spine.set_color(COLORS['text'])
        ax.set_aspect('equal')
    
    def _create_legend(self, ax):

        patches = []
        for ft in FeatureType:
            color = self._get_color(ft.type_name)
            label = f"{ft.type_name.replace('_', ' ').title()} (W:{ft.width}, P:{ft.priority})"
            patches.append(mpatches.Patch(color=color, label=label))
        ax.legend(handles=patches, loc='upper left', facecolor=COLORS['background'],
                  edgecolor=COLORS['text'], labelcolor='white', fontsize=8)
    
    def _get_bounds(self, features):
        if not features:
            return (0, 0, 100, 100)
        bounds = [f.geometry.bounds for f in features]
        return (min(b[0] for b in bounds), min(b[1] for b in bounds),
                max(b[2] for b in bounds), max(b[3] for b in bounds))
    
    def create_comparison(self, result: DisplacementResult, output_path: Path,
                          title: str = "Map Feature Displacement") -> None:

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(20, 10))
        fig.patch.set_facecolor(COLORS['background'])
        
        before_title = f"BEFORE: {len(result.conflicts_before)} Conflicts"
        after_title = f"AFTER: {len(result.conflicts_after)} Conflicts"
        
        self._plot_features(ax1, result.original_features)
        self._style_axis(ax1, before_title)
        self._create_legend(ax1)
        
        self._plot_features(ax2, result.displaced_features)
        self._style_axis(ax2, after_title)
        self._create_legend(ax2)
        
        # Metrics bar at bottom
        metrics_text = (f"Resolution: {result.resolution_rate:.1f}%  |  "
                       f"Moved: {len(result.displacement_vectors)}  |  "
                       f"Iterations: {result.iterations_used}")
        fig.text(0.5, 0.02, metrics_text, ha='center', fontsize=12, color='white', fontweight='bold')
        
        plt.tight_layout()
        plt.subplots_adjust(bottom=0.08)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=200, facecolor=COLORS['background'], edgecolor='none')
        plt.close(fig)
    
    def create_animation(self, result: DisplacementResult, output_path: Path,
                         frames: int = 15, duration: int = 150) -> None:

        from shapely import affinity
        images = []
        bounds = self._get_bounds(result.original_features + result.displaced_features)
        initial = len(result.conflicts_before)
        
        for i in range(frames + 1):
            t = i / frames
            fig, ax = plt.subplots(figsize=(14, 10))
            fig.patch.set_facecolor(COLORS['background'])
            ax.set_facecolor(COLORS['panel'])
            
            # Interpolate features
            interp_features = []
            for orig in result.original_features:
                if orig.id in result.displacement_vectors:
                    dx, dy = result.displacement_vectors[orig.id]
                    geom = affinity.translate(orig.geometry, dx*t, dy*t)
                    interp = MapFeature(orig.id, geom, orig.feature_type, orig.priority, orig.display_width)
                else:
                    interp = orig
                interp_features.append(interp)
            
            self._plot_features(ax, interp_features)
            
           
            current_conflicts = int(initial - (initial - len(result.conflicts_after)) * t)
            resolution = ((initial - current_conflicts) / initial * 100) if initial > 0 else 100
            
            if i == 0:
                title = f"Initial State - {initial} Conflicts"
            elif i == frames:
                title = f"Complete - {len(result.conflicts_after)} Conflicts ({result.resolution_rate:.1f}% resolved)"
            else:
                title = f"Step {i}/{frames} - {current_conflicts} Conflicts ({resolution:.1f}% resolved)"
            
            self._style_axis(ax, title)
            self._create_legend(ax)
            
            # Progress bar
            margin = 20
            ax.set_xlim(bounds[0]-margin, bounds[2]+margin)
            ax.set_ylim(bounds[1]-margin, bounds[3]+margin)
            
            xlim, ylim = ax.get_xlim(), ax.get_ylim()
            bar_w = (xlim[1] - xlim[0]) * 0.25
            bar_h = (ylim[1] - ylim[0]) * 0.02
            bar_x = xlim[0] + (xlim[1] - xlim[0]) * 0.05
            bar_y = ylim[0] + (ylim[1] - ylim[0]) * 0.05
            
            # Background bar
            ax.add_patch(plt.Rectangle((bar_x, bar_y), bar_w, bar_h,
                         facecolor=COLORS['grid'], edgecolor=COLORS['text'], linewidth=1))
            
            # Progress color (red to green)
            r = max(0, 1 - t)
            g = min(1, t)
            ax.add_patch(plt.Rectangle((bar_x, bar_y), bar_w * t, bar_h,
                         facecolor=(r, g, 0.3), edgecolor='none'))
            
            # Progerss text
            text = "Start" if i == 0 else ("Complete!" if i == frames else f"Step {i}/{frames}")
            ax.text(bar_x + bar_w/2, bar_y + bar_h*2, text,
                    fontsize=10, color='white', ha='center', fontweight='bold')
            
            plt.tight_layout()
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=150, facecolor=COLORS['background'], edgecolor='none')
            buf.seek(0)
            images.append(Image.open(buf).copy())
            plt.close(fig)
        
        images += [images[-1]] * 5  # Pause at end
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        images[0].save(output_path, save_all=True, append_images=images[1:], duration=duration, loop=0)
