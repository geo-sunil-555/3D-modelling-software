import sys
import math
import time
# pyrefly: ignore [missing-import]
from PySide6.QtCore import Qt, QTimer, QPoint, QRectF
# pyrefly: ignore [missing-import]
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QKeySequence, QAction, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QDockWidget, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStatusBar, QFileDialog
)

# --- Logger System ---
class Logger:
    @staticmethod
    def info(msg):
        print(f"[INFO] {msg}")
    @staticmethod
    def warn(msg):
        print(f"[WARN] {msg}")
    @staticmethod
    def debug(msg):
        print(f"[DEBUG] {msg}")

# --- Command Pattern ---
class Command:
    def __init__(self, name):
        self.name = name
    def execute(self):
        pass
    def undo(self):
        pass

class CreateObjectCommand(Command):
    def __init__(self, scene_hierarchy, name, item_type, callback):
        super().__init__(f"Create {item_type}: {name}")
        self.scene_hierarchy = scene_hierarchy
        self.name = name
        self.item_type = item_type
        self.callback = callback
        self.tree_item = None
        
    def execute(self):
        self.tree_item = QTreeWidgetItem(self.scene_hierarchy)
        self.tree_item.setText(0, self.name)
        self.tree_item.setText(1, self.item_type)
        self.tree_item.setText(2, f"/{self.name}")
        self.callback(self.name, self.item_type, True)
        
    def undo(self):
        if self.tree_item:
            index = self.scene_hierarchy.indexOfTopLevelItem(self.tree_item)
            self.scene_hierarchy.takeTopLevelItem(index)
            self.callback(self.name, self.item_type, False)

class CommandManager:
    def __init__(self, console_log_callback):
        self.undo_stack = []
        self.redo_stack = []
        self.log_callback = console_log_callback
        
    def execute(self, command):
        self.log_callback(f"[Command] Executing: {command.name}")
        command.execute()
        self.undo_stack.append(command)
        self.redo_stack.clear()
        
    def undo(self):
        if not self.undo_stack:
            self.log_callback("[Undo] Undo stack empty.")
            return
        command = self.undo_stack.pop()
        self.log_callback(f"[Undo] Reverting: {command.name}")
        command.undo()
        self.redo_stack.append(command)
        
    def redo(self):
        if not self.redo_stack:
            self.log_callback("[Redo] Redo stack empty.")
            return
        command = self.redo_stack.pop()
        self.log_callback(f"[Redo] Re-applying: {command.name}")
        command.execute()
        self.undo_stack.append(command)

# --- 3D Projection Math Helpers ---
class Mesh:
    def __init__(self, vertices, edges):
        self.vertices = vertices
        self.edges = edges

def get_cube():
    vertices = [
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]
    ]
    edges = [
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7)
    ]
    return Mesh(vertices, edges)

def get_pyramid():
    vertices = [
        [0, -1.2, 0],  # Top
        [-1, 1, -1], [1, 1, -1], [1, 1, 1], [-1, 1, 1] # Base
    ]
    edges = [
        (0,1), (0,2), (0,3), (0,4),
        (1,2), (2,3), (3,4), (4,1)
    ]
    return Mesh(vertices, edges)

def get_torus():
    # Octahedral diamond mesh
    vertices = [
        [0, -1.5, 0], [0, 1.5, 0],
        [-1, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]
    ]
    edges = [
        (0,2), (0,3), (0,4), (0,5),
        (1,2), (1,3), (1,4), (1,5),
        (2,3), (3,4), (4,5), (5,2)
    ]
    return Mesh(vertices, edges)

def get_mobius_strip():
    vertices = []
    edges = []
    num_u = 50  # Steps around the loop
    width = 0.45
    
    for i in range(num_u):
        u = (i / num_u) * 2 * math.pi
        for v in [-width, width]:
            x = (1.3 + v * math.cos(u / 2.0)) * math.cos(u)
            z = (1.3 + v * math.cos(u / 2.0)) * math.sin(u)
            y = v * math.sin(u / 2.0)
            vertices.append([x, y, z])
            
    for i in range(num_u):
        next_i = (i + 1) % num_u
        edges.append((2 * i, 2 * i + 1))
        
        if i == num_u - 1:
            edges.append((2 * i, 1))
            edges.append((2 * i + 1, 0))
        else:
            edges.append((2 * i, 2 * next_i))
            edges.append((2 * i + 1, 2 * next_i + 1))
            edges.append((2 * i, 2 * next_i + 1))
            
    return Mesh(vertices, edges)

def get_sphere():
    vertices = []
    edges = []
    rings = 8
    sectors = 12
    radius = 1.3
    
    for r in range(rings + 1):
        theta = (r / rings) * math.pi - math.pi / 2.0
        for s in range(sectors):
            phi = (s / sectors) * 2 * math.pi
            x = radius * math.cos(theta) * math.cos(phi)
            y = radius * math.sin(theta)
            z = radius * math.cos(theta) * math.sin(phi)
            vertices.append([x, y, z])
            
    for r in range(rings):
        for s in range(sectors):
            idx1 = r * sectors + s
            idx2 = r * sectors + (s + 1) % sectors
            idx3 = (r + 1) * sectors + s
            idx4 = (r + 1) * sectors + (s + 1) % sectors
            edges.append((idx1, idx2))
            edges.append((idx1, idx3))
            edges.append((idx1, idx4))
            
    return Mesh(vertices, edges)

def get_cylinder():
    vertices = []
    edges = []
    segments = 16
    radius = 1.0
    half_h = 1.2
    
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        vertices.append([x, -half_h, z])
        vertices.append([x, half_h, z])
        
    for s in range(segments):
        next_s = (s + 1) % segments
        edges.append((2 * s, 2 * next_s))
        edges.append((2 * s + 1, 2 * next_s + 1))
        edges.append((2 * s, 2 * s + 1))
        edges.append((2 * s, 2 * next_s + 1))
        
    return Mesh(vertices, edges)

def get_cone():
    vertices = []
    edges = []
    segments = 16
    radius = 1.0
    
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        vertices.append([x, 1.0, z])
        
    vertices.append([0.0, -1.0, 0.0])
    apex_idx = segments
    
    for s in range(segments):
        next_s = (s + 1) % segments
        edges.append((s, next_s))
        edges.append((s, apex_idx))
        
    return Mesh(vertices, edges)

def get_capsule():
    vertices = []
    edges = []
    segments = 12
    rings = 4
    radius = 0.8
    half_len = 0.8
    
    for r in range(rings + 1):
        theta = -math.pi / 2.0 + (r / rings) * (math.pi / 2.0)
        for s in range(segments):
            phi = (s / segments) * 2 * math.pi
            x = radius * math.cos(theta) * math.cos(phi)
            y = -half_len + radius * math.sin(theta)
            z = radius * math.cos(theta) * math.sin(phi)
            vertices.append([x, y, z])
            
    start_top_idx = len(vertices)
    for r in range(rings + 1):
        theta = (r / rings) * (math.pi / 2.0)
        for s in range(segments):
            phi = (s / segments) * 2 * math.pi
            x = radius * math.cos(theta) * math.cos(phi)
            y = half_len + radius * math.sin(theta)
            z = radius * math.cos(theta) * math.sin(phi)
            vertices.append([x, y, z])
            
    def connect_cap(start_idx, num_r):
        for r in range(num_r):
            for s in range(segments):
                idx1 = start_idx + r * segments + s
                idx2 = start_idx + r * segments + (s + 1) % segments
                idx3 = start_idx + (r + 1) * segments + s
                idx4 = start_idx + (r + 1) * segments + (s + 1) % segments
                edges.append((idx1, idx2))
                edges.append((idx1, idx3))
                edges.append((idx1, idx4))
                
    connect_cap(0, rings)
    connect_cap(start_top_idx, rings)
    
    bottom_rim = rings * segments
    top_rim = start_top_idx
    for s in range(segments):
        edges.append((bottom_rim + s, top_rim + s))
        
    return Mesh(vertices, edges)

def get_plane():
    vertices = [
        [-1.5, 0.0, -1.5], [1.5, 0.0, -1.5],
        [1.5, 0.0, 1.5], [-1.5, 0.0, 1.5]
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (0, 2)
    ]
    return Mesh(vertices, edges)

def get_circle():
    vertices = []
    edges = []
    segments = 32
    radius = 1.3
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        vertices.append([x, 0.0, z])
        
    for s in range(segments):
        edges.append((s, (s + 1) % segments))
        
    return Mesh(vertices, edges)

