from typing import List, Dict, Any, Optional, Union
from pathlib import Path
import logging
from datetime import datetime

from .ocr_processor import OCRProcessor
from .layout_analyzer import LayoutAnalyzer
from .entity_extractor import EntityExtractor
from .document_classifier import DocumentClassifier
from .validation_engine import ValidationEngine
from .human_in_the_loop import HumanInTheLoop, FeedbackDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IDPProcessor:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.ocr_processor = OCRProcessor(
            engine=self.config.get('ocr_engine', 'tesseract'),
            config=self.config.get('ocr_config', {})
        )
        
        self.layout_analyzer = LayoutAnalyzer(
            config=self.config.get('layout_config', {})
        )
        
        self.entity_extractor = EntityExtractor(
            config=self.config.get('entity_config', {})
        )
        
        self.document_classifier = DocumentClassifier(
            config=self.config.get('classifier_config', {})
        )
        
        self.validation_engine = ValidationEngine(
            config=self.config.get('validation_config', {})
        )
        
        self.feedback_db = FeedbackDatabase(
            self.config.get('feedback_db_path', 'feedback_database.json')
        )
        
        self.hitl = HumanInTheLoop(
            self.feedback_db,
            self.config.get('hitl_config', {})
        )
        
        logger.info("IDPProcessor initialized")
    
    def process_document(self, document_path: Union[str, Path],
                       output_format: str = 'json',
                       enable_validation: bool = True,
                       enable_classification: bool = True) -> Dict[str, Any]:
        logger.info(f"Processing document: {document_path}")
        
        start_time = datetime.now()
        
        result = {
            'document_path': str(document_path),
            'processing_time': None,
            'status': 'success',
            'error': None,
            'steps': {}
        }
        
        try:
            result['steps']['ocr'] = self._process_ocr(document_path)
            
            ocr_text = result['steps']['ocr'].get('text', '')
            ocr_confidence = result['steps']['ocr'].get('confidence', 0.0)
            
            result['steps']['layout'] = self._process_layout(result['steps']['ocr'])
            
            result['steps']['entity_extraction'] = self._process_entity_extraction(ocr_text)
            
            if enable_classification:
                result['steps']['classification'] = self._process_classification(
                    ocr_text,
                    result['steps']['layout']
                )
            else:
                result['steps']['classification'] = None
            
            if enable_validation:
                document_type = None
                if result['steps']['classification']:
                    document_type = result['steps']['classification'].get('predicted_type')
                
                result['steps']['validation'] = self._process_validation(
                    result['steps']['entity_extraction'],
                    document_type
                )
            else:
                result['steps']['validation'] = None
            
            result['summary'] = self._generate_summary(result)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            result['processing_time'] = processing_time
            
            logger.info(f"Document processed successfully in {processing_time:.2f}s")
        
        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
            logger.error(f"Error processing document: {e}")
        
        return result
    
    def _process_ocr(self, document_path: Union[str, Path]) -> Dict[str, Any]:
        logger.info("Step 1: OCR processing")
        
        ocr_result = self.ocr_processor.extract_text_with_layout(
            document_path,
            preprocess=True
        )
        
        logger.info(f"OCR completed with confidence: {ocr_result.get('confidence', 0.0):.2f}")
        
        return ocr_result
    
    def _process_layout(self, ocr_result: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Step 2: Layout analysis")
        
        layout_result = self.layout_analyzer.analyze_layout(ocr_result)
        
        logger.info(f"Layout analysis completed: {layout_result['statistics']['total_elements']} elements")
        
        return layout_result
    
    def _process_entity_extraction(self, text: str) -> Dict[str, Any]:
        logger.info("Step 3: Entity extraction")
        
        entity_result = self.entity_extractor.extract_entities(text)
        
        total_entities = sum(
            len(entities) 
            for entities in entity_result['entities'].values()
        )
        
        logger.info(f"Entity extraction completed: {total_entities} entities found")
        
        return entity_result
    
    def _process_classification(self, text: str, 
                               layout_result: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Step 4: Document classification")
        
        classification_result = self.document_classifier.classify_document(
            text,
            layout_result
        )
        
        logger.info(f"Classification completed: {classification_result['predicted_type_name']} "
                   f"(confidence: {classification_result['confidence']:.2f})")
        
        return classification_result
    
    def _process_validation(self, entity_result: Dict[str, Any],
                           document_type: Optional[str] = None) -> Dict[str, Any]:
        logger.info("Step 5: Validation")
        
        validation_result = self.validation_engine.validate(
            entity_result,
            document_type
        )
        
        logger.info(f"Validation completed: {validation_result['is_valid']} "
                   f"(score: {validation_result['overall_score']:.2f})")
        
        return validation_result
    
    def _generate_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        summary = {}
        
        ocr_step = result['steps'].get('ocr', {})
        summary['ocr_confidence'] = ocr_step.get('confidence', 0.0)
        summary['text_length'] = len(ocr_step.get('text', ''))
        
        layout_step = result['steps'].get('layout', {})
        summary['layout_statistics'] = layout_step.get('statistics', {})
        
        entity_step = result['steps'].get('entity_extraction', {})
        summary['entity_statistics'] = entity_step.get('statistics', {})
        summary['total_entities'] = sum(
            len(entities) 
            for entities in entity_step.get('entities', {}).values()
        )
        
        classification_step = result['steps'].get('classification')
        if classification_step:
            summary['document_type'] = classification_step.get('predicted_type_name')
            summary['classification_confidence'] = classification_step.get('confidence')
        
        validation_step = result['steps'].get('validation')
        if validation_step:
            summary['is_valid'] = validation_step.get('is_valid')
            summary['validation_score'] = validation_step.get('overall_score')
            summary['error_count'] = len(validation_step.get('errors', []))
            summary['warning_count'] = len(validation_step.get('warnings', []))
        
        return summary
    
    def batch_process_documents(self, document_paths: List[Union[str, Path]],
                             output_format: str = 'json',
                             enable_validation: bool = True,
                             enable_classification: bool = True) -> List[Dict[str, Any]]:
        logger.info(f"Batch processing {len(document_paths)} documents")
        
        results = []
        
        for i, document_path in enumerate(document_paths, 1):
            logger.info(f"Processing document {i}/{len(document_paths)}")
            
            result = self.process_document(
                document_path,
                output_format,
                enable_validation,
                enable_classification
            )
            
            results.append(result)
        
        logger.info(f"Batch processing completed")
        
        return results
    
    def extract_key_fields(self, document_path: Union[str, Path],
                         field_definitions: Dict[str, str]) -> Dict[str, Any]:
        logger.info(f"Extracting key fields from: {document_path}")
        
        ocr_result = self.ocr_processor.extract_text(document_path)
        text = ocr_result.get('text', '')
        
        key_fields = self.entity_extractor.extract_key_fields(
            text,
            field_definitions
        )
        
        logger.info(f"Key fields extracted: {len(key_fields)} fields")
        
        return key_fields
    
    def generate_structured_output(self, result: Dict[str, Any],
                                 output_format: str = 'json') -> str:
        if output_format == 'json':
            import json
            return json.dumps(result, ensure_ascii=False, indent=2)
        elif output_format == 'markdown':
            return self._generate_markdown_output(result)
        elif output_format == 'csv':
            return self._generate_csv_output(result)
        else:
            raise ValueError(f"Unsupported output format: {output_format}")
    
    def _generate_markdown_output(self, result: Dict[str, Any]) -> str:
        lines = []
        
        lines.append("# IDP处理结果")
        lines.append("")
        
        lines.append("## 文档信息")
        lines.append(f"- 文档路径: {result.get('document_path', 'N/A')}")
        lines.append(f"- 处理时间: {result.get('processing_time', 0):.2f}秒")
        lines.append(f"- 处理状态: {result.get('status', 'N/A')}")
        lines.append("")
        
        summary = result.get('summary', {})
        lines.append("## 处理摘要")
        lines.append(f"- OCR置信度: {summary.get('ocr_confidence', 0):.2f}")
        lines.append(f"- 文本长度: {summary.get('text_length', 0)} 字符")
        lines.append(f"- 实体总数: {summary.get('total_entities', 0)}")
        
        if 'document_type' in summary:
            lines.append(f"- 文档类型: {summary['document_type']}")
            lines.append(f"- 分类置信度: {summary.get('classification_confidence', 0):.2f}")
        
        if 'is_valid' in summary:
            lines.append(f"- 验证状态: {'通过' if summary['is_valid'] else '未通过'}")
            lines.append(f"- 验证评分: {summary.get('validation_score', 0):.2f}")
            lines.append(f"- 错误数量: {summary.get('error_count', 0)}")
            lines.append(f"- 警告数量: {summary.get('warning_count', 0)}")
        
        lines.append("")
        
        ocr_step = result.get('steps', {}).get('ocr', {})
        if ocr_step:
            lines.append("## OCR结果")
            lines.append(f"- 引擎: {ocr_step.get('engine', 'N/A')}")
            lines.append(f"- 置信度: {ocr_step.get('confidence', 0):.2f}")
            lines.append("")
            lines.append("### 提取的文本")
            lines.append("```")
            lines.append(ocr_step.get('text', ''))
            lines.append("```")
            lines.append("")
        
        entity_step = result.get('steps', {}).get('entity_extraction', {})
        if entity_step:
            lines.append("## 实体提取结果")
            
            entities = entity_step.get('entities', {})
            for entity_type, entity_list in entities.items():
                if entity_list:
                    lines.append(f"### {entity_type}")
                    for entity in entity_list[:5]:
                        lines.append(f"- {entity['text']} (置信度: {entity['confidence']:.2f})")
                    lines.append("")
        
        validation_step = result.get('steps', {}).get('validation')
        if validation_step:
            lines.append("## 验证结果")
            
            if validation_step.get('errors'):
                lines.append("### 错误")
                for error in validation_step['errors']:
                    lines.append(f"- {error}")
                lines.append("")
            
            if validation_step.get('warnings'):
                lines.append("### 警告")
                for warning in validation_step['warnings'][:5]:
                    lines.append(f"- {warning}")
                lines.append("")
        
        return "\n".join(lines)
    
    def _generate_csv_output(self, result: Dict[str, Any]) -> str:
        lines = []
        
        summary = result.get('summary', {})
        
        header = ['字段', '值']
        lines.append(','.join(header))
        
        rows = [
            ['文档路径', result.get('document_path', 'N/A')],
            ['处理时间', f"{result.get('processing_time', 0):.2f}"],
            ['处理状态', result.get('status', 'N/A')],
            ['OCR置信度', f"{summary.get('ocr_confidence', 0):.2f}"],
            ['文本长度', str(summary.get('text_length', 0))],
            ['实体总数', str(summary.get('total_entities', 0))],
            ['文档类型', summary.get('document_type', 'N/A')],
            ['分类置信度', f"{summary.get('classification_confidence', 0):.2f}"],
            ['验证状态', '通过' if summary.get('is_valid', False) else '未通过'],
            ['验证评分', f"{summary.get('validation_score', 0):.2f}"],
            ['错误数量', str(summary.get('error_count', 0))],
            ['警告数量', str(summary.get('warning_count', 0))]
        ]
        
        for row in rows:
            lines.append(','.join(row))
        
        return "\n".join(lines)
    
    def save_result(self, result: Dict[str, Any], 
                   output_path: Union[str, Path],
                   output_format: str = 'json'):
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        output_content = self.generate_structured_output(result, output_format)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(output_content)
        
        logger.info(f"Result saved to: {output_path}")
    
    def check_feedback_needed(self, idp_result: Dict[str, Any]) -> Dict[str, Any]:
        return self.hitl.should_trigger_feedback(idp_result)
    
    def create_feedback_task(self, idp_result: Dict[str, Any],
                           document_path: str) -> Optional[Dict[str, Any]]:
        return self.hitl.create_feedback_task(idp_result, document_path)
    
    def submit_feedback(self, task_id: str,
                      corrected_data: Dict[str, Any],
                      reviewer: str,
                      comments: str = '') -> Optional[str]:
        return self.hitl.submit_feedback(task_id, corrected_data, reviewer, comments)
    
    def generate_training_samples(self, limit: int = 1000) -> List[Dict[str, Any]]:
        return self.hitl.generate_training_samples(limit)
    
    def generate_feedback_report(self) -> str:
        return self.hitl.generate_feedback_report()
    
    def get_feedback_statistics(self) -> Dict[str, Any]:
        return self.feedback_db.get_statistics()


if __name__ == "__main__":
    processor = IDPProcessor()
    
    test_document = "test_document.txt"
    
    with open(test_document, 'w', encoding='utf-8') as f:
        f.write("""
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        法定代表人：张三
        联系电话：13800138000
        签订日期：2024年1月1日
        合同金额：¥1,000,000.00
        违约金比例：30%
        """)
    
    result = processor.process_document(test_document)
    
    print(f"Processing Result:")
    print(f"  Status: {result['status']}")
    print(f"  Processing Time: {result['processing_time']:.2f}s")
    print(f"  Summary: {result['summary']}")
    
    feedback_needed = processor.check_feedback_needed(result)
    print(f"\nFeedback needed: {feedback_needed['should_trigger']}")
    print(f"Reasons: {feedback_needed['reasons']}")
    
    markdown_output = processor.generate_structured_output(result, 'markdown')
    print(f"\nMarkdown Output:\n{markdown_output}")