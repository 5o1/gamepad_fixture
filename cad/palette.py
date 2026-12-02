"""Authoritative fixture color reference shared by manufacturing and URDF."""
import json
from pathlib import Path
PALETTE_PATH=Path(__file__).resolve().parents[1]/'config/colors.json'

def load_palette(path=PALETTE_PATH):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def rgb(hex_color):
    return tuple(int(hex_color[i:i+2],16) for i in (1,3,5))

def rgba(hex_color):
    return tuple(v/255 for v in rgb(hex_color))+(1.,)

def part_color(palette,name,is_printed,purpose="print"):
    if is_printed:
        return dict(name=palette['printed_parts'][name]['name'], **palette['printed_parts'][name][purpose])
    # A purchased part with a specified physical finish (v3.5.1: black anodized plate) overrides the neutral gray.
    return palette.get('purchased_part_finishes', {}).get(name, palette['purchased_parts'])

# Tiny prints that ship on one Gunpla-style runner and are broken off at assembly (owner, 2026-12-02).
# The runner file replaces their separate STL files in the print order; their STEP files stay per part.
RUNNERS={'slider_contact_blocks_runner':('slider_contact_block_L','slider_contact_block_R')}

def runner_of(name):
    return next((r for r,parts in RUNNERS.items() if name in parts),None)

def order_filename(palette,name,suffix='.stl'):
    """File to send to the printing center for a printed part: its own file, or the runner that carries it."""
    r=runner_of(name)
    if r is None:return print_filename(palette,name,suffix)
    colors={tuple(sorted(palette['printed_parts'][p]['print'].items())) for p in RUNNERS[r]}
    assert len(colors)==1,'parts on one runner must share a print color'
    color=palette['printed_parts'][RUNNERS[r][0]]['print']
    return f"{r}_{palette['printing_material']}_{color['filename_color']}_{color['supplier_color_code']}{suffix}"

def print_filename(palette,name,suffix='.stl'):
    color=palette['printed_parts'][name]['print']
    return f"{name}_{palette['printing_material']}_{color['filename_color']}_{color['supplier_color_code']}{suffix}"