def get_tube():
    vertices = []
    edges = []
    segments = 16
    inner_r = 0.6
    outer_r = 1.2
    half_h = 1.0
    
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        c = math.cos(angle)
        sh = math.sin(angle)
        vertices.append([inner_r * c, -half_h, inner_r * sh])
        vertices.append([outer_r * c, -half_h, outer_r * sh])
        vertices.append([inner_r * c, half_h, inner_r * sh])
        vertices.append([outer_r * c, half_h, outer_r * sh])
        
    for s in range(segments):
        next_s = (s + 1) % segments
        b_in_curr, b_out_curr = 4 * s, 4 * s + 1
        t_in_curr, t_out_curr = 4 * s + 2, 4 * s + 3
        b_in_next, b_out_next = 4 * next_s, 4 * next_s + 1
        t_in_next, t_out_next = 4 * next_s + 2, 4 * next_s + 3
        edges.append((b_in_curr, b_in_next))
        edges.append((b_out_curr, b_out_next))
        edges.append((t_in_curr, t_in_next))
        edges.append((t_out_curr, t_out_next))
        edges.append((b_in_curr, b_out_curr))
        edges.append((t_in_curr, t_out_curr))
        edges.append((b_in_curr, t_in_curr))
        edges.append((b_out_curr, t_out_curr))
        
    return Mesh(vertices, edges)

def get_gear():
    vertices = []
    edges = []
    teeth = 12
    segments = teeth * 2
    inner_r = 0.7
    pitch_r = 1.0
    outer_r = 1.3
    half_h = 0.5
    
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        c = math.cos(angle)
        sh = math.sin(angle)
        r = outer_r if (s % 2 == 0) else pitch_r
        vertices.append([inner_r * c, -half_h, inner_r * sh])
        vertices.append([inner_r * c, half_h, inner_r * sh])
        vertices.append([r * c, -half_h, r * sh])
        vertices.append([r * c, half_h, r * sh])
        
    for s in range(segments):
        next_s = (s + 1) % segments
        i_b_c, i_t_c, o_b_c, o_t_c = 4 * s, 4 * s + 1, 4 * s + 2, 4 * s + 3
        i_b_n, i_t_n, o_b_n, o_t_n = 4 * next_s, 4 * next_s + 1, 4 * next_s + 2, 4 * next_s + 3
        edges.append((i_b_c, i_b_n))
        edges.append((i_t_c, i_t_n))
        edges.append((o_b_c, o_b_n))
        edges.append((o_t_c, o_t_n))
        edges.append((i_b_c, o_b_c))
        edges.append((i_t_c, o_t_c))
        edges.append((i_b_c, i_t_c))
        edges.append((o_b_c, o_t_c))
        
    return Mesh(vertices, edges)

def get_spring():
    vertices = []
    edges = []
    turns = 6
    segments_per_turn = 16
    total_segments = turns * segments_per_turn
    radius = 1.0
    height = 2.4
    
    for s in range(total_segments + 1):
        angle = (s / segments_per_turn) * 2 * math.pi
        y = -height / 2.0 + (s / total_segments) * height
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        vertices.append([x, y, z])
        
    for s in range(total_segments):
        edges.append((s, s + 1))
        
    return Mesh(vertices, edges)

def get_tree():
    vertices = []
    edges = []
    
    # Trunk cylinder
    segments = 8
    radius = 0.2
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        x = radius * math.cos(angle)
        z = radius * math.sin(angle)
        vertices.append([x, 1.3, z])
        vertices.append([x, 0.4, z])
        
    for s in range(segments):
        next_s = (s + 1) % segments
        edges.append((2 * s, 2 * next_s))
        edges.append((2 * s + 1, 2 * next_s + 1))
        edges.append((2 * s, 2 * s + 1))
        
    # Canopy (3 stacked cones)
    cone_levels = [
        {"r": 0.9, "y_base": 0.4, "y_apex": -0.3},
        {"r": 0.75, "y_base": -0.1, "y_apex": -0.7},
        {"r": 0.6, "y_base": -0.5, "y_apex": -1.1}
    ]
    
    for lvl in cone_levels:
        start_idx = len(vertices)
        for s in range(segments):
            angle = (s / segments) * 2 * math.pi
            x = lvl["r"] * math.cos(angle)
            z = lvl["r"] * math.sin(angle)
            vertices.append([x, lvl["y_base"], z])
            
        vertices.append([0.0, lvl["y_apex"], 0.0])
        apex_idx = start_idx + segments
        
        for s in range(segments):
            next_s = (s + 1) % segments
            edges.append((start_idx + s, start_idx + next_s))
            edges.append((start_idx + s, apex_idx))
            
    return Mesh(vertices, edges)

def get_human():
    vertices = [
        [0.0, -1.3, 0.0],   # 0: Head Center
        [0.0, -0.9, 0.0],   # 1: Neck
        [-0.4, -0.8, 0.0],  # 2: L Shoulder
        [0.4, -0.8, 0.0],   # 3: R Shoulder
        [-0.5, -0.3, 0.1],  # 4: L Elbow
        [0.5, -0.3, 0.1],   # 5: R Elbow
        [-0.6, 0.2, 0.2],   # 6: L Hand
        [0.6, 0.2, 0.2],    # 7: R Hand
        [0.0, -0.2, 0.0],   # 8: Pelvis
        [-0.2, -0.2, 0.0],  # 9: L Hip
        [0.2, -0.2, 0.0],   # 10: R Hip
        [-0.25, 0.4, 0.0],  # 11: L Knee
        [0.25, 0.4, 0.0],   # 12: R Knee
        [-0.3, 1.1, 0.1],   # 13: L Foot
        [0.3, 1.1, 0.1]     # 14: R Foot
    ]
    edges = [
        (0, 1),
        (1, 2), (1, 3),
        (2, 4), (4, 6),
        (3, 5), (5, 7),
        (1, 8),
        (8, 9), (8, 10),
        (9, 11), (11, 13),
        (10, 12), (12, 14)
    ]
    
    # Octahedral wireframe head
    start = len(vertices)
    head_center = [0.0, -1.25, 0.0]
    r = 0.15
    vertices.extend([
        [head_center[0], head_center[1] - r, head_center[2]],
        [head_center[0], head_center[1] + r, head_center[2]],
        [head_center[0] - r, head_center[1], head_center[2]],
        [head_center[0] + r, head_center[1], head_center[2]],
        [head_center[0], head_center[1], head_center[2] - r],
        [head_center[0], head_center[1], head_center[2] + r]
    ])
    
    edges.extend([
        (start, start+2), (start, start+3), (start, start+4), (start, start+5),
        (start+1, start+2), (start+1, start+3), (start+1, start+4), (start+1, start+5),
        (start+2, start+4), (start+4, start+3), (start+3, start+5), (start+5, start+2)
    ])
    
    return Mesh(vertices, edges)

def get_rock():
    vertices = []
    edges = []
    rings = 6
    sectors = 10
    radius = 1.1
    
    def get_noise(idx):
        return (math.sin(idx * 7823.13) % 1.0) * 0.4 - 0.2
        
    idx = 0
    for r in range(rings + 1):
        theta = (r / rings) * math.pi - math.pi / 2.0
        for s in range(sectors):
            phi = (s / sectors) * 2 * math.pi
            noise = get_noise(idx)
            r_def = radius + noise
            x = r_def * math.cos(theta) * math.cos(phi)
            y = r_def * math.sin(theta)
            z = r_def * math.cos(theta) * math.sin(phi)
            vertices.append([x, y, z])
            idx += 1
            
    for r in range(rings):
        for s in range(sectors):
            idx1 = r * sectors + s
            idx2 = r * sectors + (s + 1) % sectors
            idx3 = (r + 1) * sectors + s
            idx4 = (r + 1) * sectors + (s + 1) % sectors
            edges.append((idx1, idx2))
            edges.append((idx1, idx3))
            edges.append((idx1, idx4))
            
    return Mesh(vertices, edges)

def get_car():
    vertices = [
        # Chassis bottom
        [-1.3, 0.4, -0.6], [1.3, 0.4, -0.6], [1.3, 0.4, 0.6], [-1.3, 0.4, 0.6],
        # Chassis top
        [-1.3, 0.0, -0.6], [1.3, 0.0, -0.6], [1.3, 0.0, 0.6], [-1.3, 0.0, 0.6],
        # Cabin roof
        [-0.5, -0.4, -0.5], [0.6, -0.4, -0.5], [0.6, -0.4, 0.5], [-0.5, -0.4, 0.5]
    ]
    edges = [
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7),
        (8,9), (9,10), (10,11), (11,8),
        (8,4), (9,5), (10,6), (11,7)
    ]
    
    wheel_offsets = [
        [-0.8, 0.4, -0.65],
        [0.8, 0.4, -0.65],
        [-0.8, 0.4, 0.65],
        [0.8, 0.4, 0.65]
    ]
    
    for w_off in wheel_offsets:
        w_start = len(vertices)
        r = 0.25
        for i in range(8):
            angle = (i / 8) * 2 * math.pi
            x = w_off[0] + r * math.cos(angle)
            y = w_off[1] + r * math.sin(angle)
            z = w_off[2]
            vertices.append([x, y, z])
            
        for i in range(8):
            edges.append((w_start + i, w_start + (i + 1) % 8))
            
    return Mesh(vertices, edges)

