"""
IDP智能文本处理模块测试用例

测试覆盖范围:
- OCR处理器测试
- 版面分析器测试
- 实体抽取器测试
- 文档分类器测试
- 验证引擎测试
- 人工反馈闭环测试
- IDP处理器集成测试
"""

import unittest
import tempfile
import os
from pathlib import Path
import json

from ocr_processor import OCRProcessor
from layout_analyzer import LayoutAnalyzer
from entity_extractor import EntityExtractor
from document_classifier import DocumentClassifier
from validation_engine import ValidationEngine
from human_in_the_loop import HumanInTheLoop, FeedbackDatabase
from idp_processor import IDPProcessor


class TestOCRProcessor(unittest.TestCase):
    def setUp(self):
        self.processor = OCRProcessor()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_ocr_processor_initialization(self):
        self.assertIsNotNone(self.processor)
        self.assertEqual(self.processor.engine, 'tesseract')
    
    def test_extract_text_from_text_file(self):
        test_file = Path(self.temp_dir) / 'test.txt'
        test_file.write_text('测试文本内容', encoding='utf-8')
        
        result = self.processor.extract_text(str(test_file))
        
        self.assertIn('text', result)
        self.assertIn('confidence', result)
        self.assertGreater(result['confidence'], 0.0)
    
    def test_extract_text_with_layout(self):
        test_file = Path(self.temp_dir) / 'test.txt'
        test_file.write_text('测试文本内容\n第二行内容', encoding='utf-8')
        
        result = self.processor.extract_text_with_layout(str(test_file))
        
        self.assertIn('text', result)
        self.assertIn('confidence', result)
        self.assertIn('engine', result)


class TestLayoutAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = LayoutAnalyzer()
    
    def test_layout_analyzer_initialization(self):
        self.assertIsNotNone(self.analyzer)
        self.assertIn('title', self.analyzer.layout_types)
        self.assertIn('paragraph', self.analyzer.layout_types)
    
    def test_analyze_layout(self):
        ocr_result = {
            'text': '标题\n\n段落内容',
            'confidence': 0.95,
            'engine': 'tesseract'
        }
        
        result = self.analyzer.analyze_layout(ocr_result)
        
        self.assertIn('elements', result)
        self.assertIn('statistics', result)
        self.assertGreater(len(result['elements']), 0)
    
    def test_extract_tables(self):
        layout_result = {
            'elements': [
                {
                    'type': 'table',
                    'text': '表头1\t表头2\n数据1\t数据2',
                    'confidence': 0.9
                }
            ],
            'statistics': {
                'total_elements': 1,
                'table_count': 1
            }
        }
        
        tables = self.analyzer.extract_tables(layout_result)
        
        self.assertEqual(len(tables), 1)
        self.assertIn('text', tables[0])


class TestEntityExtractor(unittest.TestCase):
    def setUp(self):
        self.extractor = EntityExtractor()
    
    def test_entity_extractor_initialization(self):
        self.assertIsNotNone(self.extractor)
        self.assertIn('PERSON', self.extractor.entity_types)
        self.assertIn('ORG', self.extractor.entity_types)
    
    def test_extract_entities(self):
        text = """
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        法定代表人：张三
        联系电话：13800138000
        签订日期：2024年1月1日
        合同金额：¥1,000,000.00
        """
        
        result = self.extractor.extract_entities(text)
        
        self.assertIn('entities', result)
        self.assertIn('statistics', result)
        self.assertGreater(result['statistics']['total_entities'], 0)
    
    def test_extract_key_fields(self):
        text = """
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        合同金额：¥1,000,000.00
        """
        
        field_definitions = {
            'contract_number': '合同编号',
            'party_a': '甲方',
            'amount': '合同金额'
        }
        
        result = self.extractor.extract_key_fields(text, field_definitions)
        
        self.assertIn('contract_number', result)
        self.assertIn('party_a', result)
        self.assertIn('amount', result)


class TestDocumentClassifier(unittest.TestCase):
    def setUp(self):
        self.classifier = DocumentClassifier()
    
    def test_document_classifier_initialization(self):
        self.assertIsNotNone(self.classifier)
        self.assertIn('CONTRACT', self.classifier.document_types)
        self.assertIn('INVOICE', self.classifier.document_types)
    
    def test_predict(self):
        text = """
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        合同金额：¥1,000,000.00
        """
        
        result = self.classifier.predict(text, top_k=3)
        
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0)
        self.assertIn('type', result[0])
        self.assertIn('confidence', result[0])
    
    def test_classify_document(self):
        text = """
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        合同金额：¥1,000,000.00
        """
        
        layout_result = {
            'elements': [
                {'type': 'title', 'text': '合同'}
            ],
            'statistics': {
                'total_elements': 1
            }
        }
        
        result = self.classifier.classify_document(text, layout_result)
        
        self.assertIn('predicted_type', result)
        self.assertIn('predicted_type_name', result)
        self.assertIn('confidence', result)


