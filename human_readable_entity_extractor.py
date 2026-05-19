from typing import List, Dict, Any, Optional, Set
import re
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HumanReadableEntityExtractor:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.entity_types = {
            'PERSON': '人物',
            'LOCATION': '地点',
            'EVENT': '事件',
            'WORK': '作品',
            'CONCEPT': '概念',
            'SUBJECT': '学科',
            'FIELD': '领域',
            'ORG': '机构',
            'COMPANY': '公司',
            'MONEY': '金额',
            'DATE': '日期',
            'CONTRACT_NUMBER': '合同号',
            'INVOICE_NUMBER': '发票号',
            'TAX_ID': '税号',
            'PHONE': '电话',
            'EMAIL': '邮箱',
            'URL': '网址',
            'TAG': '标签'
        }
        
        self._initialize_patterns()
        self._initialize_dictionaries()
        
        logger.info("HumanReadableEntityExtractor initialized")
    
    def _initialize_patterns(self):
        self.patterns = {
            'DATE': [
                r'\d{4}年\d{1,2}月\d{1,2}日',
                r'\d{4}-\d{1,2}-\d{1,2}',
                r'\d{1,2}/\d{1,2}/\d{4}',
                r'\d{4}\.\d{1,2}\.\d{1,2}',
                r'\d{4}-\d{1,2}-\d{1,2}\s+\d{1,2}:\d{2}:\d{2}'
            ],
            'MONEY': [
                r'[¥$€£]\s*\d+(?:,\d{3})*(?:\.\d{2})?',
                r'\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:元|美元|欧元|英镑|日元)',
                r'(?:人民币|美元|欧元|英镑|日元)\s*\d+(?:,\d{3})*(?:\.\d{2})?'
            ],
            'PHONE': [
                r'1[3-9]\d{9}',
                r'\d{3,4}-\d{7,8}',
                r'\(\d{3,4}\)\s*\d{7,8}'
            ],
            'EMAIL': [
                r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            ],
            'CONTRACT_NUMBER': [
                r'[A-Za-z0-9]{8,20}'
            ],
            'INVOICE_NUMBER': [
                r'\d{8,12}'
            ],
            'TAX_ID': [
                r'\d{15}|[0-9A-Z]{18,20}'
            ],
            'URL': [
                r'https?://[^\s<>"{}|\\^`\[\]]+'
            ],
            'TAG': [
                r'#(\w+)'
            ]
        }
    
    def _initialize_dictionaries(self):
        self.dictionaries = {
            'PERSON': [
                '牛顿', '爱因斯坦', '伽利略', '开普勒', '胡克',
                '孔子', '孟子', '老子', '庄子', '墨子',
                '莎士比亚', '歌德', '托尔斯泰', '雨果',
                '李白', '杜甫', '苏轼', '白居易'
            ],
            'LOCATION': [
                '英国', '美国', '中国', '法国', '德国', '意大利',
                '伦敦', '巴黎', '纽约', '北京', '上海', '广州',
                '剑桥', '牛津', '哈佛', '耶鲁', '斯坦福'
            ],
            'EVENT': [
                '科学革命', '工业革命', '文艺复兴', '启蒙运动',
                '第一次世界大战', '第二次世界大战', '冷战',
                '改革开放', '互联网革命', '人工智能革命'
            ],
            'WORK': [
                '自然哲学的数学原理', '光学', '相对论', '物种起源',
                '红楼梦', '西游记', '三国演义', '水浒传',
                '哈姆雷特', '战争与和平', '悲惨世界'
            ],
            'CONCEPT': [
                '万有引力定律', '三大运动定律', '微积分', '光学理论',
                '相对论', '量子力学', '进化论', '细胞学说',
                '仁', '义', '礼', '智', '信'
            ],
            'SUBJECT': [
                '物理学', '数学', '化学', '生物学', '天文学',
                '文学', '历史学', '哲学', '艺术学', '经济学',
                '政治学', '社会学', '心理学', '计算机科学'
            ],
            'FIELD': [
                '经典物理学', '量子物理学', '理论物理学', '实验物理学',
                '纯数学', '应用数学', '分析学', '代数学',
                '古典文学', '现代文学', '比较文学', '文艺理论',
                '古代史', '近代史', '现代史', '当代史',
                '形而上学', '认识论', '伦理学', '美学',
                '古典经济学', '新古典经济学', '凯恩斯主义',
                '古典政治学', '现代政治学', '国际关系'
            ],
            'ORG': [
                '剑桥大学', '牛津大学', '哈佛大学', '耶鲁大学',
                '斯坦福大学', '麻省理工学院', '清华大学', '北京大学',
                '中国科学院', '中国社会科学院', '美国国家科学院',
                '英国皇家学会', '法国科学院'
            ],
            'COMPANY': [
                '有限公司', '股份有限公司', '集团', '公司', '企业',
                '银行', '保险', '证券', '基金', '信托',
                '阿里巴巴', '腾讯', '百度', '华为', '小米',
                '苹果', '谷歌', '微软', '亚马逊', '脸书'
            ]
        }
    
    def extract(self, text: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        result = {
            'text': text,
            'entities': [],
            'entity_counts': {},
            'metadata': metadata or {}
        }
        
        for entity_type in self.entity_types.keys():
            entities = self._extract_entities_by_type(text, entity_type)
            result['entities'].extend(entities)
            if entities:
                result['entity_counts'][entity_type] = len(entities)
        
        logger.info(f"Extracted {len(result['entities'])} entities from text")
        return result
    
    def _extract_entities_by_type(self, text: str, entity_type: str) -> List[Dict[str, Any]]:
        entities = []
        
        if entity_type in self.patterns:
            pattern_entities = self._extract_by_patterns(text, entity_type)
            entities.extend(pattern_entities)
        
        if entity_type in self.dictionaries:
            dictionary_entities = self._extract_by_dictionary(text, entity_type)
            entities.extend(dictionary_entities)
        
        return entities
    
    def _extract_by_patterns(self, text: str, entity_type: str) -> List[Dict[str, Any]]:
        entities = []
        patterns = self.patterns.get(entity_type, [])
        
        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                entity = {
                    'type': entity_type,
                    'text': match.group(0),
                    'start': match.start(),
                    'end': match.end(),
                    'confidence': 0.9,
                    'extraction_method': 'pattern'
                }
                entities.append(entity)
        
        return entities
    
    def _extract_by_dictionary(self, text: str, entity_type: str) -> List[Dict[str, Any]]:
        entities = []
        dictionary = self.dictionaries.get(entity_type, [])
        
        for term in dictionary:
            if term in text:
                start = text.find(term)
                while start != -1:
                    entity = {
                        'type': entity_type,
                        'text': term,
                        'start': start,
                        'end': start + len(term),
                        'confidence': 0.95,
                        'extraction_method': 'dictionary'
                    }
                    entities.append(entity)
                    start = text.find(term, start + 1)
        
        return entities
    
    def extract_from_metadata(self, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities = []
        
        metadata_entity_mapping = {
            '标题': 'CONCEPT',
            '作者': 'PERSON',
            '年份': 'DATE',
            '人物': 'PERSON',
            '地点': 'LOCATION',
            '事件': 'EVENT',
            '机构': 'ORG',
            '学科': 'SUBJECT',
            '领域': 'FIELD',
            '标签': 'TAG'
        }
        
        for key, value in metadata.items():
            if key in metadata_entity_mapping and value:
                entity_type = metadata_entity_mapping[key]
                
                if isinstance(value, list):
                    for item in value:
                        entity = {
                            'type': entity_type,
                            'text': str(item),
                            'source': 'metadata',
                            'field': key,
                            'confidence': 1.0
                        }
                        entities.append(entity)
                else:
                    entity = {
                        'type': entity_type,
                        'text': str(value),
                        'source': 'metadata',
                        'field': key,
                        'confidence': 1.0
                    }
                    entities.append(entity)
        
        logger.info(f"Extracted {len(entities)} entities from metadata")
        return entities
    
    def extract_relations(self, entities: List[Dict[str, Any]], text: str) -> List[Dict[str, Any]]:
        relations = []
        
        person_entities = [e for e in entities if e['type'] == 'PERSON']
        event_entities = [e for e in entities if e['type'] == 'EVENT']
        work_entities = [e for e in entities if e['type'] == 'WORK']
        org_entities = [e for e in entities if e['type'] == 'ORG']
        
        for person in person_entities:
            for event in event_entities:
                if self._are_related(person, event, text):
                    relation = {
                        'source': person['text'],
                        'source_type': 'PERSON',
                        'target': event['text'],
                        'target_type': 'EVENT',
                        'relation_type': '参与',
                        'confidence': 0.8
                    }
                    relations.append(relation)
            
            for work in work_entities:
                if self._are_related(person, work, text):
                    relation = {
                        'source': person['text'],
                        'source_type': 'PERSON',
                        'target': work['text'],
                        'target_type': 'WORK',
                        'relation_type': '创作',
                        'confidence': 0.8
                    }
                    relations.append(relation)
            
            for org in org_entities:
                if self._are_related(person, org, text):
                    relation = {
                        'source': person['text'],
                        'source_type': 'PERSON',
                        'target': org['text'],
                        'target_type': 'ORG',
                        'relation_type': '任职',
                        'confidence': 0.8
                    }
                    relations.append(relation)
        
        logger.info(f"Extracted {len(relations)} relations")
        return relations
    
    def _are_related(self, entity1: Dict[str, Any], entity2: Dict[str, Any], text: str) -> bool:
        if 'start' not in entity1 or 'start' not in entity2:
            return False
        
        distance = abs(entity1['start'] - entity2['start'])
        max_distance = self.config.get('max_relation_distance', 200)
        
        if distance < max_distance:
            return True
        
        return False
    
    def extract_knowledge_cards(self, entities: List[Dict[str, Any]], metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        knowledge_cards = []
        
        person_entities = [e for e in entities if e['type'] == 'PERSON']
        concept_entities = [e for e in entities if e['type'] == 'CONCEPT']
        work_entities = [e for e in entities if e['type'] == 'WORK']
        
        for person in person_entities:
            card = {
                'type': '人物卡片',
                'name': person['text'],
                'metadata': metadata,
                'related_concepts': [e['text'] for e in concept_entities if self._are_related(person, e, '')],
                'related_works': [e['text'] for e in work_entities if self._are_related(person, e, '')]
            }
            knowledge_cards.append(card)
        
        for concept in concept_entities:
            card = {
                'type': '概念卡片',
                'name': concept['text'],
                'metadata': metadata,
                'related_persons': [e['text'] for e in person_entities if self._are_related(concept, e, '')]
            }
            knowledge_cards.append(card)
        
        for work in work_entities:
            card = {
                'type': '作品卡片',
                'name': work['text'],
                'metadata': metadata,
                'related_persons': [e['text'] for e in person_entities if self._are_related(work, e, '')]
            }
            knowledge_cards.append(card)
        
        logger.info(f"Generated {len(knowledge_cards)} knowledge cards")
        return knowledge_cards
