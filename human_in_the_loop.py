from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeedbackDatabase:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or 'feedback_database.json'
        self.feedback_records = []
        self._load_database()
        
        logger.info(f"FeedbackDatabase initialized with path: {self.db_path}")
    
    def _load_database(self):
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                self.feedback_records = json.load(f)
            logger.info(f"Loaded {len(self.feedback_records)} feedback records")
        except FileNotFoundError:
            logger.info("Feedback database not found, creating new one")
            self.feedback_records = []
        except Exception as e:
            logger.error(f"Error loading feedback database: {e}")
            self.feedback_records = []
    
    def _save_database(self):
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self.feedback_records, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved {len(self.feedback_records)} feedback records")
        except Exception as e:
            logger.error(f"Error saving feedback database: {e}")
    
    def add_feedback(self, feedback: Dict[str, Any]) -> str:
        feedback_id = f"feedback_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        
        feedback_record = {
            'id': feedback_id,
            'timestamp': datetime.now().isoformat(),
            'document_id': feedback.get('document_id', ''),
            'document_type': feedback.get('document_type', ''),
            'original_extraction': feedback.get('original_extraction', {}),
            'corrected_extraction': feedback.get('corrected_extraction', {}),
            'feedback_type': feedback.get('feedback_type', 'correction'),
            'confidence': feedback.get('confidence', 0.0),
            'reviewer': feedback.get('reviewer', ''),
            'comments': feedback.get('comments', ''),
            'status': 'pending'
        }
        
        self.feedback_records.append(feedback_record)
        self._save_database()
        
        logger.info(f"Added feedback: {feedback_id}")
        
        return feedback_id
    
    def get_feedback_by_document(self, document_id: str) -> List[Dict[str, Any]]:
        return [
            record for record in self.feedback_records
            if record.get('document_id') == document_id
        ]
    
    def get_feedback_by_type(self, feedback_type: str) -> List[Dict[str, Any]]:
        return [
            record for record in self.feedback_records
            if record.get('feedback_type') == feedback_type
        ]
    
    def get_pending_feedback(self) -> List[Dict[str, Any]]:
        return [
            record for record in self.feedback_records
            if record.get('status') == 'pending'
        ]
    
    def mark_feedback_processed(self, feedback_id: str, 
                             processing_result: Dict[str, Any] = None):
        for record in self.feedback_records:
            if record.get('id') == feedback_id:
                record['status'] = 'processed'
                record['processed_at'] = datetime.now().isoformat()
                if processing_result:
                    record['processing_result'] = processing_result
                break
        
        self._save_database()
        logger.info(f"Marked feedback as processed: {feedback_id}")
    
    def get_statistics(self) -> Dict[str, Any]:
        total_feedback = len(self.feedback_records)
        pending_feedback = len(self.get_pending_feedback())
        
        feedback_by_type = {}
        for record in self.feedback_records:
            feedback_type = record.get('feedback_type', 'unknown')
            feedback_by_type[feedback_type] = feedback_by_type.get(feedback_type, 0) + 1
        
        feedback_by_document_type = {}
        for record in self.feedback_records:
            doc_type = record.get('document_type', 'unknown')
            feedback_by_document_type[doc_type] = feedback_by_document_type.get(doc_type, 0) + 1
        
        avg_confidence = 0.0
        if total_feedback > 0:
            confidences = [r.get('confidence', 0.0) for r in self.feedback_records]
            avg_confidence = sum(confidences) / len(confidences)
        
        return {
            'total_feedback': total_feedback,
            'pending_feedback': pending_feedback,
            'processed_feedback': total_feedback - pending_feedback,
            'feedback_by_type': feedback_by_type,
            'feedback_by_document_type': feedback_by_document_type,
            'average_confidence': avg_confidence
        }


