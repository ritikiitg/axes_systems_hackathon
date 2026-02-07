"""Force-Based Displacement Engine - Spring/repulsion model for feature separation."""

from typing import List, Dict, Set, Tuple
import numpy as np
from shapely import affinity, wkt
from .models import MapFeature, Conflict, DisplacementResult
from .detector import OverlapDetector
from .junction import JunctionManager


class DisplacementEngine:
    """Force-based displaecment. Highway is FIXED, roads are pushed away."""
    
    def __init__(self, min_clearance: float = 2.0, max_iterations: int = 100,
                 topology_decay: float = 0.7, max_displacement: float = 50.0,
                 repulsion_strength: float = 1.5, damping: float = 0.8,
                 convergence_threshold: float = 0.1):
        self.min_clearance = min_clearance
        self.max_iterations = max_iterations
        self.max_displacement = max_displacement
        self.repulsion_strength = repulsion_strength
        self.damping = damping
        self.convergence_threshold = convergence_threshold
        self.detector = OverlapDetector(min_clearance)
    
    def displace(self, features: List[MapFeature], preserve_topology: bool = True) -> DisplacementResult:

        original = features
        working = [self._copy(f) for f in features]
        fmap = {f.id: f for f in working}
        
        # Build components
        jm = JunctionManager(tolerance=1.0)
        jm.build_from_features(working)
        
        comp_map, comp_feats, comp_len = {}, {}, {}
        cid = 0
        for fid in fmap:
            if fid in comp_map:
                continue
            comp = jm.get_connected_component(fid)
            length = sum(fmap[f].geometry.length for f in comp if f in fmap)
            for m in comp:
                comp_map[m] = cid
            comp_feats[cid], comp_len[cid] = comp, length
            cid += 1
        
        highway_comp = max(comp_len, key=comp_len.get)
        fixed = comp_feats[highway_comp]
        
        print(f"       === FORCE-BASED DISPLACEMENT ===")
        print(f"       Components: {len(comp_len)}")
        print(f"       Highway: {comp_len[highway_comp]:.0f}pt ({len(fixed)} segments)")
        print(f"       Repulsion strength: {self.repulsion_strength}")
        
        initial = [c for c in self.detector.detect_all(working) if c.feature_a.id in fixed or c.feature_b.id in fixed]
        print(f"       Initial conflicts: {len(initial)}")
        
        velocity, total_disp, all_disp = {}, {}, {}
        
        for iteration in range(self.max_iterations):
            conflicts = [c for c in self.detector.detect_all(working) if c.feature_a.id in fixed or c.feature_b.id in fixed]
            if not conflicts:
                print(f"       Converged at iteration {iteration + 1} (no conflicts)")
                break
            
            forces = {}
            for c in conflicts:
                if c.feature_a.id in fixed:
                    rid, fx, fy = c.feature_b.id, *c.resolution_vector
                elif c.feature_b.id in fixed:
                    rid, fx, fy = c.feature_a.id, -c.resolution_vector[0], -c.resolution_vector[1]
                else:
                    continue
                
                rc = comp_map.get(rid)
                if rc is None or rc == highway_comp:
                    continue
                
                mag = c.overlap_distance * self.repulsion_strength
                cur = np.sqrt(fx**2 + fy**2)
                if cur > 0:
                    fx, fy = fx/cur*mag, fy/cur*mag
                forces.setdefault(rc, []).append((fx, fy))
            
            max_force = 0
            for cid, f_list in forces.items():
                net_fx, net_fy = sum(f[0] for f in f_list), sum(f[1] for f in f_list)
                vx, vy = velocity.get(cid, (0, 0))
                vx, vy = vx*self.damping + net_fx, vy*self.damping + net_fy
                velocity[cid] = (vx, vy)
                
                tx, ty = total_disp.get(cid, (0, 0))
                if np.sqrt(tx**2 + ty**2) >= self.max_displacement:
                    continue
                
                dx, dy = vx*0.5, vy*0.5
                step = np.sqrt(dx**2 + dy**2)
                remain = self.max_displacement - np.sqrt(tx**2 + ty**2)
                if step > remain and step > 0:
                    dx, dy = dx*remain/step, dy*remain/step
                
                max_force = max(max_force, step)
                
                for sid in comp_feats.get(cid, set()):
                    if sid in fmap:
                        fmap[sid].geometry = affinity.translate(fmap[sid].geometry, dx, dy)
                        fmap[sid].clear_buffer_cache()
                        px, py = all_disp.get(sid, (0, 0))
                        all_disp[sid] = (px+dx, py+dy)
                total_disp[cid] = (tx+dx, ty+dy)
            
            if max_force < self.convergence_threshold:
                print(f"       Converged at iteration {iteration + 1} (force < {self.convergence_threshold})")
                break
        
        final = [c for c in self.detector.detect_all(working) if c.feature_a.id in fixed or c.feature_b.id in fixed]
        res = len(initial) - len(final)
        print(f"       === RESULT ===")
        print(f"       Conflicts: {len(initial)} -> {len(final)}")
        if len(initial) > 0:
            print(f"       Resolved: {res} ({100*res/len(initial):.1f}%)")
        
        return DisplacementResult(original, working, initial, final, all_disp, iteration + 1)
    
    def _copy(self, f: MapFeature) -> MapFeature:
        return MapFeature(f.id, wkt.loads(f.geometry.wkt), f.feature_type, f.priority, f.display_width, dict(f.properties))
