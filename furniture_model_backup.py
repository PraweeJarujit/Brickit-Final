import struct
import os
import numpy as np
import plotly.graph_objects as go
from collections import defaultdict
import json

# =========================================================
# ตั้งค่าสีและฟังก์ชันส่วนกลาง
# =========================================================
BASE_COLOR = '#F8E6B7'
EDGE_COLOR = '#222222'

# =========================================================
# STL Files and Part Weights (Real Brick Logic)
# =========================================================
STL_FILES = {
    '01': 'STL/BRICKIT_01_corebrick_2x2x2_connector.stl',
    '02': 'STL/BRICKIT_02_corebrick_2x2x2_adapter.stl',
    '03': 'STL/BRICKIT_03_corebrick_2x2x4_1.stl',
    '04': 'STL/BRICKIT_04_corebrick_2x2x4_2_2adapter.stl',
    '05': 'STL/BRICKIT_05_Beam_2x6x2_connector.stl',
    '06': 'STL/BRICKIT_06_Beam_2x6x2_adapter.stl',
    '07': 'STL/BRICKIT_07_Beam_2x8x2_connecttor.stl',
    '08': 'STL/BRICKIT_08_Beam_2x8x2_adapter.stl',
    '09': 'STL/BRICKIT_09_Beam_8x6x2.stl',
    '10': 'STL/BRICKIT_10_Beam_8x8x2.stl'
}

PART_WEIGHTS = {
    '01': 4.39,
    '02': 6.17,
    '03': 8.70,
    '04': 9.76,
    '05': 12.79,
    '06': 13.22,
    '07': 16.14,
    '08': 16.57,
    '09': 40.45,
    '10': 51.24
}

def get_btype(dx, dy, dz):
    """ฟังก์ชันจัดระเบียบชื่อบล็อกมาตรฐาน"""
    dims = sorted([int(dx), int(dy), int(dz)])
    return f"brick_{dims[0]}x{dims[1]}x{dims[2]}"

# =========================================================
# 🔧 Core STL Logic (Real Brick Implementation)
# =========================================================
def load_stl_mesh(filename):
    """Load STL mesh file and return vertices array"""
    if not os.path.exists(filename): 
        return None
    with open(filename, 'rb') as f:
        f.read(80) 
        num_triangles = struct.unpack('<I', f.read(4))[0]
        verts = []
        for _ in range(num_triangles):
            f.read(12) 
            verts.extend(struct.unpack('<3f', f.read(12)))
            verts.extend(struct.unpack('<3f', f.read(12)))
            verts.extend(struct.unpack('<3f', f.read(12)))
            f.read(2)
    return np.array(verts).reshape(-1, 3)

def R_x(deg):
    """Rotation matrix around X axis"""
    th = np.radians(deg)
    return np.round(np.array([[1, 0, 0], [0, np.cos(th), -np.sin(th)], [0, np.sin(th), np.cos(th)]])).astype(int)

def R_y(deg):
    """Rotation matrix around Y axis"""
    th = np.radians(deg)
    return np.round(np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])).astype(int)

def R_z(deg):
    """Rotation matrix around Z axis"""
    th = np.radians(deg)
    return np.round(np.array([[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]])).astype(int)