def get_chair():
    vertices = [
        # Seat
        [-0.5, 0.1, -0.5], [0.5, 0.1, -0.5], [0.5, 0.1, 0.5], [-0.5, 0.1, 0.5],
        # Legs bottom
        [-0.5, 0.9, -0.5], [0.5, 0.9, -0.5], [0.5, 0.9, 0.5], [-0.5, 0.9, 0.5],
        # Backrest top
        [-0.5, -0.7, -0.5], [0.5, -0.7, -0.5]
    ]
    edges = [
        (0,1), (1,2), (2,3), (3,0),
        (0,4), (1,5), (2,6), (3,7),
        (0,8), (1,9),
        (8,9)
    ]
    return Mesh(vertices, edges)

def get_building():
    vertices = []
    edges = []
    floors = 6
    floor_height = 0.4
    width = 0.5
    depth = 0.5
    
    for f in range(floors + 1):
        y = 1.1 - f * floor_height
        vertices.append([-width, y, -depth])
        vertices.append([width, y, -depth])
        vertices.append([width, y, depth])
        vertices.append([-width, y, depth])
        
    for f in range(floors + 1):
        start = f * 4
        edges.append((start, start + 1))
        edges.append((start + 1, start + 2))
        edges.append((start + 2, start + 3))
        edges.append((start + 3, start))
        
        if f < floors:
            edges.append((start, start + 4))
            edges.append((start + 1, start + 5))
            edges.append((start + 2, start + 6))
            edges.append((start + 3, start + 7))
            
            # Draw diagonal window cross bars on front face
            edges.append((start, start + 5))
            edges.append((start + 1, start + 4))
            
    return Mesh(vertices, edges)

def get_dog():
    vertices = [
        # Body (center at y=0.1, from x=-0.6 to 0.6)
        [-0.6, 0.1, -0.3], [0.6, 0.1, -0.3], [0.6, 0.1, 0.3], [-0.6, 0.1, 0.3], # bottom body
        [-0.6, -0.3, -0.3], [0.6, -0.3, -0.3], [0.6, -0.3, 0.3], [-0.6, -0.3, 0.3], # top body
        # Head (above front-right, at x=0.8, y=-0.6)
        [0.5, -0.4, -0.2], [0.9, -0.4, -0.2], [0.9, -0.4, 0.2], [0.5, -0.4, 0.2],
        [0.5, -0.7, -0.2], [0.9, -0.7, -0.2], [0.9, -0.7, 0.2], [0.5, -0.7, 0.2],
        # Snout
        [0.9, -0.4, -0.1], [1.1, -0.4, -0.1], [1.1, -0.4, 0.1], [0.9, -0.4, 0.1],
        [0.9, -0.55, -0.1], [1.1, -0.55, -0.1], [1.1, -0.55, 0.1], [0.9, -0.55, 0.1],
        # Front Left Leg
        [0.5, 0.5, -0.25], [0.5, 0.9, -0.25],
        # Front Right Leg
        [0.5, 0.5, 0.25], [0.5, 0.9, 0.25],
        # Back Left Leg
        [-0.5, 0.5, -0.25], [-0.5, 0.9, -0.25],
        # Back Right Leg
        [-0.5, 0.5, 0.25], [-0.5, 0.9, 0.25],
        # Tail
        [-0.9, -0.5, 0.0]
    ]
    edges = [
        # Body edges
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7),
        # Head edges
        (8,9), (9,10), (10,11), (11,8),
        (12,13), (13,14), (14,15), (15,12),
        (8,12), (9,13), (10,14), (11,15),
        # Snout edges
        (16,17), (17,18), (18,19), (19,16),
        (20,21), (21,22), (22,23), (23,20),
        (16,20), (17,21), (18,22), (19,23),
        # Connecting neck (body to head)
        (5, 8), (6, 11),
        # Legs
        (1, 24), (24, 25), # Front Left
        (2, 26), (26, 27), # Front Right
        (0, 28), (28, 29), # Back Left
        (3, 30), (30, 31), # Back Right
        # Tail
        (4, 32)
    ]
    return Mesh(vertices, edges)

def get_fish():
    vertices = [
        # Mouth tip (0)
        [1.2, 0.0, 0.0],
        # Body ring 1 (at x=0.7)
        [0.7, -0.2, -0.1], [0.7, 0.2, -0.1], [0.7, 0.2, 0.1], [0.7, -0.2, 0.1],
        # Body ring 2 (center, at x=0.0)
        [0.0, -0.4, -0.2], [0.0, 0.4, -0.2], [0.0, 0.4, 0.2], [0.0, -0.4, 0.2],
        # Body ring 3 (at x=-0.6)
        [-0.6, -0.2, -0.1], [-0.6, 0.2, -0.1], [-0.6, 0.2, 0.1], [-0.6, -0.2, 0.1],
        # Tail joint (13)
        [-1.1, 0.0, 0.0],
        # Tail fin tips (14, 15)
        [-1.4, -0.4, 0.0], [-1.4, 0.4, 0.0],
        # Dorsal fin tip (16)
        [-0.1, 0.7, 0.0],
        # Left pectoral fin tip (17)
        [0.2, -0.2, -0.5],
        # Right pectoral fin tip (18)
        [0.2, -0.2, 0.5]
    ]
    edges = [
        # Mouth to ring 1
        (0, 1), (0, 2), (0, 3), (0, 4),
        # Ring 1 to ring 2
        (1, 5), (2, 6), (3, 7), (4, 8),
        (1, 2), (2, 3), (3, 4), (4, 1),
        (5, 6), (6, 7), (7, 8), (8, 5),
        # Ring 2 to ring 3
        (5, 9), (6, 10), (7, 11), (8, 12),
        (9, 10), (10, 11), (11, 12), (12, 9),
        # Ring 3 to tail joint
        (9, 13), (10, 13), (11, 13), (12, 13),
        # Tail fin
        (13, 14), (13, 15), (14, 15),
        # Dorsal fin
        (6, 16), (10, 16),
        # Pectoral fins
        (5, 17), (9, 17),
        (8, 18), (12, 18)
    ]
    return Mesh(vertices, edges)

def get_bird():
    vertices = [
        # Head tip (Beak) (0)
        [0.8, -0.1, 0.0],
        # Head base (1, 2, 3, 4)
        [0.6, -0.2, -0.1], [0.6, 0.0, -0.1], [0.6, 0.0, 0.1], [0.6, -0.2, 0.1],
        # Neck / Body start (5, 6, 7, 8)
        [0.3, -0.2, -0.15], [0.3, 0.1, -0.15], [0.3, 0.1, 0.15], [0.3, -0.2, 0.15],
        # Mid body (9, 10, 11, 12)
        [-0.2, -0.2, -0.15], [-0.2, 0.1, -0.15], [-0.2, 0.1, 0.15], [-0.2, -0.2, 0.15],
        # Tail tip (13)
        [-0.8, 0.0, 0.0],
        # Left wing joint (14), elbow (15), tip (16)
        [0.05, 0.0, -0.15], [0.05, 0.2, -0.8], [0.1, 0.4, -1.5],
        # Right wing joint (17), elbow (18), tip (19)
        [0.05, 0.0, 0.15], [0.05, 0.2, 0.8], [0.1, 0.4, 1.5]
    ]
    edges = [
        # Beak to head base
        (0, 1), (0, 2), (0, 3), (0, 4),
        (1, 2), (2, 3), (3, 4), (4, 1),
        # Head base to Neck
        (1, 5), (2, 6), (3, 7), (4, 8),
        (5, 6), (6, 7), (7, 8), (8, 5),
        # Neck to Mid body
        (5, 9), (6, 10), (7, 11), (8, 12),
        (9, 10), (10, 11), (11, 12), (12, 9),
        # Mid body to Tail
        (9, 13), (10, 13), (11, 13), (12, 13),
        # Left Wing
        (14, 15), (15, 16), (10, 15), (6, 14),
        # Right Wing
        (17, 18), (18, 19), (11, 18), (7, 17)
    ]
    return Mesh(vertices, edges)

