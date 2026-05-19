"""
IDP智能文本处理系统启动脚本
快速启动IDP系统，提供命令行接口
"""

import sys
import os
import argparse
from pathlib import Path
from loguru import logger

# 添加项目路径到系统路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from idp_system import (
        ocr_processor,
        layout_analyzer,
        ner_extractor,
        document_classifier,
        data_validator,
        feedback_loop,
        convert_idp_to_obsidian,
        sync_idp_to_obsidian
    )
except ImportError as e:
    logger.error(f"导入IDP模块失败: {e}")
    logger.error("请确保已安装所有依赖包: pip install -r requirements.txt")
    sys.exit(1)

def process_document_ocr(image_path: str, engine: str = "auto"):
    """处理文档的OCR"""
    try:
        logger.info(f"开始处理文档: {image_path}")
        
        # 选择OCR引擎
        if engine == "tesseract":
            result = ocr_processor.process_image_tesseract(image_path)
        elif engine == "paddleocr":
            result = ocr_processor.process_image_paddleocr(image_path)
        else:
            result = ocr_processor.process_image_auto(image_path)
        
        # 输出结果
        print("\n" + "="*50)
        print("OCR处理结果")
        print("="*50)
        print(f"识别文本:\n{result.text}")
        print(f"\n置信度: {result.confidence:.2f}")
        print(f"语言: {result.language}")
        print(f"处理时间: {result.processing_time:.2f}秒")
        print("="*50 + "\n")
        
        # 保存结果
        output_file = Path(image_path).stem + "_ocr.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result.text)
        
        logger.info(f"OCR结果已保存到: {output_file}")
        
        return result
        
    except Exception as e:
        logger.error(f"OCR处理失败: {e}")
        raise

def process_document_ner(text: str):
    """处理文档的实体抽取"""
    try:
        logger.info("开始实体抽取...")
        
        # 抽取实体
        result = ner_extractor.extract_entities(text)
        
        # 输出结果
        print("\n" + "="*50)
        print("实体抽取结果")
        print("="*50)
        print(f"抽取到 {len(result.entities)} 个实体:")
        for entity in result.entities:
            print(f"  - {entity.type}: {entity.text} (置信度: {entity.confidence:.2f})")
        
        print(f"\n抽取到 {len(result.relations)} 个关系:")
        for relation in result.relations:
            print(f"  - {relation['source']} -> {relation['type']} -> {relation['target']}")
        
        print(f"\n处理时间: {result.processing_time:.2f}秒")
        print("="*50 + "\n")
        
        logger.info(f"实体抽取完成: {len(result.entities)}个实体")
        
        return result
        
    except Exception as e:
        logger.error(f"实体抽取失败: {e}")
        raise

def process_document_classification(text: str):
    """处理文档的分类"""
    try:
        logger.info("开始文档分类...")
        
        # 分类文档
        result = document_classifier.predict(text, return_all=True)
        
        # 输出结果
        print("\n" + "="*50)
        print("文档分类结果")
        print("="*50)
        print(f"分类结果: {result.category}")
        print(f"置信度: {result.confidence:.2f}")
        
        if result.categories:
            print("\n所有类别概率:")
            for category, prob in sorted(result.categories.items(), key=lambda x: x[1], reverse=True):
                print(f"  - {category}: {prob:.4f}")
        
        print(f"\n处理时间: {result.processing_time:.2f}秒")
        print("="*50 + "\n")
        
        logger.info(f"文档分类完成: {result.category}")
        
        return result
        
    except Exception as e:
        logger.error(f"文档分类失败: {e}")
        raise

def process_document_validation(data: dict):
    """处理文档的数据验证"""
    try:
        logger.info("开始数据验证...")
        
        # 验证数据
        result = data_validator.validate(data)
        
        # 输出结果
        print("\n" + "="*50)
        print("数据验证结果")
        print("="*50)
        print(f"验证结果: {'通过' if result.is_valid else '失败'}")
        
        if result.errors:
            print(f"\n错误 ({len(result.errors)}):")
            for error in result.errors:
                print(f"  - {error}")
        
        if result.warnings:
            print(f"\n警告 ({len(result.warnings)}):")
            for warning in result.warnings:
                print(f"  - {warning}")
        
        print(f"\n处理时间: {result.processing_time:.2f}秒")
        print("="*50 + "\n")
        
        logger.info(f"数据验证完成: {'通过' if result.is_valid else '失败'}")
        
        return result
        
    except Exception as e:
        logger.error(f"数据验证失败: {e}")
        raise