class HumanInTheLoop:
    def __init__(self, feedback_db: FeedbackDatabase = None,
                 config: Dict[str, Any] = None):
        self.feedback_db = feedback_db or FeedbackDatabase()
        self.config = config or {}
        
        self.confidence_thresholds = self.config.get('confidence_thresholds', {
            'OCR': 0.70,
            'ENTITY': 0.80,
            'CLASSIFICATION': 0.85
        })
        
        self.feedback_triggers = self.config.get('feedback_triggers', {
            'low_confidence': True,
            'business_rule_violation': True,
            'data_inconsistency': True,
            'manual_request': True
        })
        
        logger.info("HumanInTheLoop initialized")
    
    def should_trigger_feedback(self, idp_result: Dict[str, Any]) -> Dict[str, Any]:
        should_trigger = False
        reasons = []
        
        summary = idp_result.get('summary', {})
        ocr_confidence = summary.get('ocr_confidence', 1.0)
        
        if self.feedback_triggers.get('low_confidence'):
            if ocr_confidence < self.confidence_thresholds['OCR']:
                should_trigger = True
                reasons.append(f"OCR置信度 {ocr_confidence:.2f} 低于阈值 {self.confidence_thresholds['OCR']}")
        
        validation_step = idp_result.get('steps', {}).get('validation')
        if validation_step:
            if not validation_step.get('is_valid', True):
                should_trigger = True
                reasons.append("数据验证未通过")
            
            if validation_step.get('error_count', 0) > 0:
                should_trigger = True
                reasons.append(f"存在 {validation_step['error_count']} 个验证错误")
        
        classification_step = idp_result.get('steps', {}).get('classification')
        if classification_step:
            classification_confidence = classification_step.get('confidence', 1.0)
            if classification_confidence < self.confidence_thresholds['CLASSIFICATION']:
                should_trigger = True
                reasons.append(f"分类置信度 {classification_confidence:.2f} 低于阈值 {self.confidence_thresholds['CLASSIFICATION']}")
        
        return {
            'should_trigger': should_trigger,
            'reasons': reasons
        }
    
    def create_feedback_task(self, idp_result: Dict[str, Any],
                           document_path: str) -> Dict[str, Any]:
        trigger_result = self.should_trigger_feedback(idp_result)
        
        if not trigger_result['should_trigger']:
            return None
        
        task = {
            'task_id': f"task_{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
            'document_path': document_path,
            'document_id': idp_result.get('document_path', ''),
            'document_type': idp_result.get('steps', {}).get('classification', {}).get('predicted_type_name', 'unknown'),
            'idp_result': idp_result,
            'trigger_reasons': trigger_result['reasons'],
            'priority': self._calculate_priority(idp_result),
            'status': 'pending',
            'created_at': datetime.now().isoformat()
        }
        
        logger.info(f"Created feedback task: {task['task_id']}")
        
        return task
    
    def _calculate_priority(self, idp_result: Dict[str, Any]) -> str:
        summary = idp_result.get('summary', {})
        
        validation_step = idp_result.get('steps', {}).get('validation')
        if validation_step and not validation_step.get('is_valid', True):
            return 'high'
        
        ocr_confidence = summary.get('ocr_confidence', 1.0)
        if ocr_confidence < 0.5:
            return 'high'
        elif ocr_confidence < 0.7:
            return 'medium'
        
        return 'low'
    
    def submit_feedback(self, task_id: str, 
                      corrected_data: Dict[str, Any],
                      reviewer: str,
                      comments: str = '') -> str:
        task = self._find_task(task_id)
        
        if not task:
            logger.error(f"Task not found: {task_id}")
            return None
        
        feedback = {
            'document_id': task['document_id'],
            'document_type': task['document_type'],
            'original_extraction': task['idp_result'],
            'corrected_extraction': corrected_data,
            'feedback_type': 'correction',
            'confidence': task['idp_result'].get('summary', {}).get('ocr_confidence', 0.0),
            'reviewer': reviewer,
            'comments': comments
        }
        
        feedback_id = self.feedback_db.add_feedback(feedback)
        
        task['status'] = 'completed'
        task['completed_at'] = datetime.now().isoformat()
        task['feedback_id'] = feedback_id
        
        logger.info(f"Feedback submitted for task: {task_id}")
        
        return feedback_id
    
    def _find_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        for record in self.feedback_db.feedback_records:
            if record.get('task_id') == task_id:
                return record
        return None
    
    def generate_training_samples(self, 
                                 limit: int = 1000) -> List[Dict[str, Any]]:
        processed_feedback = [
            record for record in self.feedback_db.feedback_records
            if record.get('status') == 'processed'
        ]
        
        training_samples = []
        
        for record in processed_feedback[:limit]:
            original = record.get('original_extraction', {})
            corrected = record.get('corrected_extraction', {})
            
            sample = {
                'document_id': record.get('document_id', ''),
                'document_type': record.get('document_type', ''),
                'original_text': original.get('steps', {}).get('ocr', {}).get('text', ''),
                'corrected_entities': corrected.get('entities', {}),
                'original_entities': original.get('steps', {}).get('entity_extraction', {}).get('entities', {}),
                'feedback_type': record.get('feedback_type', ''),
                'timestamp': record.get('timestamp', '')
            }
            
            training_samples.append(sample)
        
        logger.info(f"Generated {len(training_samples)} training samples")
        
        return training_samples
    
    def generate_feedback_report(self) -> str:
        stats = self.feedback_db.get_statistics()
        
        report_lines = []
        
        report_lines.append("# 人工反馈闭环报告")
        report_lines.append("")
        
        report_lines.append("## 总体统计")
        report_lines.append(f"- 总反馈数: {stats['total_feedback']}")
        report_lines.append(f"- 待处理: {stats['pending_feedback']}")
        report_lines.append(f"- 已处理: {stats['processed_feedback']}")
        report_lines.append(f"- 平均置信度: {stats['average_confidence']:.2f}")
        report_lines.append("")
        
        report_lines.append("## 按类型统计")
        for feedback_type, count in stats['feedback_by_type'].items():
            report_lines.append(f"- {feedback_type}: {count}")
        report_lines.append("")
        
        report_lines.append("## 按文档类型统计")
        for doc_type, count in stats['feedback_by_document_type'].items():
            report_lines.append(f"- {doc_type}: {count}")
        report_lines.append("")
        
        pending_tasks = self.feedback_db.get_pending_feedback()
        if pending_tasks:
            report_lines.append("## 待处理任务")
            for i, task in enumerate(pending_tasks[:10], 1):
                report_lines.append(f"{i}. 文档: {task.get('document_id', 'N/A')}")
                report_lines.append(f"   类型: {task.get('document_type', 'N/A')}")
                report_lines.append(f"   触发原因: {', '.join(task.get('trigger_reasons', []))}")
                report_lines.append("")
        
        return "\n".join(report_lines)


if __name__ == "__main__":
    hitl = HumanInTheLoop()
    
    test_idp_result = {
        'document_path': 'test_document.pdf',
        'steps': {
            'ocr': {
                'text': '合同编号：HT20240101',
                'confidence': 0.65
            },
            'classification': {
                'predicted_type': 'CONTRACT',
                'predicted_type_name': '合同',
                'confidence': 0.80
            },
            'validation': {
                'is_valid': False,
                'errors': ['缺少必填字段: 合同金额'],
                'warnings': []
            }
        },
        'summary': {
            'ocr_confidence': 0.65,
            'document_type': '合同',
            'classification_confidence': 0.80,
            'is_valid': False,
            'error_count': 1
        }
    }
    
    trigger_result = hitl.should_trigger_feedback(test_idp_result)
    print(f"Should trigger feedback: {trigger_result['should_trigger']}")
    print(f"Reasons: {trigger_result['reasons']}")
    
    task = hitl.create_feedback_task(test_idp_result, 'test_document.pdf')
    if task:
        print(f"Created task: {task['task_id']}")
        print(f"Priority: {task['priority']}")
    
    report = hitl.generate_feedback_report()
    print(f"\nFeedback Report:\n{report}")