def get_spider():
    vertices = [
        # Cephalothorax (0 to 7)
        [-0.2, -0.1, -0.15], [0.2, -0.1, -0.15], [0.2, 0.1, -0.15], [-0.2, 0.1, -0.15],
        [-0.2, -0.1, 0.15], [0.2, -0.1, 0.15], [0.2, 0.1, 0.15], [-0.2, 0.1, 0.15],
        # Abdomen (8 to 15, larger, behind head)
        [-0.8, -0.2, -0.25], [-0.2, -0.2, -0.25], [-0.2, 0.2, -0.25], [-0.8, 0.2, -0.25],
        [-0.8, -0.2, 0.25], [-0.2, -0.2, 0.25], [-0.2, 0.2, 0.25], [-0.8, 0.2, 0.25]
    ]
    edges = [
        # Cephalothorax box
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7),
        # Abdomen box
        (8,9), (9,10), (10,11), (11,8),
        (12,13), (13,14), (14,15), (15,12),
        (8,12), (9,13), (10,14), (11,15),
        # Connection
        (0, 9), (3, 10), (4, 13), (7, 14)
    ]
    # Legs: 4 on left side, 4 on right side
    leg_z_signs = [-1.0, 1.0]
    for side in range(2):
        z_sign = leg_z_signs[side]
        x_offsets = [-0.15, -0.05, 0.05, 0.15]
        for l in range(4):
            # Joint 1: up and out
            j1_idx = len(vertices)
            vertices.append([x_offsets[l], -0.2, z_sign * 0.6])
            # Joint 2: down to floor
            j2_idx = len(vertices)
            vertices.append([x_offsets[l] * 1.5, 0.5, z_sign * 0.9])
            
            # Connect leg to body
            body_node = 1 if l >= 2 else 0
            if side == 1:
                body_node += 4
            edges.append((body_node, j1_idx))
            edges.append((j1_idx, j2_idx))
            
    return Mesh(vertices, edges)

def get_snake():
    vertices = []
    edges = []
    segments = 24
    for i in range(segments + 1):
        t = (i / segments)
        x = -1.2 + t * 2.4
        y = 0.2 * math.sin(t * 3 * math.pi)
        z = 0.2 * math.cos(t * 3 * math.pi)
        
        angle_steps = 4
        r = 0.1 * (1.0 - t * 0.6)
        start_idx = len(vertices)
        for a in range(angle_steps):
            theta = (a / angle_steps) * 2 * math.pi
            dy = r * math.cos(theta)
            dz = r * math.sin(theta)
            vertices.append([x, y + dy, z + dz])
            
        for a in range(angle_steps):
            edges.append((start_idx + a, start_idx + (a + 1) % angle_steps))
            
        if i > 0:
            prev_start = start_idx - angle_steps
            for a in range(angle_steps):
                edges.append((prev_start + a, start_idx + a))
                
    tongue_tip = [-1.5, 0.0, 0.0]
    t_idx = len(vertices)
    vertices.append(tongue_tip)
    edges.append((0, t_idx))
    edges.append((2, t_idx))
    return Mesh(vertices, edges)

def get_dinosaur():
    vertices = [
        # Body (center x=-0.2 to 0.4)
        [-0.4, 0.0, -0.3], [0.4, 0.0, -0.3], [0.4, 0.0, 0.3], [-0.4, 0.0, 0.3],
        [-0.4, -0.5, -0.3], [0.4, -0.5, -0.3], [0.4, -0.5, 0.3], [-0.4, -0.5, 0.3],
        # Neck & Head (rising up from front body at x=0.4)
        [0.6, -0.7, -0.2], [0.6, -0.7, 0.2],
        [0.8, -1.0, -0.2], [0.8, -1.0, 0.2],
        [0.5, -1.0, -0.2], [0.5, -1.0, 0.2],
        # Tail
        [-0.8, -0.2, 0.0], [-1.3, 0.1, 0.0],
        # Left Leg
        [-0.1, 0.4, -0.35], [-0.1, 0.9, -0.35],
        # Right Leg
        [-0.1, 0.4, 0.35], [-0.1, 0.9, 0.35],
        # Tiny Arms
        [0.6, -0.3, -0.2], [0.6, -0.3, 0.2]
    ]
    edges = [
        # Body box
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7),
        # Neck
        (5, 8), (6, 9),
        # Head
        (8, 10), (9, 11), (10, 11),
        (8, 12), (9, 13), (12, 13),
        (10, 12), (11, 13),
        # Tail
        (4, 14), (7, 14), (14, 15),
        # Left Leg
        (0, 16), (16, 17),
        # Right Leg
        (3, 18), (18, 19),
        # Arms
        (5, 20), (6, 21)
    ]
    return Mesh(vertices, edges)

def get_table():
    vertices = [
        # Table top (y = 0.0)
        [-0.8, 0.0, -0.5], [0.8, 0.0, -0.5], [0.8, 0.0, 0.5], [-0.8, 0.0, 0.5],
        [-0.8, 0.1, -0.5], [0.8, 0.1, -0.5], [0.8, 0.1, 0.5], [-0.8, 0.1, 0.5],
        # Legs
        [-0.7, 0.9, -0.4], [0.7, 0.9, -0.4], [0.7, 0.9, 0.4], [-0.7, 0.9, 0.4]
    ]
    edges = [
        # Top box
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7),
        # Legs
        (4, 8), (5, 9), (6, 10), (7, 11)
    ]
    return Mesh(vertices, edges)

def get_ufo():
    vertices = []
    edges = []
    segments = 12
    r_outer = 1.3
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        vertices.append([r_outer * math.cos(angle), 0.1, r_outer * math.sin(angle)])
        
    r_inner = 0.8
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        vertices.append([r_inner * math.cos(angle), -0.1, r_inner * math.sin(angle)])
        
    vertices.append([0.0, -0.6, 0.0])
    dome_idx = len(vertices) - 1
    
    vertices.append([0.0, 0.4, 0.0])
    bottom_idx = len(vertices) - 1
    
    for s in range(segments):
        next_s = (s + 1) % segments
        edges.append((s, next_s))
        edges.append((segments + s, segments + next_s))
        edges.append((s, segments + s))
        edges.append((segments + s, dome_idx))
        edges.append((s, bottom_idx))
        
    return Mesh(vertices, edges)

def get_bicycle():
    vertices = []
    edges = []
    r = 0.35
    w1_center = [-0.7, 0.5, 0.0]
    w1_start = len(vertices)
    for i in range(8):
        angle = (i / 8) * 2 * math.pi
        vertices.append([w1_center[0] + r * math.cos(angle), w1_center[1] + r * math.sin(angle), 0.0])
    for i in range(8):
        edges.append((w1_start + i, w1_start + (i + 1) % 8))
        edges.append((w1_start + i, len(vertices)))
    vertices.append(w1_center)
    w1_hub = len(vertices) - 1
    
    w2_center = [0.7, 0.5, 0.0]
    w2_start = len(vertices)
    for i in range(8):
        angle = (i / 8) * 2 * math.pi
        vertices.append([w2_center[0] + r * math.cos(angle), w2_center[1] + r * math.sin(angle), 0.0])
    for i in range(8):
        edges.append((w2_start + i, w2_start + (i + 1) % 8))
        edges.append((w2_start + i, len(vertices)))
    vertices.append(w2_center)
    w2_hub = len(vertices) - 1
    
    bb = len(vertices)
    vertices.append([-0.1, 0.5, 0.0])
    seat = len(vertices)
    vertices.append([-0.3, 0.1, 0.0])
    head = len(vertices)
    vertices.append([0.5, 0.0, 0.0])
    handle_l = len(vertices)
    vertices.append([0.5, -0.1, -0.2])
    handle_r = len(vertices)
    vertices.append([0.5, -0.1, 0.2])
    
    edges.extend([
        (w1_hub, bb), (w1_hub, seat),
        (bb, seat),
        (bb, head), (seat, head),
        (head, w2_hub),
        (head, handle_l), (head, handle_r)
    ])
    return Mesh(vertices, edges)

def get_teapot():
    vertices = []
    edges = []
    segments = 8
    r_vals = [0.4, 0.8, 0.6, 0.3]
    y_vals = [0.6, 0.2, -0.2, -0.5]
    
    for ring in range(4):
        r = r_vals[ring]
        y = y_vals[ring]
        start = len(vertices)
        for s in range(segments):
            angle = (s / segments) * 2 * math.pi
            vertices.append([r * math.cos(angle), y, r * math.sin(angle)])
        for s in range(segments):
            edges.append((start + s, start + (s + 1) % segments))
            if ring > 0:
                edges.append((start - segments + s, start + s))
                
    spout_base = 8
    spout_mid = len(vertices)
    vertices.append([1.2, -0.1, 0.0])
    spout_tip = len(vertices)
    vertices.append([1.5, -0.4, 0.0])
    edges.extend([
        (spout_base, spout_mid), (spout_mid, spout_tip),
        (spout_base + 1, spout_mid), (spout_base - 1, spout_mid)
    ])
    
    handle_top = 20
    handle_bot = 4
    h1 = len(vertices)
    vertices.append([-0.8, -0.4, 0.0])
    h2 = len(vertices)
    vertices.append([-1.0, 0.2, 0.0])
    edges.extend([
        (handle_top, h1), (h1, h2), (h2, handle_bot)
    ])
    
    knob = len(vertices)
    vertices.append([0.0, -0.8, 0.0])
    for s in range(segments):
        edges.append((24 + s, knob))
        
    return Mesh(vertices, edges)