class TestValidationEngine(unittest.TestCase):
    def setUp(self):
        self.validator = ValidationEngine()
    
    def test_validation_engine_initialization(self):
        self.assertIsNotNone(self.validator)
        self.assertIn('date', self.validator.validation_rules)
        self.assertIn('money', self.validator.validation_rules)
    
    def test_validate(self):
        extracted_data = {
            'entities': {
                'DATE': [
                    {'text': '2024年1月1日', 'confidence': 0.95}
                ],
                'MONEY': [
                    {'text': '¥1,000,000.00', 'confidence': 0.95}
                ]
            }
        }
        
        result = self.validator.validate(extracted_data, 'CONTRACT')
        
        self.assertIn('is_valid', result)
        self.assertIn('overall_score', result)
        self.assertIn('errors', result)
        self.assertIn('warnings', result)
    
    def test_validate_with_errors(self):
        extracted_data = {
            'entities': {
                'MONEY': [
                    {'text': '¥1,000,000.00', 'confidence': 0.3}
                ]
            }
        }
        
        result = self.validator.validate(extracted_data, 'CONTRACT')
        
        self.assertIn('errors', result)
        self.assertGreater(len(result['errors']), 0)


class TestFeedbackDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        self.db = FeedbackDatabase(self.temp_file.name)
    
    def tearDown(self):
        os.unlink(self.temp_file.name)
    
    def test_add_feedback(self):
        feedback = {
            'document_id': 'test_doc',
            'document_type': 'CONTRACT',
            'original_extraction': {},
            'corrected_extraction': {},
            'reviewer': 'test_user'
        }
        
        feedback_id = self.db.add_feedback(feedback)
        
        self.assertIsNotNone(feedback_id)
        self.assertTrue(feedback_id.startswith('feedback_'))
    
    def test_get_statistics(self):
        stats = self.db.get_statistics()
        
        self.assertIn('total_feedback', stats)
        self.assertIn('pending_feedback', stats)
        self.assertIn('processed_feedback', stats)


class TestHumanInTheLoop(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        feedback_db = FeedbackDatabase(self.temp_file.name)
        self.hitl = HumanInTheLoop(feedback_db)
    
    def tearDown(self):
        os.unlink(self.temp_file.name)
    
    def test_should_trigger_feedback(self):
        idp_result = {
            'summary': {
                'ocr_confidence': 0.65,
                'document_type': '合同',
                'is_valid': False,
                'error_count': 1
            },
            'steps': {
                'validation': {
                    'is_valid': False,
                    'errors': ['缺少必填字段']
                },
                'classification': {
                    'confidence': 0.80
                }
            }
        }
        
        result = self.hitl.should_trigger_feedback(idp_result)
        
        self.assertIn('should_trigger', result)
        self.assertIn('reasons', result)
        self.assertTrue(result['should_trigger'])
    
    def test_create_feedback_task(self):
        idp_result = {
            'document_path': 'test.pdf',
            'summary': {
                'ocr_confidence': 0.65,
                'is_valid': False
            },
            'steps': {
                'validation': {
                    'is_valid': False,
                    'errors': ['缺少必填字段']
                },
                'classification': {
                    'predicted_type_name': '合同',
                    'confidence': 0.80
                }
            }
        }
        
        task = self.hitl.create_feedback_task(idp_result, 'test.pdf')
        
        if task:
            self.assertIn('task_id', task)
            self.assertIn('priority', task)
            self.assertIn('trigger_reasons', task)


class TestIDPProcessor(unittest.TestCase):
    def setUp(self):
        self.processor = IDPProcessor()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_idp_processor_initialization(self):
        self.assertIsNotNone(self.processor)
        self.assertIsNotNone(self.processor.ocr_processor)
        self.assertIsNotNone(self.processor.layout_analyzer)
        self.assertIsNotNone(self.processor.entity_extractor)
        self.assertIsNotNone(self.processor.document_classifier)
        self.assertIsNotNone(self.processor.validation_engine)
    
    def test_process_document(self):
        test_file = Path(self.temp_dir) / 'test.txt'
        test_file.write_text("""
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        法定代表人：张三
        联系电话：13800138000
        签订日期：2024年1月1日
        合同金额：¥1,000,000.00
        """, encoding='utf-8')
        
        result = self.processor.process_document(str(test_file))
        
        self.assertIn('document_path', result)
        self.assertIn('status', result)
        self.assertIn('summary', result)
        self.assertIn('steps', result)
        self.assertEqual(result['status'], 'success')
    
    def test_batch_process_documents(self):
        test_file1 = Path(self.temp_dir) / 'test1.txt'
        test_file1.write_text('合同编号：HT20240101', encoding='utf-8')
        
        test_file2 = Path(self.temp_dir) / 'test2.txt'
        test_file2.write_text('合同编号：HT20240102', encoding='utf-8')
        
        results = self.processor.batch_process_documents([str(test_file1), str(test_file2)])
        
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]['status'], 'success')
        self.assertEqual(results[1]['status'], 'success')
    
    def test_check_feedback_needed(self):
        test_file = Path(self.temp_dir) / 'test.txt'
        test_file.write_text('合同编号：HT20240101', encoding='utf-8')
        
        result = self.processor.process_document(str(test_file))
        feedback_needed = self.processor.check_feedback_needed(result)
        
        self.assertIn('should_trigger', feedback_needed)
        self.assertIn('reasons', feedback_needed)
    
    def test_generate_feedback_report(self):
        report = self.processor.generate_feedback_report()
        
        self.assertIn('人工反馈闭环报告', report)
        self.assertIn('总体统计', report)
    
    def test_get_feedback_statistics(self):
        stats = self.processor.get_feedback_statistics()
        
        self.assertIn('total_feedback', stats)
        self.assertIn('pending_feedback', stats)
        self.assertIn('processed_feedback', stats)


