from typing import List, Dict, Any, Optional
import re
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HumanReadableDocumentClassifier:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.document_types = {
            'PERSON_CARD': '人物卡片',
            'EVENT_CARD': '事件卡片',
            'TEMPLATE': '模板',
            'REPORT': '报告',
            'PLAN': '计划',
            'NOTE': '笔记',
            'KNOWLEDGE_BASE': '知识库文档',
            'PROJECT_MANAGEMENT': '项目管理文档',
            'DOMAIN_DOCUMENT': '领域文档',
            'API_DOCUMENT': 'API文档',
            'OTHER': '其他'
        }
        
        self._initialize_keywords()
        self._initialize_patterns()
        
        logger.info("HumanReadableDocumentClassifier initialized")
    
    def _initialize_keywords(self):
        self.type_keywords = {
            'PERSON_CARD': [
                '类型: 代表人物卡片', '人物概述', '主要著作', '核心思想',
                '历史背景', '影响与贡献', '代表性名言', '相关人物', '历史遗产'
            ],
            'EVENT_CARD': [
                '类型: 历史事件卡片', '事件概述', '时间地点', '主要人物',
                '事件经过', '历史影响', '相关事件', '历史意义'
            ],
            'TEMPLATE': [
                '模板', 'tp-', '字段', '格式', '使用说明'
            ],
            'REPORT': [
                '报告', '总结', '分析', '结论', '建议', '评估',
                '调查', '研究', '数据', '趋势', '预测', '遍历报告'
            ],
            'PLAN': [
                '计划', '规划', '方案', '实施', '阶段', '任务',
                '时间表', '里程碑', '交付物', '验收标准'
            ],
            'NOTE': [
                '笔记', '学习', '知识点', '重点', '难点', '易错点',
                '应用案例', '练习', '复习', '总结'
            ],
            'KNOWLEDGE_BASE': [
                '知识库', '知识提取', '向量化', '检索', '验证',
                '反馈', '优化', '架构', '设计', '实现'
            ],
            'PROJECT_MANAGEMENT': [
                '项目章程', 'OKR', '项目计划', '团队组建', '角色',
                '职责', '技能', '目标', '关键结果', '项目管理'
            ],
            'DOMAIN_DOCUMENT': [
                '领域', '概念', '原理', '理论', '方法', '技术',
                '工具', '应用', '案例', '实践', '经验'
            ],
            'API_DOCUMENT': [
                'API', '接口', '方法', '参数', '返回值', '示例',
                '文档', '说明', '使用', '调用'
            ]
        }
    
    def _initialize_patterns(self):
        self.patterns = {
            'PERSON_CARD': [
                r'^类型:\s*代表人物卡片',
                r'^人物概述\s*$',
                r'^主要著作\s*$',
                r'^核心思想\s*$'
            ],
            'EVENT_CARD': [
                r'^类型:\s*历史事件卡片',
                r'^事件概述\s*$',
                r'^时间地点\s*$',
                r'^主要人物\s*$'
            ],
            'TEMPLATE': [
                r'^tp-',
                r'^模板',
                r'^字段列表'
            ],
            'REPORT': [
                r'.*报告\.md$',
                r'.*Report\.md$',
                r'^#.*报告'
            ],
            'PLAN': [
                r'.*计划\.md$',
                r'.*Plan\.md$',
                r'^#.*计划'
            ],
            'NOTE': [
                r'.*笔记\.md$',
                r'.*Note\.md$',
                r'^#.*笔记'
            ],
            'KNOWLEDGE_BASE': [
                r'知识库',
                r'知识提取',
                r'向量化'
            ],
            'PROJECT_MANAGEMENT': [
                r'项目章程',
                r'OKR',
                r'项目计划'
            ],
            'DOMAIN_DOCUMENT': [
                r'^BIZ-',
                r'^COG-',
                r'^TEC-',
                r'^领域文档'
            ],
            'API_DOCUMENT': [
                r'^api/',
                r'^API',
                r'接口文档'
            ]
        }
    
    def classify(self, document_path: str, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        result = {
            'document_path': document_path,
            'document_name': Path(document_path).name,
            'document_type': 'OTHER',
            'confidence': 0.0,
            'method': 'hybrid',
            'predictions': []
        }
        
        filename = Path(document_path).name.lower()
        
        predictions = []
        
        metadata_prediction = self._classify_by_metadata(metadata)
        if metadata_prediction:
            predictions.append(metadata_prediction)
        
        filename_prediction = self._classify_by_filename(filename)
        if filename_prediction:
            predictions.append(filename_prediction)
        
        content_prediction = self._classify_by_content(content)
        if content_prediction:
            predictions.append(content_prediction)
        
        if predictions:
            best_prediction = max(predictions, key=lambda x: x['confidence'])
            result['document_type'] = best_prediction['document_type']
            result['confidence'] = best_prediction['confidence']
            result['method'] = best_prediction['method']
            result['predictions'] = predictions
        
        logger.info(f"Classified document {document_path} as {result['document_type']} with confidence {result['confidence']:.2f}")
        return result
    
    def _classify_by_metadata(self, metadata: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        if not metadata:
            return None
        
        if '类型' in metadata:
            doc_type = metadata['类型']
            if '人物卡片' in doc_type:
                return {
                    'document_type': 'PERSON_CARD',
                    'confidence': 1.0,
                    'method': 'metadata',
                    'reason': 'metadata contains type field'
                }
            elif '事件卡片' in doc_type:
                return {
                    'document_type': 'EVENT_CARD',
                    'confidence': 1.0,
                    'method': 'metadata',
                    'reason': 'metadata contains type field'
                }
        
        if 'type' in metadata:
            doc_type = metadata['type']
            if 'person' in doc_type.lower():
                return {
                    'document_type': 'PERSON_CARD',
                    'confidence': 0.95,
                    'method': 'metadata',
                    'reason': 'metadata contains type field'
                }
            elif 'event' in doc_type.lower():
                return {
                    'document_type': 'EVENT_CARD',
                    'confidence': 0.95,
                    'method': 'metadata',
                    'reason': 'metadata contains type field'
                }
        
        return None
    
    def _classify_by_filename(self, filename: str) -> Optional[Dict[str, Any]]:
        predictions = []
        
        if filename.startswith('per-') or '人物' in filename:
            predictions.append({
                'document_type': 'PERSON_CARD',
                'confidence': 0.9,
                'method': 'filename',
                'reason': 'filename starts with per- or contains 人物'
            })
        
        if filename.startswith('tp-') or '模板' in filename:
            predictions.append({
                'document_type': 'TEMPLATE',
                'confidence': 0.9,
                'method': 'filename',
                'reason': 'filename starts with tp- or contains 模板'
            })
        
        if re.match(r'^\d{4}-', filename):
            predictions.append({
                'document_type': 'EVENT_CARD',
                'confidence': 0.85,
                'method': 'filename',
                'reason': 'filename starts with year'
            })
        
        if '报告' in filename or 'report' in filename:
            predictions.append({
                'document_type': 'REPORT',
                'confidence': 0.85,
                'method': 'filename',
                'reason': 'filename contains 报告 or report'
            })
        
        if '计划' in filename or 'plan' in filename:
            predictions.append({
                'document_type': 'PLAN',
                'confidence': 0.85,
                'method': 'filename',
                'reason': 'filename contains 计划 or plan'
            })
        
        if '笔记' in filename or 'note' in filename:
            predictions.append({
                'document_type': 'NOTE',
                'confidence': 0.85,
                'method': 'filename',
                'reason': 'filename contains 笔记 or note'
            })
        
        if predictions:
            return max(predictions, key=lambda x: x['confidence'])
        
        return None
    
    def _classify_by_content(self, content: str) -> Optional[Dict[str, Any]]:
        predictions = []
        
        for doc_type, keywords in self.type_keywords.items():
            match_count = 0
            matched_keywords = []
            
            for keyword in keywords:
                if keyword in content:
                    match_count += 1
                    matched_keywords.append(keyword)
            
            if match_count > 0:
                confidence = min(0.9, 0.5 + match_count * 0.1)
                predictions.append({
                    'document_type': doc_type,
                    'confidence': confidence,
                    'method': 'content',
                    'reason': f'content contains {match_count} keywords: {", ".join(matched_keywords[:3])}'
                })
        
        if predictions:
            return max(predictions, key=lambda x: x['confidence'])
        
        return None
    
    def classify_batch(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        
        for doc in documents:
            result = self.classify(
                doc.get('document_path', ''),
                doc.get('content', ''),
                doc.get('metadata', {})
            )
            results.append(result)
        
        logger.info(f"Classified {len(results)} documents")
        return results
    
    def get_top_k_predictions(self, document_path: str, content: str, metadata: Dict[str, Any] = None, k: int = 3) -> List[Dict[str, Any]]:
        result = self.classify(document_path, content, metadata)
        
        if 'predictions' in result and len(result['predictions']) > 1:
            sorted_predictions = sorted(result['predictions'], key=lambda x: x['confidence'], reverse=True)
            return sorted_predictions[:k]
        else:
            return [result]
    
    def get_statistics(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        statistics = {
            'total_documents': len(documents),
            'type_counts': {},
            'type_distribution': {},
            'average_confidence': 0.0
        }
        
        total_confidence = 0.0
        
        for doc in documents:
            doc_type = doc.get('document_type', 'OTHER')
            confidence = doc.get('confidence', 0.0)
            
            statistics['type_counts'][doc_type] = statistics['type_counts'].get(doc_type, 0) + 1
            total_confidence += confidence
        
        for doc_type, count in statistics['type_counts'].items():
            statistics['type_distribution'][doc_type] = count / statistics['total_documents']
        
        if statistics['total_documents'] > 0:
            statistics['average_confidence'] = total_confidence / statistics['total_documents']
        
        logger.info(f"Generated classification statistics: {statistics}")
        return statistics
