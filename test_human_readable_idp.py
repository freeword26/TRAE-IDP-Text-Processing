from human_readable_document_processor import HumanReadableDocumentProcessor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_markdown_parser():
    print("\n" + "="*80)
    print("测试1: Markdown解析器")
    print("="*80 + "\n")
    
    from markdown_parser import MarkdownParser
    
    parser = MarkdownParser()
    
    test_file = r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md'
    
    result = parser.parse(test_file)
    
    print(f"文档名称: {result.get('document_name', 'Unknown')}")
    print(f"元数据字段数: {len(result.get('metadata', {}))}")
    print(f"元素总数: {result.get('statistics', {}).get('total_elements', 0)}")
    print(f"标题数量: {len(result.get('structure', {}).get('headings', []))}")
    print(f"代码块数量: {len(result.get('structure', {}).get('code_blocks', []))}")
    
    if result.get('metadata'):
        print("\n元数据:")
        for key, value in result.get('metadata', {}).items():
            print(f"  {key}: {value}")
    
    print("\n测试完成!\n")


def test_entity_extractor():
    print("\n" + "="*80)
    print("测试2: 实体抽取器")
    print("="*80 + "\n")
    
    from human_readable_entity_extractor import HumanReadableEntityExtractor
    
    extractor = HumanReadableEntityExtractor()
    
    test_text = """
    牛顿（Isaac Newton）是英国著名的物理学家、数学家，生于1643，卒于1727。
    他在物理学研究领域做出了卓越贡献，是经典物理学的代表人物。
    主要著作包括《自然哲学的数学原理》和《光学》。
    核心思想包括万有引力定律、三大运动定律、微积分、光学理论。
    """
    
    test_metadata = {
        '类型': '代表人物卡片',
        '标题': '牛顿',
        '年份': 1643,
        '人物': '牛顿',
        '标签': ['#物理', '#经典物理学']
    }
    
    result = extractor.extract(test_text, test_metadata)
    
    print(f"实体总数: {len(result.get('entities', []))}")
    print(f"实体类型分布: {result.get('entity_counts', {})}")
    
    print("\n抽取的实体:")
    for entity in result.get('entities', [])[:10]:
        print(f"  - {entity.get('type', 'UNKNOWN')}: {entity.get('text', '')} (置信度: {entity.get('confidence', 0.0):.2f})")
    
    metadata_entities = extractor.extract_from_metadata(test_metadata)
    print(f"\n从元数据抽取的实体数: {len(metadata_entities)}")
    for entity in metadata_entities:
        print(f"  - {entity.get('type', 'UNKNOWN')}: {entity.get('text', '')}")
    
    relations = extractor.extract_relations(result['entities'], test_text)
    print(f"\n抽取的关系数: {len(relations)}")
    for relation in relations[:5]:
        print(f"  - {relation.get('source', '')} --[{relation.get('relation_type', '')}]--> {relation.get('target', '')}")
    
    knowledge_cards = extractor.extract_knowledge_cards(result['entities'], test_metadata)
    print(f"\n生成的知识卡片数: {len(knowledge_cards)}")
    for card in knowledge_cards[:3]:
        print(f"  - {card.get('type', 'UNKNOWN')}: {card.get('name', '')}")
    
    print("\n测试完成!\n")