class TestIDPIntegration(unittest.TestCase):
    def setUp(self):
        self.processor = IDPProcessor()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_full_idp_workflow(self):
        test_file = Path(self.temp_dir) / 'contract.txt'
        test_file.write_text("""
        合同编号：HT20240101
        甲方：北京某某科技有限公司
        乙方：上海某某股份有限公司
        法定代表人：张三
        联系电话：13800138000
        签订日期：2024年1月1日
        合同金额：¥1,000,000.00
        违约金比例：30%
        """, encoding='utf-8')
        
        result = self.processor.process_document(str(test_file))
        
        self.assertEqual(result['status'], 'success')
        
        ocr_step = result['steps']['ocr']
        self.assertIn('text', ocr_step)
        self.assertGreater(ocr_step['confidence'], 0.0)
        
        layout_step = result['steps']['layout']
        self.assertIn('elements', layout_step)
        
        entity_step = result['steps']['entity_extraction']
        self.assertIn('entities', entity_step)
        self.assertGreater(entity_step['statistics']['total_entities'], 0)
        
        classification_step = result['steps']['classification']
        self.assertIn('predicted_type', classification_step)
        
        validation_step = result['steps']['validation']
        self.assertIn('is_valid', validation_step)
        
        summary = result['summary']
        self.assertIn('ocr_confidence', summary)
        self.assertIn('total_entities', summary)
    
    def test_save_and_load_result(self):
        test_file = Path(self.temp_dir) / 'test.txt'
        test_file.write_text('合同编号：HT20240101', encoding='utf-8')
        
        result = self.processor.process_document(str(test_file))
        
        output_file = Path(self.temp_dir) / 'output.json'
        self.processor.save_result(result, str(output_file), 'json')
        
        self.assertTrue(output_file.exists())
        
        with open(output_file, 'r', encoding='utf-8') as f:
            loaded_result = json.load(f)
        
        self.assertEqual(loaded_result['document_path'], result['document_path'])
        self.assertEqual(loaded_result['status'], result['status'])


def run_tests():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestOCRProcessor))
    suite.addTests(loader.loadTestsFromTestCase(TestLayoutAnalyzer))
    suite.addTests(loader.loadTestsFromTestCase(TestEntityExtractor))
    suite.addTests(loader.loadTestsFromTestCase(TestDocumentClassifier))
    suite.addTests(loader.loadTestsFromTestCase(TestValidationEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestFeedbackDatabase))
    suite.addTests(loader.loadTestsFromTestCase(TestHumanInTheLoop))
    suite.addTests(loader.loadTestsFromTestCase(TestIDPProcessor))
    suite.addTests(loader.loadTestsFromTestCase(TestIDPIntegration))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result


if __name__ == '__main__':
    result = run_tests()
    
    print(f"\n{'='*70}")
    print(f"测试结果汇总:")
    print(f"  运行测试: {result.testsRun}")
    print(f"  成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  失败: {len(result.failures)}")
    print(f"  错误: {len(result.errors)}")
    print(f"{'='*70}")
    
    if result.wasSuccessful():
        print("所有测试通过！")
    else:
        print("部分测试失败，请检查错误信息。")