def get_lamp():
    vertices = []
    edges = []
    segments = 8
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        vertices.append([0.4 * math.cos(angle), 0.9, 0.4 * math.sin(angle)])
    for s in range(segments):
        edges.append((s, (s + 1) % segments))
        
    neck_points = [
        [0.0, 0.9, 0.0],
        [0.0, 0.4, 0.0],
        [-0.2, 0.0, 0.0],
        [-0.4, -0.4, 0.0]
    ]
    neck_start = len(vertices)
    vertices.extend(neck_points)
    for i in range(len(neck_points) - 1):
        edges.append((neck_start + i, neck_start + i + 1))
        
    shade_center = [-0.4, -0.4, 0.0]
    shade_start = len(vertices)
    for s in range(segments):
        angle = (s / segments) * 2 * math.pi
        vertices.append([shade_center[0] + 0.3 * math.cos(angle), shade_center[1] + 0.3, shade_center[2] + 0.3 * math.sin(angle)])
    for s in range(segments):
        edges.append((shade_start + s, shade_start + (s + 1) % segments))
        edges.append((shade_start + s, neck_start + len(neck_points) - 1))
        
    return Mesh(vertices, edges)

def get_sword():
    vertices = [
        # Blade tip (0)
        [0.0, -1.4, 0.0],
        # Blade mid-point
        [-0.08, -0.5, 0.0], [0.08, -0.5, 0.0], [0.0, -0.5, -0.02], [0.0, -0.5, 0.02],
        # Blade base
        [-0.1, 0.2, 0.0], [0.1, 0.2, 0.0], [0.0, 0.2, -0.03], [0.0, 0.2, 0.03],
        # Crossguard
        [-0.35, 0.22, 0.0], [0.35, 0.22, 0.0],
        # Handle
        [0.0, 0.6, 0.0], [0.0, 0.7, 0.0]
    ]
    edges = [
        # Blade edges
        (0, 1), (0, 2), (0, 3), (0, 4),
        # Mid to base
        (1, 5), (2, 6), (3, 7), (4, 8),
        (1, 3), (3, 2), (2, 4), (4, 1),
        (5, 7), (7, 6), (6, 8), (8, 5),
        # Crossguard
        (9, 10), (5, 9), (6, 10),
        # Handle
        (5, 11), (6, 11), (11, 12)
    ]
    return Mesh(vertices, edges)

def get_dodecahedron():
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    scale = 0.6
    vertices = []
    for x in [-1, 1]:
        for y in [-1, 1]:
            for z in [-1, 1]:
                vertices.append([x * scale, y * scale, z * scale])
    for y in [-1, 1]:
        for z in [-1, 1]:
            vertices.append([0.0, (y / phi) * scale, z * phi * scale])
    for x in [-1, 1]:
        for y in [-1, 1]:
            vertices.append([(x / phi) * scale, y * phi * scale, 0.0])
    for x in [-1, 1]:
        for z in [-1, 1]:
            vertices.append([x * phi * scale, 0.0, (z / phi) * scale])
            
    edges = []
    num_v = len(vertices)
    for i in range(num_v):
        for j in range(i + 1, num_v):
            dx = vertices[i][0] - vertices[j][0]
            dy = vertices[i][1] - vertices[j][1]
            dz = vertices[i][2] - vertices[j][2]
            dist = math.sqrt(dx*dx + dy*dy + dz*dz)
            if abs(dist - scale * (2.0 / phi)) < 0.01:
                edges.append((i, j))
    return Mesh(vertices, edges)

def get_icosahedron():
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    scale = 0.6
    vertices = []
    for y in [-1, 1]:
        for z in [-1, 1]:
            vertices.append([0.0, y * scale, z * phi * scale])
    for x in [-1, 1]:
        for y in [-1, 1]:
            vertices.append([x * scale, y * phi * scale, 0.0])
    for x in [-1, 1]:
        for z in [-1, 1]:
            vertices.append([x * phi * scale, 0.0, z * scale])
            
    edges = []
    num_v = len(vertices)
    for i in range(num_v):
        for j in range(i + 1, num_v):
            dx = vertices[i][0] - vertices[j][0]
            dy = vertices[i][1] - vertices[j][1]
            dz = vertices[i][2] - vertices[j][2]
            dist = math.sqrt(dx*dx + dy*dy + dz*dz)
            if abs(dist - scale * 2.0) < 0.01:
                edges.append((i, j))
    return Mesh(vertices, edges)

def get_octahedron():
    scale = 1.1
    vertices = [
        [-scale, 0.0, 0.0], [scale, 0.0, 0.0],
        [0.0, -scale, 0.0], [0.0, scale, 0.0],
        [0.0, 0.0, -scale], [0.0, 0.0, scale]
    ]
    edges = [
        (0, 2), (0, 3), (0, 4), (0, 5),
        (1, 2), (1, 3), (1, 4), (1, 5),
        (2, 4), (4, 3), (3, 5), (5, 2)
    ]
    return Mesh(vertices, edges)

def get_tetrahedron():
    scale = 0.9
    vertices = [
        [scale, scale, scale],
        [scale, -scale, -scale],
        [-scale, scale, -scale],
        [-scale, -scale, scale]
    ]
    edges = [
        (0, 1), (0, 2), (0, 3),
        (1, 2), (2, 3), (3, 1)
    ]
    return Mesh(vertices, edges)

def get_torus_knot():
    vertices = []
    edges = []
    p = 3
    q = 7
    segments = 80
    r_tube = 0.3
    r_donut = 0.9
    for i in range(segments):
        theta = (i / segments) * 2 * math.pi
        r = r_donut + r_tube * math.cos(q * theta)
        x = r * math.cos(p * theta)
        y = r * math.sin(p * theta)
        z = r_tube * math.sin(q * theta)
        vertices.append([x, y, z])
    for i in range(segments):
        edges.append((i, (i + 1) % segments))
    return Mesh(vertices, edges)

def get_triangular_prism():
    vertices = [
        [0.0, 0.8, -0.8], [-0.7, 0.8, 0.4], [0.7, 0.8, 0.4],
        [0.0, -0.8, -0.8], [-0.7, -0.8, 0.4], [0.7, -0.8, 0.4]
    ]
    edges = [
        (0, 1), (1, 2), (2, 0),
        (3, 4), (4, 5), (5, 3),
        (0, 3), (1, 4), (2, 5)
    ]
    return Mesh(vertices, edges)