def test_document_classifier():
    print("\n" + "="*80)
    print("测试3: 文档分类器")
    print("="*80 + "\n")
    
    from human_readable_document_classifier import HumanReadableDocumentClassifier
    
    classifier = HumanReadableDocumentClassifier()
    
    test_cases = [
        {
            'path': r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md',
            'content': '类型: 代表人物卡片\n\n## 人物概述\n\n牛顿（Isaac Newton）是英国著名的物理学家...',
            'metadata': {'类型': '代表人物卡片', '标题': '牛顿'}
        },
        {
            'path': r'f:\软件开发\00_人类可读\01_报告\系统功能全面遍历报告.md',
            'content': '# 系统功能全面遍历报告\n\n## 执行摘要\n\n**结论**: 需求分析中的核心技术栈未构建完毕。',
            'metadata': {}
        },
        {
            'path': r'f:\软件开发\00_人类可读\02_文档\人类知识库系统项目实施计划.md',
            'content': '# 人类知识库系统项目实施计划\n\n## 项目概述\n\n### 项目目标\n\n构建一个专业级的人类知识库系统...',
            'metadata': {}
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"测试用例 {i}: {test_case['path']}")
        result = classifier.classify(test_case['path'], test_case['content'], test_case['metadata'])
        print(f"  文档类型: {result.get('document_type', 'UNKNOWN')}")
        print(f"  置信度: {result.get('confidence', 0.0):.2f}")
        print(f"  分类方法: {result.get('method', 'unknown')}")
        print()
    
    print("测试完成!\n")


def test_validation_engine():
    print("\n" + "="*80)
    print("测试4: 数据验证引擎")
    print("="*80 + "\n")
    
    from human_readable_validation_engine import HumanReadableValidationEngine
    
    validator = HumanReadableValidationEngine()
    
    test_data = {
        'document_path': r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md',
        'content': '类型: 代表人物卡片\n\n## 人物概述\n\n牛顿（Isaac Newton）是英国著名的物理学家...',
        'metadata': {
            '类型': '代表人物卡片',
            '标题': '牛顿',
            '年份': 1643,
            '生年': 1643,
            '卒年': 1727,
            '标签': ['#物理', '#经典物理学']
        }
    }
    
    result = validator.validate(test_data)
    
    print(f"验证状态: {result.get('status', 'unknown')}")
    print(f"验证评分: {result.get('score', 0.0):.2f}")
    print(f"错误数量: {len(result.get('errors', []))}")
    print(f"警告数量: {len(result.get('warnings', []))}")
    
    if result.get('errors'):
        print("\n错误:")
        for error in result['errors']:
            print(f"  - {error.get('message', 'Unknown error')}")
    
    if result.get('warnings'):
        print("\n警告:")
        for warning in result['warnings']:
            print(f"  - {warning.get('message', 'Unknown warning')}")
    
    print("\n验证结果详情:")
    for validation_type, validation_result in result.get('validation_results', {}).items():
        print(f"  {validation_type}: {validation_result.get('status', 'unknown')}")
    
    print("\n测试完成!\n")


def test_document_processor():
    print("\n" + "="*80)
    print("测试5: 文档处理器")
    print("="*80 + "\n")
    
    processor = HumanReadableDocumentProcessor()
    
    test_files = [
        r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md',
        r'f:\软件开发\00_人类可读\01_报告\系统功能全面遍历报告.md'
    ]
    
    results = processor.batch_process_documents(test_files)
    
    print(f"处理文档数: {len(results)}")
    print(f"成功文档数: {len([r for r in results if r.get('status') == 'success'])}")
    print(f"失败文档数: {len([r for r in results if r.get('status') == 'error'])}")
    
    for result in results:
        print(f"\n文档: {result.get('document_name', 'Unknown')}")
        print(f"  状态: {result.get('status', 'unknown')}")
        
        if result.get('status') == 'success':
            summary = result.get('summary', {})
            print(f"  文档类型: {summary.get('document_type', 'UNKNOWN')}")
            print(f"  分类置信度: {summary.get('classification_confidence', 0.0):.2f}")
            print(f"  实体总数: {summary.get('total_entities', 0)}")
            print(f"  关系总数: {summary.get('total_relations', 0)}")
            print(f"  知识卡片总数: {summary.get('total_knowledge_cards', 0)}")
            print(f"  验证状态: {summary.get('validation_status', 'unknown')}")
            print(f"  验证评分: {summary.get('validation_score', 0.0):.2f}")
            print(f"  处理时间: {result.get('processing_time', 0.0):.2f}秒")
        else:
            print(f"  错误: {result.get('error', 'Unknown error')}")
    
    print("\n测试完成!\n")


def test_directory_processing():
    print("\n" + "="*80)
    print("测试6: 目录处理")
    print("="*80 + "\n")
    
    processor = HumanReadableDocumentProcessor()
    
    test_directory = r'f:\软件开发\00_人类可读\04_历史事件知识库'
    
    result = processor.process_directory(test_directory)
    
    print(f"目录路径: {result.get('directory_path', '')}")
    print(f"总文档数: {result.get('total_documents', 0)}")
    print(f"成功文档数: {result.get('successful_documents', 0)}")
    print(f"失败文档数: {result.get('failed_documents', 0)}")
    
    statistics = result.get('statistics', {})
    print(f"\n统计信息:")
    print(f"  成功文档数: {statistics.get('successful_documents', 0)}")
    print(f"  失败文档数: {statistics.get('failed_documents', 0)}")
    print(f"  总实体数: {statistics.get('total_entities', 0)}")
    print(f"  总关系数: {statistics.get('total_relations', 0)}")
    print(f"  总知识卡片数: {statistics.get('total_knowledge_cards', 0)}")
    print(f"  平均处理时间: {statistics.get('average_processing_time', 0.0):.2f}秒")
    print(f"  平均验证评分: {statistics.get('average_validation_score', 0.0):.2f}")
    print(f"  总错误数: {statistics.get('total_errors', 0)}")
    print(f"  总警告数: {statistics.get('total_warnings', 0)}")
    
    print(f"\n文档类型分布:")
    for doc_type, count in statistics.get('document_type_distribution', {}).items():
        print(f"  {doc_type}: {count}")
    
    print("\n测试完成!\n")


def test_export():
    print("\n" + "="*80)
    print("测试7: 结果导出")
    print("="*80 + "\n")
    
    processor = HumanReadableDocumentProcessor()
    
    test_file = r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md'
    
    result = processor.process_document(test_file)
    
    output_json = r'f:\软件开发\09_人类知识库系统\10_IDP智能文本处理\test_output.json'
    output_markdown = r'f:\软件开发\09_人类知识库系统\10_IDP智能文本处理\test_output.md'
    
    processor.export_results([result], output_json, format='json')
    print(f"JSON结果已导出到: {output_json}")
    
    processor.export_results([result], output_markdown, format='markdown')
    print(f"Markdown结果已导出到: {output_markdown}")
    
    print("\n测试完成!\n")


def test_knowledge_base():
    print("\n" + "="*80)
    print("测试8: 知识库生成")
    print("="*80 + "\n")
    
    processor = HumanReadableDocumentProcessor()
    
    test_files = [
        r'f:\软件开发\00_人类可读\04_历史事件知识库\1643-牛顿.md',
        r'f:\软件开发\00_人类可读\01_报告\系统功能全面遍历报告.md'
    ]
    
    results = processor.batch_process_documents(test_files)
    
    knowledge_base = processor.get_knowledge_base(results)
    
    print(f"文档数: {knowledge_base.get('statistics', {}).get('total_documents', 0)}")
    print(f"实体数: {knowledge_base.get('statistics', {}).get('total_entities', 0)}")
    print(f"关系数: {knowledge_base.get('statistics', {}).get('total_relations', 0)}")
    print(f"知识卡片数: {knowledge_base.get('statistics', {}).get('total_knowledge_cards', 0)}")
    
    print("\n文档列表:")
    for doc in knowledge_base.get('documents', []):
        print(f"  - {doc.get('name', 'Unknown')} ({doc.get('type', 'UNKNOWN')})")
    
    print("\n知识卡片列表:")
    for card in knowledge_base.get('knowledge_cards', [])[:5]:
        print(f"  - {card.get('type', 'UNKNOWN')}: {card.get('name', '')}")
    
    print("\n测试完成!\n")


def main():
    print("\n" + "="*80)
    print("人类可读文档IDP处理系统测试")
    print("="*80)
    
    try:
        test_markdown_parser()
        test_entity_extractor()
        test_document_classifier()
        test_validation_engine()
        test_document_processor()
        test_directory_processing()
        test_export()
        test_knowledge_base()
        
        print("\n" + "="*80)
        print("所有测试完成!")
        print("="*80 + "\n")
        
    except Exception as e:
        logger.error(f"测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