def process_document_complete(image_path: str, sync_to_obsidian: bool = False, obsidian_vault: str = ""):
    """完整处理文档"""
    try:
        logger.info(f"开始完整处理文档: {image_path}")
        
        # 1. OCR处理
        print("\n步骤1: OCR文字识别")
        ocr_result = process_document_ocr(image_path)
        
        # 2. 实体抽取
        print("\n步骤2: 实体抽取")
        ner_result = process_document_ner(ocr_result.text)
        
        # 3. 文档分类
        print("\n步骤3: 文档分类")
        classify_result = process_document_classification(ocr_result.text)
        
        # 4. 数据验证
        print("\n步骤4: 数据验证")
        validation_data = {
            "text": ocr_result.text,
            "entities": [
                {
                    "type": e.type,
                    "text": e.text,
                    "start": e.start,
                    "end": e.end,
                    "confidence": e.confidence
                }
                for e in ner_result.entities
            ],
            "category": classify_result.category
        }
        validate_result = process_document_validation(validation_data)
        
        # 5. 生成总结报告
        print("\n" + "="*50)
        print("处理总结")
        print("="*50)
        print(f"OCR识别: {len(ocr_result.text)} 字符, 置信度: {ocr_result.confidence:.2f}")
        print(f"实体抽取: {len(ner_result.entities)} 个实体, {len(ner_result.relations)} 个关系")
        print(f"文档分类: {classify_result.category}, 置信度: {classify_result.confidence:.2f}")
        print(f"数据验证: {'通过' if validate_result.is_valid else '失败'}")
        print("="*50 + "\n")
        
        # 6. 同步到Obsidian（可选）
        if sync_to_obsidian and obsidian_vault:
            print("\n步骤5: 同步到Obsidian Vault")
            try:
                output_file = convert_idp_to_obsidian(
                    ocr_result.__dict__,
                    ner_result.__dict__,
                    classify_result.__dict__,
                    validate_result.__dict__,
                    obsidian_vault,
                    image_path
                )
                print(f"同步成功: {output_file}")
                logger.info(f"同步到Obsidian成功: {output_file}")
            except Exception as e:
                logger.error(f"同步到Obsidian失败: {e}")
                print(f"同步失败: {e}")
        
        logger.info("文档完整处理完成")
        
        return {
            "ocr": ocr_result,
            "ner": ner_result,
            "classification": classify_result,
            "validation": validate_result
        }
        
    except Exception as e:
        logger.error(f"文档完整处理失败: {e}")
        raise

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="IDP智能文本处理系统")
    parser.add_argument("--ocr", type=str, help="OCR处理图片文件")
    parser.add_argument("--ner", type=str, help="实体抽取文本文件")
    parser.add_argument("--classify", type=str, help="文档分类文本文件")
    parser.add_argument("--validate", type=str, help="数据验证JSON文件")
    parser.add_argument("--complete", type=str, help="完整处理图片文件")
    parser.add_argument("--engine", type=str, default="auto", 
                       choices=["auto", "tesseract", "paddleocr"],
                       help="OCR引擎选择")
    parser.add_argument("--sync-obsidian", action="store_true", help="同步到Obsidian Vault")
    parser.add_argument("--obsidian-vault", type=str, default="F:/Obsidian Vault/00_Inbox_待审计",
                       help="Obsidian Vault目录")
    parser.add_argument("--verbose", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    # 配置日志
    logger.remove()
    logger.add(sys.stderr, level="DEBUG" if args.verbose else "INFO")
    
    # 执行相应功能
    if args.ocr:
        process_document_ocr(args.ocr, args.engine)
    elif args.ner:
        with open(args.ner, 'r', encoding='utf-8') as f:
            text = f.read()
        process_document_ner(text)
    elif args.classify:
        with open(args.classify, 'r', encoding='utf-8') as f:
            text = f.read()
        process_document_classification(text)
    elif args.validate:
        import json
        with open(args.validate, 'r', encoding='utf-8') as f:
            data = json.load(f)
        process_document_validation(data)
    elif args.complete:
        process_document_complete(args.complete, args.sync_obsidian, args.obsidian_vault)
    else:
        parser.print_help()
        print("\n使用示例:")
        print("  python idp_cli.py --ocr image.png")
        print("  python idp_cli.py --ner text.txt")
        print("  python idp_cli.py --classify text.txt")
        print("  python idp_cli.py --validate data.json")
        print("  python idp_cli.py --complete image.png --engine paddleocr")
        print("  python idp_cli.py --complete image.png --sync-obsidian --obsidian-vault \"F:/Obsidian Vault/00_Inbox_待审计\"")

if __name__ == "__main__":
    main()