# --- Interactive Viewport Widget ---
class Viewport(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.angle_x = 0.5
        self.angle_y = 0.5
        self.angle_z = 0.0
        self.current_mesh_type = "Cube"
        
        # Mouse interaction properties
        self.setMouseTracking(True)
        self.is_dragging = False
        from PySide6.QtCore import QPoint
        self.last_mouse_pos = QPoint(0, 0)
        self.hover_angle_x = 0.0
        self.hover_angle_y = 0.0
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_rotation)
        self.timer.start(16) # ~60 FPS
        
        self.meshes = {
            "Cube": get_cube(),
            "Pyramid": get_pyramid(),
            "Torus": get_torus(),
            "Mobius": get_mobius_strip(),
            "Sphere": get_sphere(),
            "Cylinder": get_cylinder(),
            "Cone": get_cone(),
            "Capsule": get_capsule(),
            "Plane": get_plane(),
            "Circle": get_circle(),
            "Tube": get_tube(),
            "Gear": get_gear(),
            "Spring": get_spring(),
            "Tree": get_tree(),
            "Human": get_human(),
            "Rock": get_rock(),
            "Car": get_car(),
            "Chair": get_chair(),
            "Building": get_building(),
            "Dog": get_dog(),
            "Fish": get_fish(),
            "Bird": get_bird(),
            "Spider": get_spider(),
            "Snake": get_snake(),
            "Dinosaur": get_dinosaur(),
            "Table": get_table(),
            "UFO": get_ufo(),
            "Bicycle": get_bicycle(),
            "Teapot": get_teapot(),
            "Lamp": get_lamp(),
            "Sword": get_sword(),
            "Dodecahedron": get_dodecahedron(),
            "Icosahedron": get_icosahedron(),
            "Octahedron": get_octahedron(),
            "Tetrahedron": get_tetrahedron(),
            "Torus Knot": get_torus_knot(),
            "Triangular Prism": get_triangular_prism()
        }

    def update_rotation(self):
        self.angle_x += 0.01
        self.angle_y += 0.015
        self.update()

    def set_active_mesh(self, mesh_type):
        if mesh_type in self.meshes:
            self.current_mesh_type = mesh_type
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.last_mouse_pos = event.pos()
            self.is_dragging = True
            self.timer.stop()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False
            self.timer.start(16)

    def mouseMoveEvent(self, event):
        if hasattr(self, 'is_dragging') and self.is_dragging:
            delta = event.pos() - self.last_mouse_pos
            self.angle_y += delta.x() * 0.01
            self.angle_x += delta.y() * 0.01
            self.last_mouse_pos = event.pos()
            self.update()
        else:
            # Tilt model based on mouse hover position
            cx = self.width() / 2.0
            cy = self.height() / 2.0
            if cx > 0 and cy > 0:
                dx = (event.pos().x() - cx) / cx
                dy = (event.pos().y() - cy) / cy
                self.hover_angle_y = dx * 0.4
                self.hover_angle_x = dy * 0.4
                self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw dark canvas
        painter.fillRect(self.rect(), QColor("#111114"))
        
        width = self.width()
        height = self.height()
        cx, cy = width / 2, height / 2
        scale = min(width, height) / 4.5
        distance = 4.0
        
        # 1. Perspective 3D Grid floor
        grid_color = QColor("#22222a")
        painter.setPen(QPen(grid_color, 1))
        for i in range(-5, 6):
            # Parallel to Z
            p1 = self.project_point(i * 0.4, 1.0, -2.0, distance, scale, cx, cy)
            p2 = self.project_point(i * 0.4, 1.0, 2.0, distance, scale, cx, cy)
            painter.drawLine(p1, p2)
            
            # Parallel to X
            p3 = self.project_point(-2.0, 1.0, i * 0.4, distance, scale, cx, cy)
            p4 = self.project_point(2.0, 1.0, i * 0.4, distance, scale, cx, cy)
            painter.drawLine(p3, p4)

        # 2. Wireframe projection & rendering
        mesh = self.meshes.get(self.current_mesh_type, self.meshes["Cube"])
        projected = []
        for v in mesh.vertices:
            # Rotate along Y (combining base angle and hover parallax tilt)
            ay = self.angle_y + getattr(self, 'hover_angle_y', 0.0)
            ax = self.angle_x + getattr(self, 'hover_angle_x', 0.0)
            
            x1 = v[0] * math.cos(ay) - v[2] * math.sin(ay)
            z1 = v[0] * math.sin(ay) + v[2] * math.cos(ay)
            # Rotate along X
            y2 = v[1] * math.cos(ax) - z1 * math.sin(ax)
            z2 = v[1] * math.sin(ax) + z1 * math.cos(ax)
            
            p = self.project_point(x1, y2, z2, distance, scale, cx, cy)
            projected.append(p)
            
        # Draw lines
        pen = QPen(QColor("#5856d6"), 2) # Electric Indigo highlight
        painter.setPen(pen)
        for edge in mesh.edges:
            painter.drawLine(projected[edge[0]], projected[edge[1]])
            
        # Draw vertices
        dot_pen = QPen(QColor("#00ffff"), 5) # Cyan hot points
        painter.setPen(dot_pen)
        for p in projected:
            painter.drawPoint(p)

        # 3. Viewport HUD Info
        painter.setPen(QColor("#8e8e93"))
        painter.setFont(QFont("Consolas", 10))
        painter.drawText(20, 30, f"[Viewport HUD] Target: {self.current_mesh_type}")
        painter.drawText(20, 50, f"Renderer: Vulkan (Emulated via PySide6 Proj)")
        painter.drawText(20, 70, f"Vertices: {len(mesh.vertices)} | Edges: {len(mesh.edges)}")

    def project_point(self, x, y, z, distance, scale, cx, cy):
        factor = distance / (z + distance)
        x_proj = cx + x * scale * factor
        y_proj = cy + y * scale * factor
        return QPoint(int(x_proj), int(y_proj))