def get_part_info(b, rh, rw, rl):
    """Unified part info function for all furniture types"""
    dx, dy, dz = b['dx'], b['dy'], b['dz']
    x, y, z = b['x'], b['y'], b['z']
    
    if b.get('part_id'):
        part_id = b['part_id']
    else:
        dims = sorted([dx, dy, dz])
        if dims == [2, 8, 8]: part_id = '10'
        elif dims == [2, 6, 8]: part_id = '09'
        elif dims == [2, 2, 8]: part_id = '08' if x == 0 or x == rw-2 or y == 0 or y == rl-2 else '07'
        elif dims == [2, 2, 6]: part_id = '06' if x == 0 or x == rw-2 or y == 0 or y == rl-2 else '05'
        elif dims == [2, 2, 4]: 
            if b.get('is_middle_corner'): part_id = '04' 
            else:                         part_id = '03'
        elif dims == [2, 2, 2]:
            if b.get('is_top_corner'):    part_id = '02'
            else:                         part_id = '01'
        else: part_id = '01' 

    orig_dims = {
        '01': [2,2,2], '02': [2,2,2], '03': [4,2,2], '04': [4,2,2],
        '05': [6,2,2], '06': [6,2,2], '07': [8,2,2], '08': [8,2,2],
        '09': [6,8,2], '10': [8,8,2] 
    }.get(part_id, [2, 2, 2])

    R = np.eye(3)

    # Table-specific rotations
    if part_id == '01':
        if z == 0: R = np.eye(3) 
        else:      R = np.eye(3) 
            
    elif part_id == '02':
        flat_top_R = R_x(-180) 
        if x == 0 and y == 0:
            R = R_z(-90) @ flat_top_R
        elif x > 0 and y == 0:
            R = flat_top_R
        elif x == 0 and y > 0:
            R = R_z(180) @ flat_top_R
        else:
            R = R_z(90) @ flat_top_R

    elif dz >= 4 and dx == 2 and dy == 2:
        if x == 0 and y == 0:        # มุมหน้า-ซ้าย
            R = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]])     
        elif x > 0 and y == 0:       # มุมหน้า-ขวา 
            R = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]])    
        elif x == 0 and y > 0:       # มุมหลัง-ซ้าย
            R = np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0]])    
        else:                        # มุมหลัง-ขวา
            R = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]])   

    elif dz == 2 and dy >= 4 and dx == 2: 
        if x == 0: R = R_z(90)  
        else:      R = R_z(-90) 

    elif dz == 2 and dx >= 4 and dy == 2: 
        if y == 0: R = R_z(180) 
        else:      R = np.eye(3) 
        
    elif dz == 2 and dx >= 6 and dy >= 6:
        if dx != orig_dims[0]: R = R_z(90)
        else:                  R = np.eye(3)

    return part_id, R, orig_dims

def align_stl_body(v_orig, b, rh, rw, rl):
    """Align STL body with proper transformation"""
    part_id, R, orig_dims = get_part_info(b, rh, rw, rl)
    b['part_id'] = part_id 
    v_rot = v_orig.copy()
    
    if part_id == '03':
        v_rot += np.array([40, 20, 0])
        v_rot[:, 1:] -= 10
        v_rot = v_rot @ R_x(90).T
        v_rot[:, 1:] += 10
        
    v_rot = v_rot @ R.T
    
    orig_dx, orig_dy, orig_dz = orig_dims
    corners = np.array([
        [0, 0, 0], [orig_dx*10, 0, 0], [0, orig_dy*10, 0], [orig_dx*10, orig_dy*10, 0],
        [0, 0, orig_dz*10], [orig_dx*10, 0, orig_dz*10], [0, orig_dy*10, orig_dz*10], [orig_dx*10, orig_dy*10, orig_dz*10]
    ])
    new_body_min = np.min(corners @ R.T, axis=0)
    
    v_rot -= new_body_min
    v_rot += np.array([b['x']*10, b['y']*10, b['z']*10])
    return v_rot

def build_scene_parts(blocks_used, rh, rw, rl):
    """Build scene parts from blocks using STL meshes"""
    meshes = {pid: load_stl_mesh(fname) for pid, fname in STL_FILES.items()}
    scene_parts, type_counter = [], defaultdict(int)

    for b in blocks_used:
        temp_id, _, _ = get_part_info(b, rh, rw, rl)
        if temp_id not in meshes or meshes[temp_id] is None: continue
        
        v_orig = meshes[temp_id]
        matched_rv = align_stl_body(v_orig, b, rh, rw, rl)
        scene_parts.append((matched_rv, b['part_id']))
        type_counter[b['part_id']] += 1

    return scene_parts, type_counter

