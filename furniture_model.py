import os
import sys
import json
import numpy as np
import plotly.graph_objects as go
from collections import defaultdict

# =========================================================
# 🎨 Global Configuration - Real Brick STL Logic
# =========================================================
BASE_COLOR = '#F8E6B7'
EDGE_COLOR = '#222222'

# STL Files and Part Weights (consistent across all modules)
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
    '01': 4.39, '02': 6.17, '03': 8.70, '04': 9.76,
    '05': 12.79, '06': 13.22, '07': 16.14, '08': 16.57,
    '09': 40.45, '10': 51.24
}

# =========================================================
# 🎮 Router: Import Specific Real Brick Logic
# =========================================================

def build_simple_scene_parts(blocks_used):
    """Convert simple blocks_used into scene_parts format expected by Plotly"""
    import numpy as np
    from collections import defaultdict
    scene_parts = []
    type_counter = defaultdict(int)
    
    for b in blocks_used:
        # Map dimensions to part_id for BOM and weights
        dims = sorted([b['dx'], b['dy'], b['dz']])
        if dims == [2, 8, 8]: part_id = '10'
        elif dims == [2, 6, 8]: part_id = '09'
        elif dims == [2, 2, 8]: part_id = '08'
        elif dims == [2, 2, 6]: part_id = '06'
        elif dims == [2, 2, 4]: part_id = '03'
        elif dims == [2, 2, 2]: part_id = '01'
        else: part_id = '01'

        x, y, z = b['x']*10, b['y']*10, b['z']*10
        dx, dy, dz = b['dx']*10, b['dy']*10, b['dz']*10

        # Create 12 triangles (36 vertices) for a box
        corners = [
            [x, y, z], [x+dx, y, z], [x+dx, y+dy, z], [x, y+dy, z],
            [x, y, z+dz], [x+dx, y, z+dz], [x+dx, y+dy, z+dz], [x, y+dy, z+dz]
        ]
        triangles = [
            [0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7], 
            [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], 
            [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]
        ]

        box_verts = []
        for tri in triangles:
            box_verts.extend([corners[tri[0]], corners[tri[1]], corners[tri[2]]])

        scene_parts.append((np.array(box_verts), part_id))
        type_counter[part_id] += 1

    return scene_parts, type_counter

def build_table(w, l, h, color):
    """Route to Table Real Brick logic"""
    sys.path.append(os.path.join(os.path.dirname(__file__), 'Model_Brickit_Real_brick'))
    from Model_Table_Real_Brick import generate_smart_tiled_shelf, build_scene_parts as table_build_scene
    blocks_data, real_w, real_l, real_h = generate_smart_tiled_shelf(w, l, h)
    scene_parts, type_counter = table_build_scene(blocks_data, real_h, real_w, real_l)
    return scene_parts, type_counter, real_w, real_l, real_h, "Smart Table"

def build_shoe_rack(w, l, h, has_walls, color):
    """Route to Shoe Rack Real Brick logic"""
    sys.path.append(os.path.join(os.path.dirname(__file__), 'Model_Brickit_Real_brick'))
    from Model_Shoerack_Real_Brick import generate_shoe_rack as shoe_rack_gen, build_scene_parts as shoe_build_scene
    blocks_data, real_w, real_l, real_h = shoe_rack_gen(w, l, h, has_walls)
    scene_parts, type_counter = shoe_build_scene(blocks_data, real_h)
    wall_text = "Cabinet (with Walls)" if has_walls else "Open Rack"
    return scene_parts, type_counter, real_w, real_l, real_h, f"{wall_text} Shoe Rack"

def build_cable_box(w, l, h, color):
    """Route to Cable Box Real Brick logic"""
    sys.path.append(os.path.join(os.path.dirname(__file__), 'Model_Brickit_Real_brick'))
    from Model_OrganizerBox import generate_cable_box as cable_box_gen
    blocks_data, real_w, real_l, real_h = cable_box_gen(w, l, h)
    scene_parts, type_counter = build_simple_scene_parts(blocks_data)
    return scene_parts, type_counter, real_w, real_l, real_h, "Cable Organizer Box"

def build_device_stand(w, l, h, color):
    """Route to Device Stand Real Brick logic"""
    sys.path.append(os.path.join(os.path.dirname(__file__), 'Model_Brickit_Real_brick'))
    from Model_MobileStand import generate_device_stand as device_stand_gen
    blocks_data, real_w, real_l, real_h = device_stand_gen(w, l, h)
    scene_parts, type_counter = build_simple_scene_parts(blocks_data)
    return scene_parts, type_counter, real_w, real_l, real_h, "Phone/Tablet Stand"