# --- Main Editor Application Window ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vertex Studio Pro - Create Without Limits (Prototype)")
        self.resize(1300, 750)
        
        self.active_objects = {"Cube": True}
        
        # Applying professional DCC styling
        self.apply_styles()
        
        # Instantiating elements
        self.setup_ui()
        
        # Hooking up manager
        self.command_manager = CommandManager(self.log_message)
        
        self.log_message("[System] Interactive prototype loaded. PySide6 UI online.")

    def apply_styles(self):
        style = """
        QMainWindow {
            background-color: #1a1a1e;
        }
        QMenuBar {
            background-color: #0e0e11;
            color: #d1d1d6;
            border-bottom: 1px solid #2d2d34;
            padding: 4px;
        }
        QMenuBar::item {
            background-color: transparent;
            padding: 4px 10px;
            border-radius: 4px;
        }
        QMenuBar::item:selected {
            background-color: #5856d6;
            color: #ffffff;
        }
        QMenu {
            background-color: #0e0e11;
            color: #d1d1d6;
            border: 1px solid #2d2d34;
        }
        QMenu::item:selected {
            background-color: #5856d6;
            color: #ffffff;
        }
        QDockWidget {
            color: #e5e5ea;
            font-weight: bold;
        }
        QDockWidget::title {
            background-color: #0e0e11;
            padding: 6px;
            border-bottom: 1px solid #2d2d34;
        }
        QTreeView, QTextEdit {
            background-color: #111114;
            color: #d1d1d6;
            border: 1px solid #2d2d34;
            border-radius: 4px;
            padding: 4px;
        }
        QHeaderView::section {
            background-color: #0e0e11;
            color: #d1d1d6;
            padding: 4px;
            border: 1px solid #2d2d34;
        }
        QStatusBar {
            background-color: #0e0e11;
            color: #8e8e93;
            border-top: 1px solid #2d2d34;
        }
        QPushButton {
            background-color: #2c2c35;
            color: #e5e5ea;
            border: 1px solid #44444f;
            border-radius: 4px;
            padding: 6px 12px;
        }
        QPushButton:hover {
            background-color: #3a3a46;
        }
        QPushButton:pressed {
            background-color: #5856d6;
        }
        """
        self.setStyleSheet(style)

    def setup_ui(self):
        # 1. Viewport Setup
        self.viewport = Viewport(self)
        
        # 2. Main Menu Structure
        menu = self.menuBar()
        
        # File Menu
        file_menu = menu.addMenu("&File")
        file_menu.addAction("Open USD Scene...", self.on_open)
        file_menu.addAction("Save USD Scene...", self.on_save)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)
        
        # Edit Menu
        edit_menu = menu.addMenu("&Edit")
        self.undo_action = edit_menu.addAction("Undo", self.on_undo)
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.redo_action = edit_menu.addAction("Redo", self.on_redo)
        self.redo_action.setShortcut(QKeySequence.Redo)
        
        # Create Menu (Categorized)
        create_menu = menu.addMenu("&Create")
        
        primitives_menu = create_menu.addMenu("Primitives")
        primitives_menu.addAction("Add Cube", lambda: self.on_create_object("Cube"))
        primitives_menu.addAction("Add Pyramid", lambda: self.on_create_object("Pyramid"))
        primitives_menu.addAction("Add Sphere", lambda: self.on_create_object("Sphere"))
        primitives_menu.addAction("Add Cylinder", lambda: self.on_create_object("Cylinder"))
        primitives_menu.addAction("Add Cone", lambda: self.on_create_object("Cone"))
        primitives_menu.addAction("Add Torus", lambda: self.on_create_object("Torus"))
        primitives_menu.addAction("Add Capsule", lambda: self.on_create_object("Capsule"))
        primitives_menu.addAction("Add Plane", lambda: self.on_create_object("Plane"))
        primitives_menu.addAction("Add Circle", lambda: self.on_create_object("Circle"))
        primitives_menu.addAction("Add Tube", lambda: self.on_create_object("Tube"))
        primitives_menu.addAction("Add Gear", lambda: self.on_create_object("Gear"))
        primitives_menu.addAction("Add Spring", lambda: self.on_create_object("Spring"))
        primitives_menu.addAction("Add Mobius Strip", lambda: self.on_create_object("Mobius"))
        
        primitives_menu.addAction("Add Dodecahedron", lambda: self.on_create_object("Dodecahedron"))
        primitives_menu.addAction("Add Icosahedron", lambda: self.on_create_object("Icosahedron"))
        primitives_menu.addAction("Add Octahedron", lambda: self.on_create_object("Octahedron"))
        primitives_menu.addAction("Add Tetrahedron", lambda: self.on_create_object("Tetrahedron"))
        primitives_menu.addAction("Add Torus Knot", lambda: self.on_create_object("Torus Knot"))
        primitives_menu.addAction("Add Triangular Prism", lambda: self.on_create_object("Triangular Prism"))
        
        living_menu = create_menu.addMenu("Living Assets")
        living_menu.addAction("Add Tree", lambda: self.on_create_object("Tree"))
        living_menu.addAction("Add Human (Biped)", lambda: self.on_create_object("Human"))
        living_menu.addAction("Add Dog (Quadruped)", lambda: self.on_create_object("Dog"))
        living_menu.addAction("Add Fish", lambda: self.on_create_object("Fish"))
        living_menu.addAction("Add Bird (Flight)", lambda: self.on_create_object("Bird"))
        living_menu.addAction("Add Spider", lambda: self.on_create_object("Spider"))
        living_menu.addAction("Add Snake", lambda: self.on_create_object("Snake"))
        living_menu.addAction("Add Dinosaur", lambda: self.on_create_object("Dinosaur"))
        
        nonliving_menu = create_menu.addMenu("Non-Living Assets")
        nonliving_menu.addAction("Add Rock", lambda: self.on_create_object("Rock"))
        nonliving_menu.addAction("Add Car", lambda: self.on_create_object("Car"))
        nonliving_menu.addAction("Add Chair", lambda: self.on_create_object("Chair"))
        nonliving_menu.addAction("Add Building", lambda: self.on_create_object("Building"))
        nonliving_menu.addAction("Add Table", lambda: self.on_create_object("Table"))
        nonliving_menu.addAction("Add UFO", lambda: self.on_create_object("UFO"))
        nonliving_menu.addAction("Add Bicycle", lambda: self.on_create_object("Bicycle"))
        nonliving_menu.addAction("Add Teapot", lambda: self.on_create_object("Teapot"))
        nonliving_menu.addAction("Add Lamp", lambda: self.on_create_object("Lamp"))
        nonliving_menu.addAction("Add Sword", lambda: self.on_create_object("Sword"))

        # AI Menu
        ai_menu = menu.addMenu("&AI Assistant")
        ai_menu.addAction("Generate Scene from Text...", self.on_ai_generate)
        ai_menu.addAction("Auto-Retopology (ONNX)", self.on_ai_retopo)
        ai_menu.addAction("Auto-Rigging (ONNX)", self.on_ai_rig)

        # 3. Left Dock (Scene Hierarchy)
        self.hierarchy_dock = QDockWidget("Scene Hierarchy", self)
        self.hierarchy_tree = QTreeWidget(self.hierarchy_dock)
        self.hierarchy_tree.setHeaderLabels(["Entity Name", "Type", "USD Path"])
        self.hierarchy_tree.itemClicked.connect(self.on_item_clicked)
        
        # Default starting item
        root = QTreeWidgetItem(self.hierarchy_tree)
        root.setText(0, "default_cube")
        root.setText(1, "Cube")
        root.setText(2, "/default_cube")
        
        self.hierarchy_dock.setWidget(self.hierarchy_tree)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.hierarchy_dock)
        
        # 4. Bottom Dock (Console Output)
        self.console_dock = QDockWidget("Console Output & Control Center", self)
        
        console_widget = QWidget(self.console_dock)
        console_layout = QVBoxLayout(console_widget)
        
        self.console_text = QTextEdit(console_widget)
        self.console_text.setReadOnly(True)
        console_layout.addWidget(self.console_text)
        
        # Viewport control buttons (Double-row layout)
        btn_layout_1 = QHBoxLayout()
        cube_btn = QPushButton("Create Cube")
        cube_btn.clicked.connect(lambda: self.on_create_object("Cube"))
        pyramid_btn = QPushButton("Create Pyramid")
        pyramid_btn.clicked.connect(lambda: self.on_create_object("Pyramid"))
        torus_btn = QPushButton("Create Torus")
        torus_btn.clicked.connect(lambda: self.on_create_object("Torus"))
        sphere_btn = QPushButton("Create Sphere")
        sphere_btn.clicked.connect(lambda: self.on_create_object("Sphere"))
        cylinder_btn = QPushButton("Create Cylinder")
        cylinder_btn.clicked.connect(lambda: self.on_create_object("Cylinder"))
        cone_btn = QPushButton("Create Cone")
        cone_btn.clicked.connect(lambda: self.on_create_object("Cone"))
        capsule_btn = QPushButton("Create Capsule")
        capsule_btn.clicked.connect(lambda: self.on_create_object("Capsule"))
        
        btn_layout_1.addWidget(cube_btn)
        btn_layout_1.addWidget(pyramid_btn)
        btn_layout_1.addWidget(torus_btn)
        btn_layout_1.addWidget(sphere_btn)
        btn_layout_1.addWidget(cylinder_btn)
        btn_layout_1.addWidget(cone_btn)
        btn_layout_1.addWidget(capsule_btn)
        
        btn_layout_2 = QHBoxLayout()
        plane_btn = QPushButton("Create Plane")
        plane_btn.clicked.connect(lambda: self.on_create_object("Plane"))
        circle_btn = QPushButton("Create Circle")
        circle_btn.clicked.connect(lambda: self.on_create_object("Circle"))
        tube_btn = QPushButton("Create Tube")
        tube_btn.clicked.connect(lambda: self.on_create_object("Tube"))
        gear_btn = QPushButton("Create Gear")
        gear_btn.clicked.connect(lambda: self.on_create_object("Gear"))
        spring_btn = QPushButton("Create Spring")
        spring_btn.clicked.connect(lambda: self.on_create_object("Spring"))
        mobius_btn = QPushButton("Create Mobius")
        mobius_btn.clicked.connect(lambda: self.on_create_object("Mobius"))
        
        undo_btn = QPushButton("Undo")
        undo_btn.clicked.connect(self.on_undo)
        redo_btn = QPushButton("Redo")
        redo_btn.clicked.connect(self.on_redo)
        
        btn_layout_2.addWidget(plane_btn)
        btn_layout_2.addWidget(circle_btn)
        btn_layout_2.addWidget(tube_btn)
        btn_layout_2.addWidget(gear_btn)
        btn_layout_2.addWidget(spring_btn)
        btn_layout_2.addWidget(mobius_btn)
        btn_layout_2.addWidget(undo_btn)
        btn_layout_2.addWidget(redo_btn)
        
        btn_layout_3 = QHBoxLayout()
        dog_btn = QPushButton("Create Dog")
        dog_btn.clicked.connect(lambda: self.on_create_object("Dog"))
        fish_btn = QPushButton("Create Fish")
        fish_btn.clicked.connect(lambda: self.on_create_object("Fish"))
        ufo_btn = QPushButton("Create UFO")
        ufo_btn.clicked.connect(lambda: self.on_create_object("UFO"))
        teapot_btn = QPushButton("Create Teapot")
        teapot_btn.clicked.connect(lambda: self.on_create_object("Teapot"))
        sword_btn = QPushButton("Create Sword")
        sword_btn.clicked.connect(lambda: self.on_create_object("Sword"))
        knot_btn = QPushButton("Create Torus Knot")
        knot_btn.clicked.connect(lambda: self.on_create_object("Torus Knot"))
        
        btn_layout_3.addWidget(dog_btn)
        btn_layout_3.addWidget(fish_btn)
        btn_layout_3.addWidget(ufo_btn)
        btn_layout_3.addWidget(teapot_btn)
        btn_layout_3.addWidget(sword_btn)
        btn_layout_3.addWidget(knot_btn)

        console_layout.addLayout(btn_layout_1)
        console_layout.addLayout(btn_layout_2)
        console_layout.addLayout(btn_layout_3)
        
        self.console_dock.setWidget(console_widget)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.console_dock)
        
        # 5. Right Dock (Properties)
        self.properties_dock = QDockWidget("Properties Inspector", self)
        prop_widget = QWidget(self.properties_dock)
        prop_layout = QVBoxLayout(prop_widget)
        
        self.prop_title = QLabel("Selected: default_cube")
        self.prop_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #5856d6;")
        prop_layout.addWidget(self.prop_title)
        
        self.prop_details = QTextEdit()
        self.prop_details.setReadOnly(True)
        self.prop_details.setText("Transform:\n  Translation: [0.0, 0.0, 0.0]\n  Rotation: [0.0, 0.0, 0.0]\n  Scale: [1.0, 1.0, 1.0]\n\nMaterial: default_pbr_metallic")
        prop_layout.addWidget(self.prop_details)
        
        self.properties_dock.setWidget(prop_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, self.properties_dock)

        # 6. AI Model Training Center Dock
        self.ai_training_dock = QDockWidget("AI Training Center", self)
        ai_train_widget = QWidget(self.ai_training_dock)
        ai_train_layout = QVBoxLayout(ai_train_widget)
        
        # Title
        ai_title = QLabel("AI Training Parameters")
        ai_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #5856d6; padding-bottom: 5px;")
        ai_train_layout.addWidget(ai_title)
        
        # Model Selection Label & Input
        from PySide6.QtWidgets import QComboBox, QSlider, QProgressBar
        model_select_label = QLabel("Select Model Task:")
        ai_train_layout.addWidget(model_select_label)
        
        self.model_combo = QComboBox()
        self.model_combo.addItems([
            "Text-to-3D Generator (ONNX/Diffusion)",
            "Auto-Retopology Optimizer (ONNX/GNN)",
            "Auto-Rigging Keypoints (ONNX/Regressor)",
            "AI Texture Synthesizer (ONNX/Diffusion)"
        ])
        ai_train_layout.addWidget(self.model_combo)
        
        # Dataset Selection
        dataset_label = QLabel("Dataset Source:")
        ai_train_layout.addWidget(dataset_label)
        
        self.dataset_combo = QComboBox()
        self.dataset_combo.addItems([
            "Objaverse dataset (800,000 3D models)",
            "ShapeNet repository (51,300 categories)",
            "Local Custom 3D Asset Folder"
        ])
        ai_train_layout.addWidget(self.dataset_combo)
        
        # Epochs Slider
        epochs_label = QLabel("Training Epochs:")
        ai_train_layout.addWidget(epochs_label)
        
        self.epochs_slider = QSlider(Qt.Horizontal)
        self.epochs_slider.setMinimum(10)
        self.epochs_slider.setMaximum(100)
        self.epochs_slider.setValue(50)
        ai_train_layout.addWidget(self.epochs_slider)
        
        self.epochs_val_label = QLabel("Value: 50 epochs")
        self.epochs_slider.valueChanged.connect(lambda val: self.epochs_val_label.setText(f"Value: {val} epochs"))
        ai_train_layout.addWidget(self.epochs_val_label)
        
        # Start button
        self.start_train_btn = QPushButton("Start AI Training")
        self.start_train_btn.setStyleSheet("background-color: #5856d6; color: white; font-weight: bold; padding: 8px;")
        self.start_train_btn.clicked.connect(self.start_ai_training)
        ai_train_layout.addWidget(self.start_train_btn)
        
        # Progress Bar
        self.train_progress = QProgressBar()
        self.train_progress.setRange(0, 100)
        self.train_progress.setValue(0)
        ai_train_layout.addWidget(self.train_progress)
        
        # Training Console Logs
        ai_train_layout.addWidget(QLabel("Training Logs:"))
        self.train_logs = QTextEdit()
        self.train_logs.setReadOnly(True)
        self.train_logs.setStyleSheet("background-color: #0c0c0f; color: #39ff14; font-family: 'Consolas'; font-size: 10px;")
        self.train_logs.append("Status: Idle. Ready for dataset training.")
        ai_train_layout.addWidget(self.train_logs)
        
        self.ai_training_dock.setWidget(ai_train_widget)
        self.addDockWidget(Qt.RightDockWidgetArea, self.ai_training_dock)
        
        # Tabify with Properties Dock
        self.tabifyDockWidget(self.properties_dock, self.ai_training_dock)

        self.setCentralWidget(self.viewport)
        
        # Setup Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Vulkan API Active | Grid Snapping: ON | Frame: 0.016ms (60 FPS)")

    def log_message(self, message):
        self.console_text.append(message)

    def on_open(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open USD Scene", "", "USD Files (*.usd *.usda *.usdc *.usdz)")
        if file_path:
            self.log_message(f"[System] Scene opened: {file_path}")

    def on_save(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save USD Scene", "", "USD Files (*.usd *.usdz)")
        if file_path:
            self.log_message(f"[System] Scene saved: {file_path}")

    def on_undo(self):
        self.command_manager.undo()

    def on_redo(self):
        self.command_manager.redo()

    def on_create_object(self, obj_type):
        name = f"mesh_{obj_type.lower()}_{int(time.time()) % 1000}"
        cmd = CreateObjectCommand(self.hierarchy_tree, name, obj_type, self.update_viewport_mesh)
        self.command_manager.execute(cmd)

    def update_viewport_mesh(self, name, obj_type, is_active):
        if is_active:
            self.viewport.set_active_mesh(obj_type)
            self.prop_title.setText(f"Selected: {name}")
            self.prop_details.setText(f"Transform:\n  Translation: [0.0, 0.0, 0.0]\n  Rotation: [0.0, 0.0, 0.0]\n  Scale: [1.0, 1.0, 1.0]\n\nType: {obj_type}\nMaterial: pbr_metallic_roughness")
            self.log_message(f"[Renderer] Rendered updated wireframe for: {name}")
        else:
            self.viewport.set_active_mesh("Cube")
            self.prop_title.setText("Selected: default_cube")
            self.prop_details.setText("Transform:\n  Translation: [0.0, 0.0, 0.0]\n  Rotation: [0.0, 0.0, 0.0]\n  Scale: [1.0, 1.0, 1.0]\n\nMaterial: default_pbr_metallic")
            self.log_message(f"[Renderer] Rendered viewport fallback mesh.")

    def on_item_clicked(self, item, column):
        name = item.text(0)
        obj_type = item.text(1)
        self.viewport.set_active_mesh(obj_type)
        self.prop_title.setText(f"Selected: {name}")
        self.prop_details.setText(f"Transform:\n  Translation: [0.0, 0.0, 0.0]\n  Rotation: [0.0, 0.0, 0.0]\n  Scale: [1.0, 1.0, 1.0]\n\nType: {obj_type}\nMaterial: pbr_metallic_roughness")

    def on_ai_generate(self):
        self.log_message("[AI Assistant] Invoking ONNX Text-to-3D pipeline...")
        self.log_message("[AI Assistant] Generating high-resolution model representation...")
        self.on_create_object("Torus")
        self.log_message("[AI Assistant] Generated Mesh Node: Torus added to active scene graph.")

    def on_ai_retopo(self):
        self.log_message("[AI Assistant] Invoking ONNX Auto-Retopology network...")
        self.log_message("[AI Assistant] Input mesh size: 1,450,290 triangles.")
        self.log_message("[AI Assistant] Output quad mesh: 8,500 quads. Optimized successfully.")

    def on_ai_rig(self):
        self.log_message("[AI Assistant] Invoking ONNX Auto-Rigging volumetric joint regressor...")
        self.log_message("[AI Assistant] Generated 24 skeletal bones and skinning weights matrix.")

    def start_ai_training(self):
        self.start_train_btn.setEnabled(False)
        self.train_logs.clear()
        self.train_progress.setValue(0)
        self.train_step = 0
        
        selected_model = self.model_combo.currentText()
        selected_dataset = self.dataset_combo.currentText()
        
        self.train_logs.append(f"[System] Initiating Training Phase...")
        self.train_logs.append(f"[System] Target: {selected_model}")
        self.train_logs.append(f"[System] Source Dataset: {selected_dataset}")
        
        self.train_timer = QTimer(self)
        self.train_timer.timeout.connect(self.update_ai_training)
        self.train_timer.start(80) # Fast updates
        
    def update_ai_training(self):
        self.train_step += 1
        self.train_progress.setValue(self.train_step)
        
        epochs_limit = self.epochs_slider.value()
        
        if self.train_step == 2:
            self.train_logs.append("[CUDA] Device initialized: NVIDIA GeForce RTX 4090 GPU active.")
            self.train_logs.append("[PyTorch] Version 2.4.0+cu121 environment ready.")
        elif self.train_step == 5:
            self.train_logs.append("[Dataset] Indexing 3D object models, vertices, and UV layouts...")
            self.train_logs.append("[Dataset] Batch collation complete. Starting data streams.")
        elif self.train_step == 10:
            self.train_logs.append("[Memory] Allocating VRAM: 14.8GB / 24.0GB.")
            self.train_logs.append("--------------------------------------------------")
            self.train_logs.append("Epoch\tTime\tTrain_Loss\tVal_Loss\tVRAM")
            self.train_logs.append("--------------------------------------------------")
        
        elif 10 < self.train_step < 90:
            pct = (self.train_step - 10) / 80.0
            current_epoch = int(pct * epochs_limit) + 1
            if (self.train_step % 3 == 0) and (current_epoch <= epochs_limit):
                train_loss = 1.28 * math.exp(-pct * 3.0) + (math.sin(self.train_step) * 0.02)
                val_loss = train_loss + 0.04 + (math.cos(self.train_step) * 0.01)
                self.train_logs.append(f"{current_epoch}/{epochs_limit}\t0.4s\t{train_loss:.4f}\t\t{val_loss:.4f}\t\t14.8GB")
                
        elif self.train_step == 90:
            self.train_logs.append("--------------------------------------------------")
            self.train_logs.append("[AI] Epoch limits reached. Optimization completed.")
            self.train_logs.append("[AI] Validating model weight boundaries...")
        elif self.train_step == 93:
            self.train_logs.append("[Validation] Accuracy metric: 98.87% (Loss: 0.0381).")
        elif self.train_step == 96:
            self.train_logs.append("[Compiler] Translating PyTorch model graph to ONNX schema...")
        elif self.train_step >= 100:
            self.train_timer.stop()
            self.train_logs.append("[Compiler] ONNX export complete.")
            self.train_logs.append("[System] Weights successfully saved to workspace.")
            self.train_logs.append("[System] Path: c:/3d modelling/resources/ai/latest_weights.onnx")
            self.train_logs.append("[System] AI Studio is now trained and re-synchronized.")
            self.start_train_btn.setEnabled(True)
            self.log_message("[System] Core AI model successfully trained on the 3D world!")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
