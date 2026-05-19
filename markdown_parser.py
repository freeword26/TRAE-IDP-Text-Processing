from typing import List, Dict, Any, Optional
import re
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MarkdownParser:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.element_types = {
            'FRONTMATTER': '元数据',
            'HEADING': '标题',
            'PARAGRAPH': '段落',
            'LIST': '列表',
            'TABLE': '表格',
            'CODE_BLOCK': '代码块',
            'BLOCKQUOTE': '引用块',
            'HORIZONTAL_RULE': '分隔线',
            'LINK': '链接',
            'IMAGE': '图片',
            'TAG': '标签'
        }
        
        self._initialize_patterns()
        
        logger.info("MarkdownParser initialized")
    
    def _initialize_patterns(self):
        self.patterns = {
            'FRONTMATTER': r'^---\s*\n(.*?)\n---\s*\n',
            'HEADING': r'^(#{1,6})\s+(.+)$',
            'LIST_ITEM': r'^(\s*)([-*+]|\d+\.)\s+(.+)$',
            'CODE_BLOCK': r'^```(\w*)\n(.*?)\n```',
            'BLOCKQUOTE': r'^>\s+(.+)$',
            'HORIZONTAL_RULE': r'^[-*_]{3,}\s*$',
            'LINK': r'\[([^\]]+)\]\(([^)]+)\)',
            'IMAGE': r'!\[([^\]]*)\]\(([^)]+)\)',
            'TAG': r'#(\w+)'
        }
    
    def parse(self, document_path: str) -> Dict[str, Any]:
        try:
            with open(document_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            result = {
                'document_path': document_path,
                'document_name': Path(document_path).name,
                'content': content,
                'elements': [],
                'metadata': {},
                'structure': {
                    'headings': [],
                    'lists': [],
                    'tables': [],
                    'code_blocks': [],
                    'blockquotes': []
                },
                'statistics': {
                    'total_elements': 0,
                    'element_counts': {},
                    'word_count': 0,
                    'line_count': 0
                }
            }
            
            self._parse_frontmatter(content, result)
            self._parse_elements(content, result)
            self._calculate_statistics(content, result)
            
            logger.info(f"Successfully parsed document: {document_path}")
            return result
            
        except Exception as e:
            logger.error(f"Error parsing document {document_path}: {e}")
            return {
                'document_path': document_path,
                'status': 'error',
                'error': str(e)
            }
    
    def _parse_frontmatter(self, content: str, result: Dict[str, Any]):
        match = re.match(self.patterns['FRONTMATTER'], content, re.DOTALL)
        if match:
            try:
                frontmatter_text = match.group(1)
                metadata = self._parse_simple_frontmatter(frontmatter_text)
                result['metadata'] = metadata or {}
                
                element = {
                    'type': 'FRONTMATTER',
                    'text': frontmatter_text,
                    'metadata': metadata,
                    'line_start': 1,
                    'line_end': frontmatter_text.count('\n') + 3
                }
                result['elements'].append(element)
                result['statistics']['element_counts']['FRONTMATTER'] = result['statistics']['element_counts'].get('FRONTMATTER', 0) + 1
                
                logger.debug(f"Found frontmatter with {len(metadata)} fields")
            except Exception as e:
                logger.warning(f"Error parsing frontmatter: {e}")
    
    def _parse_simple_frontmatter(self, frontmatter_text: str) -> Dict[str, Any]:
        metadata = {}
        lines = frontmatter_text.split('\n')
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                if value.startswith('[') and value.endswith(']'):
                    value = [item.strip() for item in value[1:-1].split(',')]
                elif value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                
                metadata[key] = value
        
        return metadata
    
    def _parse_elements(self, content: str, result: Dict[str, Any]):
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            heading_match = re.match(self.patterns['HEADING'], line)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2)
                
                element = {
                    'type': 'HEADING',
                    'level': level,
                    'text': text,
                    'line_number': i + 1
                }
                result['elements'].append(element)
                result['structure']['headings'].append(element)
                result['statistics']['element_counts']['HEADING'] = result['statistics']['element_counts'].get('HEADING', 0) + 1
                
                i += 1
                continue
            
            list_match = re.match(self.patterns['LIST_ITEM'], line)
            if list_match:
                indent = len(list_match.group(1))
                marker = list_match.group(2)
                text = list_match.group(3)
                
                element = {
                    'type': 'LIST_ITEM',
                    'indent': indent,
                    'marker': marker,
                    'text': text,
                    'line_number': i + 1
                }
                result['elements'].append(element)
                result['statistics']['element_counts']['LIST_ITEM'] = result['statistics']['element_counts'].get('LIST_ITEM', 0) + 1
                
                i += 1
                continue
            
            code_block_match = re.match(self.patterns['CODE_BLOCK'], line)
            if code_block_match:
                language = code_block_match.group(1)
                code_lines = [code_block_match.group(2)]
                i += 1
                
                while i < len(lines) and not lines[i].startswith('```'):
                    code_lines.append(lines[i])
                    i += 1
                
                element = {
                    'type': 'CODE_BLOCK',
                    'language': language,
                    'code': '\n'.join(code_lines),
                    'line_start': len('\n'.join(lines[:i - len(code_lines)]).split('\n')),
                    'line_end': i + 1
                }
                result['elements'].append(element)
                result['structure']['code_blocks'].append(element)
                result['statistics']['element_counts']['CODE_BLOCK'] = result['statistics']['element_counts'].get('CODE_BLOCK', 0) + 1
                
                i += 1
                continue
            
            blockquote_match = re.match(self.patterns['BLOCKQUOTE'], line)
            if blockquote_match:
                text = blockquote_match.group(1)
                
                element = {
                    'type': 'BLOCKQUOTE',
                    'text': text,
                    'line_number': i + 1
                }
                result['elements'].append(element)
                result['structure']['blockquotes'].append(element)
                result['statistics']['element_counts']['BLOCKQUOTE'] = result['statistics']['element_counts'].get('BLOCKQUOTE', 0) + 1
                
                i += 1
                continue
            
            if re.match(self.patterns['HORIZONTAL_RULE'], line):
                element = {
                    'type': 'HORIZONTAL_RULE',
                    'line_number': i + 1
                }
                result['elements'].append(element)
                result['statistics']['element_counts']['HORIZONTAL_RULE'] = result['statistics']['element_counts'].get('HORIZONTAL_RULE', 0) + 1
                
                i += 1
                continue
            
            if line.strip():
                element = {
                    'type': 'PARAGRAPH',
                    'text': line.strip(),
                    'line_number': i + 1
                }
                result['elements'].append(element)
                result['statistics']['element_counts']['PARAGRAPH'] = result['statistics']['element_counts'].get('PARAGRAPH', 0) + 1
            
            i += 1
    
    def _calculate_statistics(self, content: str, result: Dict[str, Any]):
        result['statistics']['word_count'] = len(content.split())
        result['statistics']['line_count'] = len(content.split('\n'))
        result['statistics']['total_elements'] = len(result['elements'])
    
    def extract_tables(self, content: str) -> List[Dict[str, Any]]:
        tables = []
        lines = content.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            if '|' in line and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                
                if '|' in next_line and re.match(r'^[\s\-\|:]+$', next_line):
                    header_row = [cell.strip() for cell in line.split('|')[1:-1]]
                    rows = []
                    
                    i += 2
                    while i < len(lines) and '|' in lines[i].strip():
                        row = [cell.strip() for cell in lines[i].split('|')[1:-1]]
                        rows.append(row)
                        i += 1
                    
                    table = {
                        'headers': header_row,
                        'rows': rows,
                        'row_count': len(rows),
                        'column_count': len(header_row)
                    }
                    tables.append(table)
                    
                    logger.debug(f"Found table with {len(rows)} rows and {len(header_row)} columns")
                else:
                    i += 1
            else:
                i += 1
        
        return tables
    
    def extract_links(self, content: str) -> List[Dict[str, Any]]:
        links = []
        matches = re.finditer(self.patterns['LINK'], content)
        
        for match in matches:
            link = {
                'text': match.group(1),
                'url': match.group(2),
                'position': match.start()
            }
            links.append(link)
        
        logger.debug(f"Found {len(links)} links")
        return links
    
    def extract_images(self, content: str) -> List[Dict[str, Any]]:
        images = []
        matches = re.finditer(self.patterns['IMAGE'], content)
        
        for match in matches:
            image = {
                'alt_text': match.group(1),
                'url': match.group(2),
                'position': match.start()
            }
            images.append(image)
        
        logger.debug(f"Found {len(images)} images")
        return images
    
    def extract_tags(self, content: str) -> List[str]:
        tags = []
        matches = re.finditer(self.patterns['TAG'], content)
        
        for match in matches:
            tags.append(match.group(1))
        
        tags = list(set(tags))
        logger.debug(f"Found {len(tags)} unique tags: {tags}")
        return tags
    
    def get_heading_structure(self, content: str) -> List[Dict[str, Any]]:
        headings = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            match = re.match(self.patterns['HEADING'], line)
            if match:
                level = len(match.group(1))
                text = match.group(2)
                
                heading = {
                    'level': level,
                    'text': text,
                    'line_number': i + 1,
                    'children': []
                }
                headings.append(heading)
        
        return headings
    
    def extract_document_type(self, document_path: str, metadata: Dict[str, Any]) -> str:
        filename = Path(document_path).name.lower()
        
        if '类型' in metadata:
            return metadata['类型']
        
        if 'type' in metadata:
            return metadata['type']
        
        if filename.startswith('per-') or '人物' in metadata.get('标签', ''):
            return '人物'
        elif filename.startswith('tp-'):
            return '模板'
        elif re.match(r'^\d{4}-', filename):
            return '历史事件'
        elif '报告' in filename or 'report' in filename:
            return '报告'
        elif '计划' in filename or 'plan' in filename:
            return '计划'
        elif '笔记' in filename or 'note' in filename:
            return '笔记'
        else:
            return '文档'