def build_stationery_organizer(w, l, h, color):
    """Route to Stationery Organizer Real Brick logic"""
    sys.path.append(os.path.join(os.path.dirname(__file__), 'Model_Brickit_Real_brick'))
    from Model_STATIONERY_ORGANIZER import generate_stationery_organizer as stationery_gen
    blocks_data, real_w, real_l, real_h = stationery_gen(w, l, h)
    scene_parts, type_counter = build_simple_scene_parts(blocks_data)
    return scene_parts, type_counter, real_w, real_l, real_h, "Stationery Organizer"

# =========================================================
# 🎨 Unified STL Rendering Function (with improvements)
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
# 🎮 Master Controller (Router to Real Brick Logic)
# =========================================================
def build_furniture(item_type, **kwargs):
    item_type = item_type.lower()
    color_hex = kwargs.get('color', BASE_COLOR)

    # Route to specific Real Brick logic
    if item_type == 'table':
        scene_parts, type_counter, w, l, h, title = build_table(
            kwargs.get('w', 32), kwargs.get('l', 20), kwargs.get('h', 16), color_hex
        )
    elif item_type == 'shoe_rack':
        scene_parts, type_counter, w, l, h, title = build_shoe_rack(
            kwargs.get('w', 16), kwargs.get('l', 16), kwargs.get('h', 46),
            kwargs.get('has_walls', False), color_hex
        )
    elif item_type == 'cable_box':
        scene_parts, type_counter, w, l, h, title = build_cable_box(
            kwargs.get('w', 32), kwargs.get('l', 14), kwargs.get('h', 14), color_hex
        )
    elif item_type == 'device_stand':
        scene_parts, type_counter, w, l, h, title = build_device_stand(
            kwargs.get('w', 10), kwargs.get('l', 12), kwargs.get('h', 14), color_hex
        )
    elif item_type == 'stationery':
        scene_parts, type_counter, w, l, h, title = build_stationery_organizer(
            kwargs.get('w', 20), kwargs.get('l', 16), kwargs.get('h', 14), color_hex
        )
    elif item_type in ['shelf', 'shelves', 'ชั้น', 'ชั้นวาง', 'ชั้นวางหนังสือ', 'bookshelf']:
        scene_parts, type_counter, w, l, h, title = build_shoe_rack(
            kwargs.get('w', 80), kwargs.get('l', 32), kwargs.get('h', 96),
            kwargs.get('has_walls', False), color_hex
        )
        title = "Storage Shelf"
    elif item_type in ['chair', 'เก้าอี้']:
        scene_parts, type_counter, w, l, h, title = build_table(
            kwargs.get('w', 40), kwargs.get('l', 40), kwargs.get('h', 80), color_hex
        )
        title = "Chair"
    elif item_type in ['cabinet', 'ตู้', 'locker']:
        scene_parts, type_counter, w, l, h, title = build_shoe_rack(
            kwargs.get('w', 80), kwargs.get('l', 40), kwargs.get('h', 120),
            kwargs.get('has_walls', True), color_hex
        )
        title = "Storage Cabinet"
    elif item_type in ['desk', 'โต๊ะทำงาน', 'workspace']:
        scene_parts, type_counter, w, l, h, title = build_table(
            kwargs.get('w', 120), kwargs.get('l', 60), kwargs.get('h', 80), color_hex
        )
        title = "Desk"
    else:
        return None, None, None, None, None

    # Render with STL meshes
    fig = render_3d_model_with_stl(scene_parts, title, w, l, h, color_hex)
    
    # Convert type_counter to readable BOM and calculate weight
    bom = []
    total_pieces = 0
    total_weight_grams = 0.0
    
    for part_id, count in sorted(type_counter.items()):
        part_name = STL_FILES.get(part_id, f'Part_{part_id}').replace('STL/', '').replace('.stl', '')
        bom.append({"type": part_name, "count": count})
        total_pieces += count
        total_weight_grams += count * PART_WEIGHTS.get(part_id, 0.0)
    
    return fig, bom, total_pieces, total_weight_grams, (w, l, h)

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
        
        fig, bom, total_pieces, total_weight_grams, dimensions = build_furniture(
            product_type,
            w=width,
            l=length, 
            h=height,
            color=color,
            has_walls=has_walls
        )
        
        if fig is None:
            return None
            
        plotly_json = fig.to_json()
        
        return {
            "status": "success",
            "plotly_json": json.loads(plotly_json),
            "bom": bom,
            "total_pieces": total_pieces,
            "total_weight_grams": total_weight_grams,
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
    fig, bom, pieces, weight, dims = build_furniture('shoe_rack', w=80, l=32, h=96, color="#0000FF")
    if fig:
        print(f"Generated model with {pieces} pieces (Weight: {weight:.2f}g)")
        fig.show()
    else:
        print("Failed to generate model")