# =========================================================
#  Helper Functions for Smart Tiling (Real Brick Logic)
# =========================================================
def get_optimal_tiling(length):
    """Get optimal tiling for a given length using 8x8, 8x6, 6x8, 6x6 tiles"""
    if length == 28:
        return [8, 6, 6, 8]
    for n8 in range(length // 8, -1, -1):
        rem = length - n8 * 8
        if rem % 6 == 0:
            return [8] * n8 + [6] * (rem // 6)
    res, rem = [], length
    for s in [8, 6, 4, 2]:
        res.extend([s] * (rem // s))
        rem %= s
    return res

def get_leg_tiling(length, is_bottom=False):
    """Get optimal tiling for legs/pillars"""
    res, rem = [], length
    # If bottom piece, use BRICKIT_01 (height 2) first
    if is_bottom and rem >= 2:
        res.append(2)
        rem -= 2
    # Use BRICKIT_03 (height 4) for remaining
    while rem >= 4:
        res.append(4)
        rem -= 4
    while rem >= 2:
        res.append(2)
        rem -= 2
    return res

def create_pack_block_func(blocks_used_list):
    """Create smart packing function with allowed brick shapes"""
    import itertools
    # Define allowed base shapes (Core brick & Beam)
    allowed_base = [
        (2, 2, 2),
        (2, 2, 4),
        (2, 6, 2),
        (2, 8, 2),
        (8, 6, 2),
        (8, 8, 2)
    ]
    
    # Calculate 3D permutations
    allowed_permutations = set()
    for b in allowed_base:
        for p in itertools.permutations(b):
            allowed_permutations.add(p)
            
    # Sort by volume (use largest blocks first)
    sorted_perms = sorted(list(allowed_permutations), key=lambda x: (-x[0]*x[1]*x[2], -max(x), -min(x)))

    def pack_block(start_x, end_x, start_y, end_y, start_z, target_h):
        dx, dy, dz = end_x - start_x, end_y - start_y, target_h
        if dx <= 0 or dy <= 0 or dz <= 0: return
        
        # Create voxel grid
        grid = np.zeros((dx, dy, dz), dtype=bool)
        
        for z in range(0, dz, 2):
            for y in range(0, dy, 2):
                for x in range(0, dx, 2):
                    if not grid[x, y, z]:
                        # Try allowed shapes from largest to smallest
                        for (bw, bl, bh) in sorted_perms:
                            if x + bw <= dx and y + bl <= dy and z + bh <= dz:
                                if not np.any(grid[x:x+bw, y:y+bl, z:z+bh]):
                                    grid[x:x+bw, y:y+bl, z:z+bh] = True
                                    
                                    dims = sorted([bw, bl, bh])
                                    btype = f"brick_{dims[0]}x{dims[1]}x{dims[2]}"
                                    
                                    blocks_used_list.append({
                                        'type': btype, 
                                        'color': BASE_COLOR, 
                                        'x': start_x + x, 
                                        'y': start_y + y, 
                                        'z': start_z + z, 
                                        'dx': bw, 'dy': bl, 'dz': bh
                                    })
                                    break
    return pack_block

# =========================================================
#  1. Smart Tiled Shelf/Table (Real Brick Logic)
# =========================================================
def generate_smart_tiled_shelf(w=32, l=20, h=16):
    blocks_used = []

    real_w = max(8, int(w)); real_w += real_w % 2
    real_l = max(8, int(l)); real_l += real_l % 2
    real_h = max(4, int(h)); real_h += real_h % 2

    thickness = 2

    bottom_z = max(2, int(real_h / 4))
    bottom_z -= bottom_z % 2 
    top_z = real_h - thickness

    if real_h <= 8:
        z_levels = [top_z]
    else:
        num_shelves = max(2, int(real_h / 16) + 1)
        if num_shelves == 2:
            z_levels = [bottom_z, top_z]
        else:
            raw_levels = np.linspace(bottom_z, top_z, num_shelves)
            z_levels = [int(round(z / 2.0)) * 2 for z in raw_levels]

    x_legs = [0]
    num_x_spans = max(1, int(real_w / 32))
    step_x = (real_w - 2) / num_x_spans
    
    for i in range(1, num_x_spans):
        pos = int(round(i * step_x / 2.0)) * 2
        x_legs.append(pos)
    x_legs.append(real_w - 2)
    x_legs = sorted(list(set(x_legs)))

    y_legs = [0, real_l - 2]
    leg_positions = [(x, y) for x in x_legs for y in y_legs]

    def pack_block(sx, ex, sy, ey, sz, ez, **kwargs):
        dx, dy, dz = ex - sx, ey - sy, ez - sz
        if dx <= 0 or dy <= 0 or dz <= 0: return
        block = {
            'type': get_btype(dx, dy, dz), 'color': BASE_COLOR,
            'x': sx, 'y': sy, 'z': sz,
            'dx': dx, 'dy': dy, 'dz': dz
        }
        block.update(kwargs)
        blocks_used.append(block)

    def pack_legs(start_z, target_h, is_bottom=False):
        for cx, cy in leg_positions:
            current_z = start_z
            for dz in get_leg_tiling(target_h, is_bottom):
                pack_block(cx, cx+2, cy, cy+2, current_z, current_z+dz)
                current_z += dz

    def pack_shelf(z_level, is_top=False):
        # 1. Shelf corners
        for cx, cy in leg_positions:
            if is_top:
                pack_block(cx, cx+2, cy, cy+2, z_level, z_level+2, is_top_corner=True)
            else:
                pack_block(cx, cx+2, cy, cy+2, z_level, z_level+4, is_middle_corner=True)

        # 2. Y beams 
        for y in y_legs:
            for i in range(len(x_legs)-1):
                cx = x_legs[i]+2
                for dx in get_optimal_tiling(x_legs[i+1] - cx):
                    pack_block(cx, cx+dx, y, y+2, z_level, z_level+thickness)
                    cx += dx

        # 3. X beams
        for x in x_legs:
            for j in range(len(y_legs)-1):
                cy = y_legs[j]+2
                for dy in get_optimal_tiling(y_legs[j+1] - cy):
                    pack_block(x, x+2, cy, cy+dy, z_level, z_level+thickness)
                    cy += dy

        # 4. Shelf floor
        for i in range(len(x_legs)-1):
            for j in range(len(y_legs)-1):
                start_x, end_x = x_legs[i]+2, x_legs[i+1]
                start_y, end_y = y_legs[j]+2, y_legs[j+1]
                
                cx = start_x
                for dx in get_optimal_tiling(end_x - start_x):
                    cy = start_y
                    for dy in get_optimal_tiling(end_y - start_y):
                        if (dx == 8 and dy == 8) or (dx == 8 and dy == 6) or (dx == 6 and dy == 8):
                            pack_block(cx, cx+dx, cy, cy+dy, z_level, z_level+thickness)
                        else:
                            curr_y = cy
                            while curr_y < cy + dy:
                                pack_block(cx, cx+dx, curr_y, curr_y+2, z_level, z_level+thickness)
                                curr_y += 2
                        cy += dy
                    cx += dx

    # Build shelves and legs
    num_shelves = len(z_levels)
    for i in range(num_shelves):
        is_top = (i == num_shelves - 1)
        shelf_z = z_levels[i] if is_top else z_levels[i] - 2
        
        pack_shelf(shelf_z, is_top)
        
        if i == 0:
            start_z = 0
            is_bottom = True
        else:
            prev_shelf_z = z_levels[i-1] - 2
            start_z = prev_shelf_z + 4
            is_bottom = False
            
        target_h = shelf_z - start_z
        pack_legs(start_z, target_h, is_bottom)

    return blocks_used, real_w, real_l, real_h

# =========================================================
# 👟 2. Shoe Rack (Real Brick Logic - Minimum 16x16x16)
# =========================================================
def generate_shoe_rack(w=16, l=16, h=46, has_walls=False):
    blocks_used = []
    pack_block = create_pack_block_func(blocks_used)
    
    num_w, num_l = max(2, int(w) // 8), max(2, int(l) // 8)
    x_pillars = [0, 2 + (num_w // 2)*8, 4 + num_w*8] if num_w >= 8 else [0, 2 + num_w*8]
    y_pillars = [0, 2 + num_l*8]
    
    real_w, real_l = x_pillars[-1] + 2, y_pillars[-1] + 2
    step_z = 16 
    z_levels = list(range(6, (int(h) // 2) * 2, step_z + 2))
    real_h = z_levels[-1] + 2 

    def build_floor_layer(zl):
        for px in x_pillars:
            for py in y_pillars: pack_block(px, px+2, py, py+2, zl, 2)
        for py in y_pillars:
            for i in range(len(x_pillars)-1): pack_block(x_pillars[i]+2, x_pillars[i+1], py, py+2, zl, 2)
        for px in x_pillars:
            for j in range(len(y_pillars)-1): pack_block(px, px+2, y_pillars[j]+2, y_pillars[j+1], zl, 2)
        for i in range(len(x_pillars)-1):
            for j in range(len(y_pillars)-1): pack_block(x_pillars[i]+2, x_pillars[i+1], y_pillars[j]+2, y_pillars[j+1], zl, 2)

    for zl in z_levels: build_floor_layer(zl)
    
    for px in x_pillars:
        for py in y_pillars:
            pack_block(px, px+2, py, py+2, 0, 2) 
            z = 2
            while z < z_levels[0]:
                pack_block(px, px+2, py, py+2, z, 4 if z + 4 <= z_levels[0] else 2)
                z += 4 if z + 4 <= z_levels[0] else 2
                    
            for k in range(len(z_levels) - 1):   
                pack_block(px, px+2, py, py+2, z_levels[k] + 2, z_levels[k+1] - (z_levels[k] + 2))

    if has_walls:
        for k in range(len(z_levels) - 1):
            sz, ez = z_levels[k] + 2, z_levels[k+1]
            for j in range(len(y_pillars)-1): 
                pack_block(0, 2, y_pillars[j]+2, y_pillars[j+1], sz, ez - sz)               
                pack_block(x_pillars[-1], x_pillars[-1]+2, y_pillars[j]+2, y_pillars[j+1], sz, ez - sz) 
            for i in range(len(x_pillars)-1): 
                pack_block(x_pillars[i]+2, x_pillars[i+1], y_pillars[-1], y_pillars[-1]+2, sz, ez - sz)

    # Assign specific STL parts
    max_x = max([b['x'] for b in blocks_used]) if blocks_used else 0
    max_y = max([b['y'] for b in blocks_used]) if blocks_used else 0
    
    for b in blocks_used:
        dims = sorted([b['dx'], b['dy'], b['dz']])
        if dims == [2, 8, 8]: b['part_id'] = '10'
        elif dims == [2, 6, 8]: b['part_id'] = '09'
        elif dims == [2, 2, 8]: b['part_id'] = '08' if b['x'] == 0 or b['y'] == 0 else '07'
        elif dims == [2, 2, 6]: b['part_id'] = '06' if b['x'] == 0 or b['y'] == 0 else '05'
        elif dims == [2, 2, 4]: b['part_id'] = '03' 
        elif dims == [2, 2, 2]: 
            is_bottom_corner = (b['z'] == 0) and (b['x'] == 0 or b['x'] == max_x) and (b['y'] == 0 or b['y'] == max_y)
            if is_bottom_corner: b['part_id'] = '01'
            else:                b['part_id'] = '02'

    return blocks_used, real_w, real_l, real_h

# =========================================================
# 🔌 3. กล่องจัดระเบียบสายไฟ (Cable Box)
# =========================================================
def generate_cable_box(w, l, h):
    blocks_used = []
    real_w, real_l, real_h = max(20, int(w)), max(12, int(l)), max(10, int(h))
    real_w += real_w % 2; real_l += real_l % 2; real_h += real_h % 2
    thick = 2

    def pack_block(start_x, end_x, start_y, end_y, start_z, target_h):
        if target_h <= 0 or start_x >= end_x or start_y >= end_y: return
        for z in range(0, target_h, 8):
            dz = min(8, target_h - z); dz += dz % 2; dz = min(dz, int(target_h - z))
            for x in range(start_x, end_x, 8):
                dx = min(8, end_x - x)
                for y in range(start_y, end_y, 8):
                    dy = min(8, end_y - y)
                    blocks_used.append({'type': get_btype(dx, dy, dz), 'color': BASE_COLOR, 'x': x, 'y': y, 'z': start_z + z, 'dx': dx, 'dy': dy, 'dz': dz})

    pack_block(0, real_w, 0, real_l, 0, thick)
    wall_h = real_h - (thick * 2)
    pack_block(0, real_w, 0, thick, thick, wall_h)
    pack_block(0, real_w, real_l - thick, real_l, thick, wall_h)

    mid_y = real_l // 2
    mid_y -= mid_y % 2
    slit_w = 4
    slit_start = mid_y - (slit_w // 2)
    slit_end = mid_y + (slit_w // 2)

    pack_block(0, thick, thick, slit_start, thick, wall_h)
    pack_block(0, thick, slit_end, real_l - thick, thick, wall_h)
    pack_block(real_w - thick, real_w, thick, slit_start, thick, wall_h)
    pack_block(real_w - thick, real_w, slit_end, real_l - thick, thick, wall_h)

    gap_size = 2
    lid_end_y = real_l - thick - gap_size
    pack_block(0, real_w, 0, lid_end_y, real_h - thick, thick)
    pack_block(0, thick, lid_end_y, real_l - thick, real_h - thick, thick)
    pack_block(real_w - thick, real_w, lid_end_y, real_l - thick, real_h - thick, thick)

    return blocks_used, real_w, real_l, real_h

# =========================================================
# 📱 4. แท่นวางโทรศัพท์/แท็บเล็ต (Device Stand)
# =========================================================
def generate_device_stand(w, l, h):
    blocks_used = []
    real_w = max(10, int(w)); real_w += real_w % 2
    real_l = max(10, int(l)); real_l += real_l % 2
    real_h = max(10, int(h)); real_h += real_h % 2
    thick = 2

    def pack_block(start_x, end_x, start_y, end_y, start_z, target_h):
        if target_h <= 0 or start_x >= end_x or start_y >= end_y: return
        for z in range(0, target_h, 8):
            dz = min(8, target_h - z); dz += dz % 2; dz = min(dz, int(target_h - z))
            for x in range(start_x, end_x, 8):
                dx = min(8, end_x - x)
                for y in range(start_y, end_y, 8):
                    dy = min(8, end_y - y)
                    blocks_used.append({'type': get_btype(dx, dy, dz), 'color': BASE_COLOR, 'x': x, 'y': y, 'z': start_z + z, 'dx': dx, 'dy': dy, 'dz': dz})

    side_width = (real_w - 4) // 2
    side_width -= side_width % 2
    if side_width < 2: side_width = 2
    hole_start = side_width
    hole_end = real_w - side_width
    gap_y = 4

    pack_block(0, hole_start, 0, gap_y, 0, thick)
    pack_block(hole_end, real_w, 0, gap_y, 0, thick)
    pack_block(0, real_w, gap_y, real_l, 0, thick)

    pack_block(0, hole_start, 0, 2, thick, 2)
    pack_block(hole_end, real_w, 0, 2, thick, 2)

    steps = (real_l - gap_y) // 2
    if steps < 1: steps = 1
    available_h = real_h - thick
    step_h = available_h // steps
    step_h -= step_h % 2
    if step_h <= 0: step_h = 2

    current_z = thick
    for i in range(steps):
        y_start = gap_y + (i * 2)
        y_end = real_l
        h_step = step_h
        if i == steps - 1:
            h_step = real_h - current_z
            h_step -= h_step % 2
        if h_step > 0 and y_start < y_end:
            pack_block(0, real_w, y_start, y_end, current_z, h_step)
            current_z += h_step

    return blocks_used, real_w, real_l, real_h

# =========================================================
# ✏️ 5. ที่จัดระเบียบเครื่องเขียน (Stationery Organizer)
# =========================================================
def generate_stationery_organizer(w, l, h):
    blocks_used = []
    real_w = max(16, int(w)); real_w += real_w % 2
    real_l = max(12, int(l)); real_l += real_l % 2
    real_h = max(10, int(h)); real_h += real_h % 2
    thick = 2

    def pack_block(start_x, end_x, start_y, end_y, start_z, target_h):
        if target_h <= 0 or start_x >= end_x or start_y >= end_y: return
        for z in range(0, target_h, 8):
            dz = min(8, target_h - z); dz += dz % 2; dz = min(dz, int(target_h - z))
            for x in range(start_x, end_x, 8):
                dx = min(8, end_x - x)
                for y in range(start_y, end_y, 8):
                    dy = min(8, end_y - y)
                    blocks_used.append({'type': get_btype(dx, dy, dz), 'color': BASE_COLOR, 'x': x, 'y': y, 'z': start_z + z, 'dx': dx, 'dy': dy, 'dz': dz})

    pack_block(0, real_w, 0, real_l, 0, thick)

    div_y = (real_l // 2) - ((real_l // 2) % 2)
    div_x = (real_w // 2) - ((real_w // 2) % 2)

    back_h = real_h - thick
    front_h = (real_h // 2) - ((real_h // 2) % 2)
    if front_h < 4: front_h = 4

    pack_block(0, thick, div_y, real_l, thick, back_h)
    pack_block(real_w - thick, real_w, div_y, real_l, thick, back_h)
    pack_block(thick, real_w - thick, real_l - thick, real_l, thick, back_h)
    pack_block(thick, real_w - thick, div_y, div_y + thick, thick, back_h)

    pack_block(0, thick, 0, div_y, thick, front_h)
    pack_block(real_w - thick, real_w, 0, div_y, thick, front_h)
    pack_block(thick, real_w - thick, 0, thick, thick, front_h)
    pack_block(div_x, div_x + thick, thick, div_y, thick, front_h)

    return blocks_used, real_w, real_l, real_h

# =========================================================
# 🎨 STL-based 3D Rendering Function (Returns Fig Object)
# =========================================================
def render_3d_model_with_stl(scene_parts, title, width, length, height, color_hex="#F8E6B7"):
    """Render 3D model using STL meshes and return fig object"""
    fig = go.Figure()
    
    all_x, all_y, all_z, all_i, all_j, all_k = [], [], [], [], [], []
    offset = 0
    
    for v_rot, _ in scene_parts:
        all_x.extend(v_rot[:, 0])
        all_y.extend(v_rot[:, 1])
        all_z.extend(v_rot[:, 2])
        
        num_tri = v_rot.shape[0] // 3
        all_i.extend(np.arange(0, 3*num_tri, 3) + offset)
        all_j.extend(np.arange(1, 3*num_tri, 3) + offset)
        all_k.extend(np.arange(2, 3*num_tri, 3) + offset)
        offset += v_rot.shape[0]
        
    if all_x:
        fig.add_trace(go.Mesh3d(
            x=all_x, y=all_y, z=all_z, 
            i=all_i, j=all_j, k=all_k, 
            color=color_hex, 
            flatshading=False,
            contour=dict(show=False),
            lighting=dict(ambient=0.5, diffuse=0.8, specular=0.5, roughness=0.1),
            lightposition=dict(x=1000, y=1000, z=1000)
        ))
        
    fig.update_layout(
        title=f"{title} | Size: {width}W x {length}D x {height}H (cm)",
        scene=dict(
            aspectmode='data',
            xaxis=dict(showbackground=False, visible=True, title='Width (cm)'),
            yaxis=dict(showbackground=False, visible=True, title='Depth (cm)'),
            zaxis=dict(showbackground=False, visible=True, title='Height (cm)')
        ),
        paper_bgcolor='white', plot_bgcolor='white', showlegend=False
    )
    
    return fig

# =========================================================
# 🎮 Master Controller (Updated for STL Logic)
# =========================================================
def build_furniture(item_type, **kwargs):
    item_type = item_type.lower()

    if item_type == 'table':
        w = kwargs.get('w', 32); l = kwargs.get('l', 20); h = kwargs.get('h', 16)
        blocks_data, w, l, h = generate_smart_tiled_shelf(w, l, h)
        title = "Smart Table"

    elif item_type == 'shoe_rack':
        w = kwargs.get('w', 16); l = kwargs.get('l', 16); h = kwargs.get('h', 46)
        has_walls = kwargs.get('has_walls', False)
        blocks_data, w, l, h = generate_shoe_rack(w, l, h, has_walls)
        wall_text = "Cabinet (with Walls)" if has_walls else "Open Rack"
        title = f"{wall_text} Shoe Rack"

    elif item_type == 'cable_box':
        w = kwargs.get('w', 32); l = kwargs.get('l', 14); h = kwargs.get('h', 14)
        blocks_data, w, l, h = generate_cable_box(w, l, h)
        title = "Cable Organizer Box"

    elif item_type == 'device_stand':
        w = kwargs.get('w', 10); l = kwargs.get('l', 12); h = kwargs.get('h', 14)
        blocks_data, w, l, h = generate_device_stand(w, l, h)
        title = "Phone/Tablet Stand"

    elif item_type == 'stationery':
        w = kwargs.get('w', 20); l = kwargs.get('l', 16); h = kwargs.get('h', 14)
        blocks_data, w, l, h = generate_stationery_organizer(w, l, h)
        title = "Stationery Organizer"

    elif item_type in ['shelf', 'shelves', 'ชั้น', 'ชั้นวาง', 'ชั้นวางหนังสือ', 'bookshelf']:
        w = kwargs.get('w', 80); l = kwargs.get('l', 32); h = kwargs.get('h', 96)
        has_walls = kwargs.get('has_walls', False)
        blocks_data, w, l, h = generate_shoe_rack(w, l, h, has_walls)  
        title = "Storage Shelf"

    elif item_type in ['chair', 'เก้าอี้']:
        w = kwargs.get('w', 40); l = kwargs.get('l', 40); h = kwargs.get('h', 80)
        blocks_data, w, l, h = generate_smart_tiled_shelf(w, l, h)  
        title = "Chair"

    elif item_type in ['cabinet', 'ตู้', 'locker']:
        w = kwargs.get('w', 80); l = kwargs.get('l', 40); h = kwargs.get('h', 120)
        has_walls = kwargs.get('has_walls', True)
        blocks_data, w, l, h = generate_shoe_rack(w, l, h, has_walls)
        title = "Storage Cabinet"

    elif item_type in ['desk', 'โต๊ะทำงาน', 'workspace']:
        w = kwargs.get('w', 120); l = kwargs.get('l', 60); h = kwargs.get('h', 80)
        blocks_data, w, l, h = generate_smart_tiled_shelf(w, l, h)
        title = "Desk"

    else:
        return None, None, None, None, None

    color_hex = kwargs.get('color', BASE_COLOR)
    
    # Build scene parts with STL logic
    scene_parts, type_counter = build_scene_parts(blocks_data, h, w, l)
    
    # Render with STL meshes
    fig = render_3d_model_with_stl(scene_parts, title, w, l, h, color_hex)
    
    # Convert type_counter to readable BOM
    bom = []
    total_pieces = 0
    total_weight_grams = 0.0  # NEW
    
    for part_id, count in sorted(type_counter.items()):
        part_name = STL_FILES.get(part_id, f'Part_{part_id}').replace('STL/', '').replace('.stl', '')
        bom.append({"type": part_name, "count": count})
        total_pieces += count
        total_weight_grams += count * PART_WEIGHTS.get(part_id, 0.0)  # NEW
    
    return fig, bom, total_pieces, total_weight_grams, (w, l, h)  # MODIFIED

# =========================================================
# 🌐 API Function for Web Integration
# =========================================================
def generate_model_from_requirements(requirements):
    try:
        product_type = requirements.get('product_type', 'table')
        width = requirements.get('width', 80)
        length = requirements.get('length', 32)
        height = requirements.get('height', 96)
        color = requirements.get('color', BASE_COLOR)
        special_features = requirements.get('special_features', [])
        has_walls = requirements.get('has_walls', 'walls' in special_features)
        
        # Debug: Print wall detection
        print(f"🔍 Debug: special_features = {special_features}")
        print(f"🔍 Debug: has_walls = {has_walls}")
        
        product_mapping = {
            'ชั้นวางรองเท้า': 'shoe_rack',
            'โต๊ะ': 'table',
            'กล่องจัดระเบียบสาย': 'cable_box',
            'แท่นวางโทรศัพท์': 'device_stand',
            'ที่จัดระเบียบเครื่องเขียน': 'stationery',
            'ชั้น': 'shelf',
            'ชั้นวาง': 'shelf',
            'ชั้นวางหนังสือ': 'shelf',
            'bookshelf': 'shelf',
            'shelves': 'shelf',
            'เก้าอี้': 'chair',
            'ตู้': 'cabinet',
            'locker': 'cabinet',
            'โต๊ะทำงาน': 'desk',
            'desk': 'desk',
            'workspace': 'desk'
        }
        
        if product_type in product_mapping:
            product_type = product_mapping[product_type]
        
        fig, bom, total_pieces, total_weight_grams, dimensions = build_furniture( # MODIFIED
            product_type,
            w=width,
            l=length, 
            h=height,
            color=color,
            has_walls=has_walls # ส่งค่า has_walls ลงไปตอน build
        )
        
        if fig is None:
            return None
            
        plotly_json = fig.to_json()
        
        return {
            "status": "success",
            "plotly_json": json.loads(plotly_json),
            "bom": bom,
            "total_pieces": total_pieces,
            "total_weight_grams": total_weight_grams, # NEW
            "dimensions": {
                "width": dimensions[0],
                "length": dimensions[1], 
                "height": dimensions[2]
            },
            "product_type": product_type,
            "color": color
        }
        
    except Exception as e:
        print(f"Error generating model: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

if __name__ == "__main__":
    fig, bom, pieces, weight, dims = build_furniture('shoe_rack', w=80, l=32, h=96, color="#0000FF") # MODIFIED
    if fig:
        print(f"Generated model with {pieces} pieces (Weight: {weight:.2f}g)") # MODIFIED
        fig.show()
    else:
        print("Failed to generate model")