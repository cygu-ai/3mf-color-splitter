import os
import zipfile
import xml.etree.ElementTree as ET
import shutil
import json
from pathlib import Path
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class ThreeMFColorSplitter:
    """Split 3MF files by color into separate files"""
    
    NAMESPACES = {
        '': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
        'p': 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
        'slic3rpe': 'http://schemas.slic3r.org/3mf/2017/06',
    }
    
    def __init__(self, input_path: str, output_dir: str):
        self.input_path = input_path
        self.output_dir = output_dir
        self.temp_extract_dir = None
        self.colors = {}
        self.color_mapping = {}
        
    def extract_3mf(self) -> str:
        """Extract 3MF file (ZIP) to temporary directory"""
        self.temp_extract_dir = os.path.join(
            os.path.dirname(self.input_path), 
            f"_temp_{Path(self.input_path).stem}"
        )
        
        if os.path.exists(self.temp_extract_dir):
            shutil.rmtree(self.temp_extract_dir)
        
        with zipfile.ZipFile(self.input_path, 'r') as zip_ref:
            zip_ref.extractall(self.temp_extract_dir)
        
        logger.info(f"Extracted 3MF to {self.temp_extract_dir}")
        return self.temp_extract_dir
    
    def parse_colors_from_model(self, model_path: str) -> Dict:
        """Extract color information from model files"""
        colors = {}
        
        try:
            tree = ET.parse(model_path)
            root = tree.getroot()
            
            # Register namespaces
            for prefix, uri in self.NAMESPACES.items():
                ET.register_namespace(prefix if prefix else 'default', uri)
            
            # Find all metadata and resources
            for elem in root.iter():
                tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
                
                # Look for color attributes
                if 'color' in elem.attrib.lower() or 'p:color' in elem.attrib:
                    color = elem.attrib.get('p:color') or elem.attrib.get('color')
                    if color:
                        colors[elem.get('id') or elem.get('p:id')] = color
        
        except Exception as e:
            logger.warning(f"Error parsing colors from {model_path}: {e}")
        
        return colors
    
    def extract_colors(self) -> Dict[str, List[str]]:
        """Extract all colors from the 3MF file"""
        color_to_objects = {}
        
        # Parse main model file
        main_model = os.path.join(self.temp_extract_dir, '3D', '3dmodel.model')
        if os.path.exists(main_model):
            tree = ET.parse(main_model)
            root = tree.getroot()
            
            # Register namespaces
            for prefix, uri in self.NAMESPACES.items():
                ET.register_namespace(prefix if prefix else 'default', uri)
            
            # Extract colors from build items and resources
            for item in root.iter():
                tag = item.tag.split('}')[-1] if '}' in item.tag else item.tag
                
                # Check for color in build items
                if tag == 'item':
                    color = item.attrib.get('{%s}color' % self.NAMESPACES['p'])
                    if not color:
                        color = item.attrib.get('p:color')
                    
                    object_id = item.get('objectid')
                    
                    if color:
                        # Normalize color (remove # if present)
                        color = color.lstrip('#').upper()
                        if color not in color_to_objects:
                            color_to_objects[color] = []
                        if object_id:
                            color_to_objects[color].append(object_id)
        
        # If no colors found in items, assign default colors
        if not color_to_objects:
            color_to_objects = self._assign_default_colors(main_model)
        
        self.color_mapping = color_to_objects
        logger.info(f"Found {len(color_to_objects)} color groups")
        
        return color_to_objects
    
    def _assign_default_colors(self, model_path: str) -> Dict[str, List[str]]:
        """Assign default colors if none found"""
        default_colors = {
            'FF0000': [],  # Red
            '00FF00': [],  # Green
            '0000FF': [],  # Blue
            'FFFF00': [],  # Yellow
            'FF00FF': [],  # Magenta
            '00FFFF': [],  # Cyan
        }
        
        tree = ET.parse(model_path)
        root = tree.getroot()
        
        color_index = 0
        for item in root.iter():
            tag = item.tag.split('}')[-1] if '}' in item.tag else item.tag
            if tag == 'item':
                object_id = item.get('objectid')
                if object_id:
                    color_key = list(default_colors.keys())[color_index % len(default_colors)]
                    default_colors[color_key].append(object_id)
                    color_index += 1
        
        return {k: v for k, v in default_colors.items() if v}
    
    def create_color_3mf(self, color: str, object_ids: List[str], output_path: str):
        """Create a new 3MF file containing only objects of specified color"""
        main_model = os.path.join(self.temp_extract_dir, '3D', '3dmodel.model')
        tree = ET.parse(main_model)
        root = tree.getroot()
        
        # Register namespaces
        for prefix, uri in self.NAMESPACES.items():
            ET.register_namespace(prefix if prefix else 'default', uri)
        
        # Filter build items to only include this color
        build = root.find('.//{{{}}}build'.format(self.NAMESPACES['']))
        if build is None:
            build = root.find('build')
        
        if build is not None:
            items_to_remove = []
            for item in build.iter():
                tag = item.tag.split('}')[-1] if '}' in item.tag else item.tag
                if tag == 'item':
                    object_id = item.get('objectid')
                    if object_id not in object_ids:
                        items_to_remove.append(item)
            
            for item in items_to_remove:
                build.remove(item)
        
        # Save modified model
        temp_model_path = os.path.join(os.path.dirname(output_path), 'temp_model.model')
        tree.write(temp_model_path, encoding='utf-8', xml_declaration=True)
        
        # Create new 3MF (ZIP)
        self._create_3mf_zip(output_path, temp_model_path)
        
        # Clean up temp model
        if os.path.exists(temp_model_path):
            os.remove(temp_model_path)
    
    def _create_3mf_zip(self, output_path: str, modified_model_path: str):
        """Create 3MF ZIP file with modified model"""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Copy [Content_Types].xml
            content_types = os.path.join(self.temp_extract_dir, '[Content_Types].xml')
            if os.path.exists(content_types):
                zipf.write(content_types, '[Content_Types].xml')
            
            # Copy _rels directory
            rels_dir = os.path.join(self.temp_extract_dir, '_rels')
            if os.path.exists(rels_dir):
                for file in os.listdir(rels_dir):
                    file_path = os.path.join(rels_dir, file)
                    zipf.write(file_path, f'_rels/{file}')
            
            # Copy Metadata directory if exists
            metadata_dir = os.path.join(self.temp_extract_dir, 'Metadata')
            if os.path.exists(metadata_dir):
                for file in os.listdir(metadata_dir):
                    file_path = os.path.join(metadata_dir, file)
                    zipf.write(file_path, f'Metadata/{file}')
            
            # Copy modified 3D model
            zipf.write(modified_model_path, '3D/3dmodel.model')
            
            # Copy all object models
            objects_dir = os.path.join(self.temp_extract_dir, '3D', 'Objects')
            if os.path.exists(objects_dir):
                for file in os.listdir(objects_dir):
                    file_path = os.path.join(objects_dir, file)
                    if os.path.isfile(file_path):
                        zipf.write(file_path, f'3D/Objects/{file}')
    
    def split_by_color(self) -> Dict:
        """Main method to split 3MF by color"""
        try:
            # Step 1: Extract
            self.extract_3mf()
            
            # Step 2: Extract colors
            color_mapping = self.extract_colors()
            
            # Step 3: Create color-specific 3MF files
            output_files = {}
            for color, object_ids in color_mapping.items():
                if object_ids:
                    color_name = self._color_to_name(color)
                    output_filename = f"Majoras_Mask_{color_name}_{color}.3mf"
                    output_path = os.path.join(self.output_dir, output_filename)
                    
                    self.create_color_3mf(color, object_ids, output_path)
                    output_files[color] = {
                        'filename': output_filename,
                        'path': output_path,
                        'color': color,
                        'objects': object_ids
                    }
                    logger.info(f"Created {output_filename}")
            
            # Cleanup
            if self.temp_extract_dir and os.path.exists(self.temp_extract_dir):
                shutil.rmtree(self.temp_extract_dir)
            
            return {
                'success': True,
                'total_colors': len(output_files),
                'files': output_files
            }
        
        except Exception as e:
            logger.error(f"Error splitting 3MF: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def _color_to_name(hex_color: str) -> str:
        """Convert hex color to name"""
        color_names = {
            'FF0000': 'Red',
            '00FF00': 'Green',
            '0000FF': 'Blue',
            'FFFF00': 'Yellow',
            'FF00FF': 'Magenta',
            '00FFFF': 'Cyan',
            '000000': 'Black',
            'FFFFFF': 'White',
            'FFA500': 'Orange',
            '800080': 'Purple',
        }
        
        hex_color = hex_color.upper().lstrip('#')
        
        if hex_color in color_names:
            return color_names[hex_color]
        
        # If not in predefined, try to approximate
        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            
            if r > g and r > b:
                return 'Red'
            elif g > r and g > b:
                return 'Green'
            elif b > r and b > g:
                return 'Blue'
            else:
                return 'Mixed'
        except:
            return 'Unknown'
