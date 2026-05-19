from typing import List, Dict, Any, Optional
from pathlib import Path
import logging
import json

from markdown_parser import MarkdownParser
from human_readable_entity_extractor import HumanReadableEntityExtractor
from human_readable_document_classifier import HumanReadableDocumentClassifier
from human_readable_validation_engine import HumanReadableValidationEngine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HumanReadableDocumentProcessor:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.markdown_parser = MarkdownParser(self.config.get('markdown_config', {}))
        self.entity_extractor = HumanReadableEntityExtractor(self.config.get('entity_config', {}))
        self.document_classifier = HumanReadableDocumentClassifier(self.config.get('classifier_config', {}))
        self.validation_engine = HumanReadableValidationEngine(self.config.get('validation_config', {}))
        
        logger.info("HumanReadableDocumentProcessor initialized")
    
    def process_document(self, document_path: str) -> Dict[str, Any]:
        try:
            logger.info(f"Processing document: {document_path}")
            
            result = {
                'document_path': document_path,
                'document_name': Path(document_path).name,
                'status': 'success',
                'processing_time': 0.0,
                'steps': {}
            }
            
            import time
            start_time = time.time()
            
            step1_result = self.markdown_parser.parse(document_path)
            result['steps']['markdown_parsing'] = step1_result
            
            if step1_result.get('status') == 'error':
                result['status'] = 'error'
                result['error'] = step1_result.get('error', 'Unknown error')
                return result
            
            content = step1_result['content']
            metadata = step1_result.get('metadata', {})
            
            step2_result = self.document_classifier.classify(document_path, content, metadata)
            result['steps']['document_classification'] = step2_result
            
            step3_result = self.entity_extractor.extract(content, metadata)
            result['steps']['entity_extraction'] = step3_result
            
            metadata_entities = self.entity_extractor.extract_from_metadata(metadata)
            step3_result['entities'].extend(metadata_entities)
            
            relations = self.entity_extractor.extract_relations(step3_result['entities'], content)
            step3_result['relations'] = relations
            
            knowledge_cards = self.entity_extractor.extract_knowledge_cards(step3_result['entities'], metadata)
            step3_result['knowledge_cards'] = knowledge_cards
            
            step4_result = self.validation_engine.validate({
                'document_path': document_path,
                'content': content,
                'metadata': metadata,
                'entities': step3_result['entities']
            })
            result['steps']['data_validation'] = step4_result
            
            result['summary'] = {
                'document_type': step2_result.get('document_type', 'UNKNOWN'),
                'classification_confidence': step2_result.get('confidence', 0.0),
                'total_entities': len(step3_result.get('entities', [])),
                'total_relations': len(step3_result.get('relations', [])),
                'total_knowledge_cards': len(step3_result.get('knowledge_cards', [])),
                'validation_status': step4_result.get('status', 'valid'),
                'validation_score': step4_result.get('score', 1.0),
                'error_count': len(step4_result.get('errors', [])),
                'warning_count': len(step4_result.get('warnings', []))
            }
            
            end_time = time.time()
            result['processing_time'] = end_time - start_time
            
            logger.info(f"Successfully processed document: {document_path} in {result['processing_time']:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Error processing document {document_path}: {e}")
            return {
                'document_path': document_path,
                'status': 'error',
                'error': str(e)
            }
    
    def batch_process_documents(self, document_paths: List[str]) -> List[Dict[str, Any]]:
        results = []
        
        for document_path in document_paths:
            result = self.process_document(document_path)
            results.append(result)
        
        logger.info(f"Processed {len(results)} documents")
        return results
    
    def process_directory(self, directory_path: str, pattern: str = '*.md') -> Dict[str, Any]:
        directory = Path(directory_path)
        markdown_files = list(directory.glob(pattern))
        
        logger.info(f"Found {len(markdown_files)} markdown files in {directory_path}")
        
        results = self.batch_process_documents([str(f) for f in markdown_files])
        
        statistics = self._generate_statistics(results)
        
        return {
            'directory_path': directory_path,
            'total_documents': len(results),
            'successful_documents': len([r for r in results if r.get('status') == 'success']),
            'failed_documents': len([r for r in results if r.get('status') == 'error']),
            'results': results,
            'statistics': statistics
        }
    
    def _generate_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        statistics = {
            'total_documents': len(results),
            'successful_documents': 0,
            'failed_documents': 0,
            'document_type_distribution': {},
            'total_entities': 0,
            'total_relations': 0,
            'total_knowledge_cards': 0,
            'average_processing_time': 0.0,
            'average_validation_score': 0.0,
            'total_errors': 0,
            'total_warnings': 0
        }
        
        total_processing_time = 0.0
        total_validation_score = 0.0
        successful_count = 0
        
        for result in results:
            if result.get('status') == 'success':
                statistics['successful_documents'] += 1
                
                summary = result.get('summary', {})
                
                doc_type = summary.get('document_type', 'UNKNOWN')
                statistics['document_type_distribution'][doc_type] = statistics['document_type_distribution'].get(doc_type, 0) + 1
                
                statistics['total_entities'] += summary.get('total_entities', 0)
                statistics['total_relations'] += summary.get('total_relations', 0)
                statistics['total_knowledge_cards'] += summary.get('total_knowledge_cards', 0)
                statistics['total_errors'] += summary.get('error_count', 0)
                statistics['total_warnings'] += summary.get('warning_count', 0)
                
                total_processing_time += result.get('processing_time', 0.0)
                total_validation_score += summary.get('validation_score', 0.0)
                successful_count += 1
            else:
                statistics['failed_documents'] += 1
        
        if successful_count > 0:
            statistics['average_processing_time'] = total_processing_time / successful_count
            statistics['average_validation_score'] = total_validation_score / successful_count
        
        return statistics
    
    def export_results(self, results: List[Dict[str, Any]], output_path: str, format: str = 'json'):
        if format == 'json':
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        elif format == 'markdown':
            self._export_to_markdown(results, output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Exported results to {output_path}")
    
    def _export_to_markdown(self, results: List[Dict[str, Any]], output_path: str):
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("# 人类可读文档处理结果\n\n")
            
            for result in results:
                f.write(f"## {result.get('document_name', 'Unknown')}\n\n")
                f.write(f"**文档路径**: {result.get('document_path', '')}\n\n")
                f.write(f"**处理状态**: {result.get('status', 'unknown')}\n\n")
                
                if result.get('status') == 'success':
                    summary = result.get('summary', {})
                    
                    f.write("### 处理摘要\n\n")
                    f.write(f"- 文档类型: {summary.get('document_type', 'UNKNOWN')}\n")
                    f.write(f"- 分类置信度: {summary.get('classification_confidence', 0.0):.2f}\n")
                    f.write(f"- 实体总数: {summary.get('total_entities', 0)}\n")
                    f.write(f"- 关系总数: {summary.get('total_relations', 0)}\n")
                    f.write(f"- 知识卡片总数: {summary.get('total_knowledge_cards', 0)}\n")
                    f.write(f"- 验证状态: {summary.get('validation_status', 'unknown')}\n")
                    f.write(f"- 验证评分: {summary.get('validation_score', 0.0):.2f}\n")
                    f.write(f"- 错误数量: {summary.get('error_count', 0)}\n")
                    f.write(f"- 警告数量: {summary.get('warning_count', 0)}\n")
                    f.write(f"- 处理时间: {result.get('processing_time', 0.0):.2f}秒\n\n")
                    
                    steps = result.get('steps', {})
                    
                    if 'document_classification' in steps:
                        classification = steps['document_classification']
                        f.write("### 文档分类\n\n")
                        f.write(f"- 文档类型: {classification.get('document_type', 'UNKNOWN')}\n")
                        f.write(f"- 置信度: {classification.get('confidence', 0.0):.2f}\n")
                        f.write(f"- 分类方法: {classification.get('method', 'unknown')}\n\n")
                    
                    if 'entity_extraction' in steps:
                        extraction = steps['entity_extraction']
                        f.write("### 实体抽取\n\n")
                        f.write(f"- 实体总数: {len(extraction.get('entities', []))}\n")
                        
                        entity_counts = extraction.get('entity_counts', {})
                        if entity_counts:
                            f.write("- 实体类型分布:\n")
                            for entity_type, count in entity_counts.items():
                                f.write(f"  - {entity_type}: {count}\n")
                        f.write("\n")
                    
                    if 'data_validation' in steps:
                        validation = steps['data_validation']
                        f.write("### 数据验证\n\n")
                        f.write(f"- 验证状态: {validation.get('status', 'unknown')}\n")
                        f.write(f"- 验证评分: {validation.get('score', 0.0):.2f}\n")
                        f.write(f"- 错误数量: {len(validation.get('errors', []))}\n")
                        f.write(f"- 警告数量: {len(validation.get('warnings', []))}\n\n")
                        
                        if validation.get('errors'):
                            f.write("#### 错误\n\n")
                            for error in validation['errors']:
                                f.write(f"- {error.get('message', 'Unknown error')}\n")
                            f.write("\n")
                        
                        if validation.get('warnings'):
                            f.write("#### 警告\n\n")
                            for warning in validation['warnings']:
                                f.write(f"- {warning.get('message', 'Unknown warning')}\n")
                            f.write("\n")
                else:
                    f.write(f"### 错误\n\n")
                    f.write(f"- {result.get('error', 'Unknown error')}\n\n")
                
                f.write("---\n\n")
    
    def get_knowledge_base(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        knowledge_base = {
            'documents': [],
            'entities': [],
            'relations': [],
            'knowledge_cards': [],
            'statistics': {}
        }
        
        for result in results:
            if result.get('status') == 'success':
                knowledge_base['documents'].append({
                    'path': result.get('document_path', ''),
                    'name': result.get('document_name', ''),
                    'type': result.get('summary', {}).get('document_type', 'UNKNOWN')
                })
                
                steps = result.get('steps', {})
                
                if 'entity_extraction' in steps:
                    extraction = steps['entity_extraction']
                    knowledge_base['entities'].extend(extraction.get('entities', []))
                    knowledge_base['relations'].extend(extraction.get('relations', []))
                    knowledge_base['knowledge_cards'].extend(extraction.get('knowledge_cards', []))
        
        knowledge_base['statistics'] = {
            'total_documents': len(knowledge_base['documents']),
            'total_entities': len(knowledge_base['entities']),
            'total_relations': len(knowledge_base['relations']),
            'total_knowledge_cards': len(knowledge_base['knowledge_cards'])
        }
        
        return knowledge_base
