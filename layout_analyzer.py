from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LayoutAnalyzer:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.layout_types = {
            'title': '标题',
            'paragraph': '段落',
            'table': '表格',
            'list': '列表',
            'image': '图片',
            'signature': '签名',
            'header': '页眉',
            'footer': '页脚',
            'stamp': '印章'
        }
        
        logger.info("LayoutAnalyzer initialized")
    
    def analyze_layout(self, ocr_result: Dict[str, Any], 
                     image: Optional[Image.Image] = None) -> Dict[str, Any]:
        layout_elements = []
        
        if 'layout' in ocr_result:
            layout_elements = self._analyze_from_ocr_layout(ocr_result['layout'])
        elif 'details' in ocr_result and 'boxes' in ocr_result['details']:
            layout_elements = self._analyze_from_boxes(
                ocr_result['details']['texts'],
                ocr_result['details']['boxes'],
                ocr_result['details'].get('confidences', [])
            )
        else:
            layout_elements = self._analyze_from_text(ocr_result.get('text', ''))
        
        layout_elements = self._merge_adjacent_elements(layout_elements)
        layout_elements = self._classify_elements(layout_elements)
        
        structure = self._extract_structure(layout_elements)
        
        return {
            'elements': layout_elements,
            'structure': structure,
            'statistics': self._compute_statistics(layout_elements)
        }
    
    def _analyze_from_ocr_layout(self, layout_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        elements = []
        
        for item in layout_data:
            element = {
                'text': item.get('text', ''),
                'confidence': item.get('confidence', 0.0),
                'box': item.get('box', []),
                'position': item.get('position', {}),
                'type': 'unknown'
            }
            elements.append(element)
        
        return elements
    
    def _analyze_from_boxes(self, texts: List[str], boxes: List[List[float]],
                          confidences: List[float]) -> List[Dict[str, Any]]:
        elements = []
        
        for i, (text, box, confidence) in enumerate(zip(texts, boxes, confidences)):
            position = self._calculate_position(box)
            
            element = {
                'text': text,
                'confidence': confidence,
                'box': box,
                'position': position,
                'type': 'unknown'
            }
            elements.append(element)
        
        return elements
    
    def _analyze_from_text(self, text: str) -> List[Dict[str, Any]]:
        elements = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            if line.strip():
                element = {
                    'text': line.strip(),
                    'confidence': 1.0,
                    'box': [],
                    'position': {'y': i * 20, 'x': 0, 'width': len(line) * 10, 'height': 20},
                    'type': 'unknown'
                }
                elements.append(element)
        
        return elements
    
    def _calculate_position(self, box: List[List[float]]) -> Dict[str, float]:
        if not box or len(box) < 4:
            return {'x': 0, 'y': 0, 'width': 0, 'height': 0}
        
        x_coords = [point[0] for point in box]
        y_coords = [point[1] for point in box]
        
        return {
            'x': min(x_coords),
            'y': min(y_coords),
            'width': max(x_coords) - min(x_coords),
            'height': max(y_coords) - min(y_coords)
        }
    
    def _merge_adjacent_elements(self, elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not elements:
            return elements
        
        merged = [elements[0]]
        
        for current in elements[1:]:
            last = merged[-1]
            
            if self._is_adjacent(last, current):
                merged[-1] = self._merge_two_elements(last, current)
            else:
                merged.append(current)
        
        return merged
    
    def _is_adjacent(self, elem1: Dict[str, Any], elem2: Dict[str, Any],
                    threshold: float = 20.0) -> bool:
        pos1 = elem1.get('position', {})
        pos2 = elem2.get('position', {})
        
        y1 = pos1.get('y', 0) + pos1.get('height', 0)
        y2 = pos2.get('y', 0)
        
        return abs(y2 - y1) < threshold
    
    def _merge_two_elements(self, elem1: Dict[str, Any], 
                          elem2: Dict[str, Any]) -> Dict[str, Any]:
        pos1 = elem1.get('position', {})
        pos2 = elem2.get('position', {})
        
        merged_text = elem1['text'] + ' ' + elem2['text']
        merged_confidence = (elem1['confidence'] + elem2['confidence']) / 2
        
        merged_position = {
            'x': min(pos1.get('x', 0), pos2.get('x', 0)),
            'y': min(pos1.get('y', 0), pos2.get('y', 0)),
            'width': max(
                pos1.get('x', 0) + pos1.get('width', 0),
                pos2.get('x', 0) + pos2.get('width', 0)
            ) - min(pos1.get('x', 0), pos2.get('x', 0)),
            'height': pos2.get('y', 0) + pos2.get('height', 0) - pos1.get('y', 0)
        }
        
        return {
            'text': merged_text,
            'confidence': merged_confidence,
            'box': [],
            'position': merged_position,
            'type': 'unknown'
        }
    
    def _classify_elements(self, elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        for element in elements:
            element['type'] = self._classify_single_element(element)
        
        return elements
    
    def _classify_single_element(self, element: Dict[str, Any]) -> str:
        text = element.get('text', '').strip()
        position = element.get('position', {})
        
        if not text:
            return 'unknown'
        
        if self._is_title(text, position):
            return 'title'
        elif self._is_table(text, position):
            return 'table'
        elif self._is_list(text):
            return 'list'
        elif self._is_signature(text):
            return 'signature'
        elif self._is_stamp(text):
            return 'stamp'
        elif self._is_header(text, position):
            return 'header'
        elif self._is_footer(text, position):
            return 'footer'
        elif self._is_image(text):
            return 'image'
        else:
            return 'paragraph'
    
    def _is_title(self, text: str, position: Dict[str, Any]) -> bool:
        if len(text) < 2 or len(text) > 50:
            return False
        
        y = position.get('y', 0)
        if y > 100:
            return False
        
        title_keywords = ['第', '章', '节', '一、', '二、', '三、', '1.', '2.', '3.']
        return any(keyword in text for keyword in title_keywords)
    
    def _is_table(self, text: str, position: Dict[str, Any]) -> bool:
        table_indicators = ['|', '┌', '┬', '┐', '├', '┼', '┤', '└', '┴', '┘']
        return any(indicator in text for indicator in table_indicators)
    
    def _is_list(self, text: str) -> bool:
        list_patterns = ['•', '○', '●', '1)', '2)', '3)', '-', '*']
        return text.strip().startswith(tuple(list_patterns))
    
    def _is_signature(self, text: str) -> bool:
        signature_keywords = ['签字', '签名', '签署', '日期', '年', '月', '日']
        return any(keyword in text for keyword in signature_keywords)
    
    def _is_stamp(self, text: str) -> bool:
        stamp_keywords = ['印章', '公章', '专用章', '公司章']
        return any(keyword in text for keyword in stamp_keywords)
    
    def _is_header(self, text: str, position: Dict[str, Any]) -> bool:
        y = position.get('y', 0)
        return y < 50 and len(text) < 100
    
    def _is_footer(self, text: str, position: Dict[str, Any]) -> bool:
        footer_keywords = ['页', '共', '第', '页码']
        return any(keyword in text for keyword in footer_keywords)
    
    def _is_image(self, text: str) -> bool:
        image_keywords = ['图片', '图像', '照片', '示意图', '图']
        return any(keyword in text for keyword in image_keywords)
    
    def _extract_structure(self, elements: List[Dict[str, Any]]) -> Dict[str, Any]:
        structure = {
            'titles': [],
            'tables': [],
            'lists': [],
            'paragraphs': [],
            'signatures': [],
            'stamps': []
        }
        
        for element in elements:
            elem_type = element.get('type', 'unknown')
            
            if elem_type == 'title':
                structure['titles'].append(element)
            elif elem_type == 'table':
                structure['tables'].append(element)
            elif elem_type == 'list':
                structure['lists'].append(element)
            elif elem_type == 'paragraph':
                structure['paragraphs'].append(element)
            elif elem_type == 'signature':
                structure['signatures'].append(element)
            elif elem_type == 'stamp':
                structure['stamps'].append(element)
        
        return structure
    
    def _compute_statistics(self, elements: List[Dict[str, Any]]) -> Dict[str, Any]:
        type_counts = {}
        total_confidence = 0.0
        
        for element in elements:
            elem_type = element.get('type', 'unknown')
            type_counts[elem_type] = type_counts.get(elem_type, 0) + 1
            total_confidence += element.get('confidence', 0.0)
        
        avg_confidence = total_confidence / len(elements) if elements else 0.0
        
        return {
            'total_elements': len(elements),
            'type_distribution': type_counts,
            'average_confidence': avg_confidence
        }
    
    def extract_tables(self, layout_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        structure = layout_result.get('structure', {})
        table_elements = structure.get('tables', [])
        
        tables = []
        current_table = None
        
        for element in table_elements:
            if current_table is None:
                current_table = {
                    'rows': [],
                    'headers': [],
                    'data': []
                }
            
            row = self._parse_table_row(element['text'])
            current_table['rows'].append(row)
            
            if len(current_table['rows']) == 1:
                current_table['headers'] = row
            else:
                current_table['data'].append(row)
        
        if current_table:
            tables.append(current_table)
        
        return tables
    
    def _parse_table_row(self, text: str) -> List[str]:
        separators = ['|', '\t', '  ']
        
        for sep in separators:
            if sep in text:
                return [cell.strip() for cell in text.split(sep) if cell.strip()]
        
        return [text.strip()]
    
    def extract_key_areas(self, layout_result: Dict[str, Any],
                        area_types: List[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        if area_types is None:
            area_types = ['title', 'table', 'signature', 'stamp']
        
        structure = layout_result.get('structure', {})
        key_areas = {}
        
        for area_type in area_types:
            if area_type in structure:
                key_areas[area_type] = structure[area_type]
        
        return key_areas


if __name__ == "__main__":
    analyzer = LayoutAnalyzer()
    
    test_ocr_result = {
        'text': '合同标题\n\n甲方：张三\n乙方：李四\n\n1. 服务内容\n2. 服务期限\n\n签字：_________ 日期：______',
        'details': {
            'texts': ['合同标题', '甲方：张三', '乙方：李四', '1. 服务内容', '2. 服务期限', '签字：_________ 日期：______'],
            'boxes': [[(10, 10), (200, 10), (200, 30), (10, 30)]],
            'confidences': [0.95, 0.92, 0.91, 0.88, 0.87, 0.85]
        }
    }
    
    layout_result = analyzer.analyze_layout(test_ocr_result)
    
    print(f"Layout Analysis Result:")
    print(f"  Total elements: {layout_result['statistics']['total_elements']}")
    print(f"  Type distribution: {layout_result['statistics']['type_distribution']}")
    print(f"  Structure: {layout_result['structure']}")