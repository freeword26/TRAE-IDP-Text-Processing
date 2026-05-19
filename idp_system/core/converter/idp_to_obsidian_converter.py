"""
IDP到Obsidian转换模块
将IDP处理结果转换为Obsidian文档格式
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import hashlib
import json
from loguru import logger


@dataclass
class ObsidianMetadata:
    """Obsidian元数据"""
    activity_status: str = "OK"
    word_count: int = 0
    has_links: bool = False
    legal_fingerprint: str = ""
    source_repository: str = "IDP系统"
    category: str = ""
    idp_confidence: float = 0.0
    idp_processing_time: float = 0.0
    tags: List[str] = None
    created: str = ""
    modified: str = ""
    author: str = "System Manager"

    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if not self.created:
            self.created = datetime.now().strftime("%Y-%m-%d")
        if not self.modified:
            self.modified = datetime.now().strftime("%Y-%m-%d")


class IDPToObsidianConverter:
    """IDP到Obsidian转换器"""

    def __init__(self):
        """初始化转换器"""
        self.entity_type_mapping = {
            "PERSON": "人物",
            "ORG": "组织",
            "LOC": "地点",
            "DATE": "日期",
            "MONEY": "金额",
            "PERCENT": "百分比",
            "TIME": "时间",
            "CARDINAL": "数字",
            "GPE": "地缘政治实体"
        }

    def convert_to_obsidian(
        self,
        ocr_result: Dict[str, Any],
        ner_result: Dict[str, Any],
        classify_result: Dict[str, Any],
        validate_result: Dict[str, Any],
        output_path: str,
        original_document: str = ""
    ) -> str:
        """
        将IDP输出转换为Obsidian文档

        Args:
            ocr_result: OCR处理结果
            ner_result: 实体抽取结果
            classify_result: 文档分类结果
            validate_result: 数据验证结果
            output_path: 输出路径
            original_document: 原始文档路径

        Returns:
            生成的Obsidian文档路径
        """
        logger.info("开始转换IDP输出到Obsidian文档")

        # 生成元数据
        metadata = self._generate_metadata(
            ocr_result,
            ner_result,
            classify_result,
            validate_result
        )

        # 生成文档内容
        content = self._generate_content(
            ocr_result,
            ner_result,
            classify_result,
            validate_result,
            original_document
        )

        # 生成文档
        document = self._generate_document(metadata, content)

        # 生成文件名
        filename = self._generate_filename(classify_result)
        output_file = Path(output_path) / filename

        # 写入文件
        output_file.write_text(document, encoding='utf-8')

        logger.info(f"Obsidian文档生成完成: {output_file}")

        return str(output_file)

    def _generate_metadata(
        self,
        ocr_result: Dict[str, Any],
        ner_result: Dict[str, Any],
        classify_result: Dict[str, Any],
        validate_result: Dict[str, Any]
    ) -> ObsidianMetadata:
        """生成Obsidian元数据"""
        # 计算字数
        text = ocr_result.get('text', '')
        word_count = len(text)

        # 生成指纹
        fingerprint = self._generate_fingerprint(text)

        # 获取分类
        category = classify_result.get('category', '未知')

        # 获取置信度
        confidence = classify_result.get('confidence', 0.0)

        # 获取处理时间
        processing_time = (
            ocr_result.get('processing_time', 0.0) +
            ner_result.get('processing_time', 0.0) +
            classify_result.get('processing_time', 0.0) +
            validate_result.get('processing_time', 0.0)
        )

        # 生成标签
        tags = self._generate_tags(ner_result, category)

        # 创建元数据
        metadata = ObsidianMetadata(
            activity_status="OK" if validate_result.get('is_valid', True) else "ERROR",
            word_count=word_count,
            has_links=len(ner_result.get('entities', [])) > 0,
            legal_fingerprint=fingerprint,
            source_repository="IDP系统",
            category=category,
            idp_confidence=confidence,
            idp_processing_time=processing_time,
            tags=tags,
            created=datetime.now().strftime("%Y-%m-%d"),
            modified=datetime.now().strftime("%Y-%m-%d")
        )

        return metadata

    def _generate_content(
        self,
        ocr_result: Dict[str, Any],
        ner_result: Dict[str, Any],
        classify_result: Dict[str, Any],
        validate_result: Dict[str, Any],
        original_document: str
    ) -> str:
        """生成文档内容"""
        content_parts = []

        # 文档标题
        title = f"IDP-{classify_result.get('category', '文档')}_{datetime.now().strftime('%Y%m%d')}"
        content_parts.append(f"# {title}\n")

        # IDP处理信息
        content_parts.append("## IDP处理信息\n")
        content_parts.append(f"- **处理时间**: {self._format_processing_time(ocr_result, ner_result, classify_result, validate_result)}")
        content_parts.append(f"- **置信度**: {classify_result.get('confidence', 0.0):.2f}")
        content_parts.append(f"- **处理日期**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # 文档内容
        content_parts.append("## 文档内容\n")
        content_parts.append(ocr_result.get('text', '') + "\n")

        # 实体抽取
        entities = ner_result.get('entities', [])
        if entities:
            content_parts.append("## 实体抽取\n")

            # 按类型分组实体
            entities_by_type = self._group_entities_by_type(entities)

            for entity_type, entity_list in entities_by_type.items():
                type_name = self.entity_type_mapping.get(entity_type, entity_type)
                content_parts.append(f"### {type_name}\n")

                for entity in entity_list:
                    entity_text = entity.get('text', '')
                    entity_confidence = entity.get('confidence', 0.0)
                    content_parts.append(f"- [[{entity_text}]] (置信度: {entity_confidence:.2f})")

                content_parts.append("")

        # 实体关系
        relations = ner_result.get('relations', [])
        if relations:
            content_parts.append("## 实体关系\n")

            for relation in relations:
                source = relation.get('source', '')
                target = relation.get('target', '')
                relation_type = relation.get('type', '')
                content_parts.append(f"- [[{source}]] → [[{target}]] (关系类型: {relation_type})")

            content_parts.append("")

        # 数据验证
        content_parts.append("## 数据验证\n")
        is_valid = validate_result.get('is_valid', True)
        content_parts.append(f"- **验证结果**: {'通过' if is_valid else '失败'}")

        errors = validate_result.get('errors', [])
        if errors:
            content_parts.append("- **错误**:")
            for error in errors:
                content_parts.append(f"  - {error}")

        warnings = validate_result.get('warnings', [])
        if warnings:
            content_parts.append("- **警告**:")
            for warning in warnings:
                content_parts.append(f"  - {warning}")

        content_parts.append("")

        # 原始文档
        if original_document:
            content_parts.append("## 原始文档\n")
            content_parts.append(f"路径: {original_document}\n")

        return '\n'.join(content_parts)

    def _generate_document(self, metadata: ObsidianMetadata, content: str) -> str:
        """生成Obsidian文档"""
        document_parts = []

        # YAML frontmatter
        document_parts.append("---")
        document_parts.append(f"activity_status: {metadata.activity_status}")
        document_parts.append(f"word_count: {metadata.word_count}")
        document_parts.append(f"has_links: {str(metadata.has_links).lower()}")
        document_parts.append("---")
        document_parts.append("---")
        document_parts.append(f"legal_fingerprint: {metadata.legal_fingerprint}")
        document_parts.append(f"source_repository: {metadata.source_repository}")
        document_parts.append(f"category: {metadata.category}")
        document_parts.append(f"idp_confidence: {metadata.idp_confidence:.2f}")
        document_parts.append(f"idp_processing_time: {metadata.idp_processing_time:.2f}")
        document_parts.append(f"tags: {json.dumps(metadata.tags, ensure_ascii=False)}")
        document_parts.append(f"created: {metadata.created}")
        document_parts.append(f"modified: {metadata.modified}")
        document_parts.append(f"author: {metadata.author}")
        document_parts.append("---")
        document_parts.append("")
        document_parts.append(content)

        return '\n'.join(document_parts)

    def _generate_filename(self, classify_result: Dict[str, Any]) -> str:
        """生成文件名"""
        category = classify_result.get('category', '文档')
        date = datetime.now().strftime('%Y%m%d')
        timestamp = datetime.now().strftime('%H%M%S')
        return f"IDP-{category}_{date}_{timestamp}.md"

    def _generate_fingerprint(self, text: str) -> str:
        """生成指纹"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()[:16]

    def _generate_tags(self, ner_result: Dict[str, Any], category: str) -> List[str]:
        """生成标签"""
        tags = ["IDP", category]

        # 添加实体类型标签
        entities = ner_result.get('entities', [])
        entity_types = set(entity.get('type', '') for entity in entities)
        for entity_type in entity_types:
            tags.append(entity_type)

        return tags

    def _group_entities_by_type(self, entities: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """按类型分组实体"""
        entities_by_type = {}
        for entity in entities:
            entity_type = entity.get('type', 'UNKNOWN')
            if entity_type not in entities_by_type:
                entities_by_type[entity_type] = []
            entities_by_type[entity_type].append(entity)
        return entities_by_type

    def _format_processing_time(
        self,
        ocr_result: Dict[str, Any],
        ner_result: Dict[str, Any],
        classify_result: Dict[str, Any],
        validate_result: Dict[str, Any]
    ) -> str:
        """格式化处理时间"""
        total_time = (
            ocr_result.get('processing_time', 0.0) +
            ner_result.get('processing_time', 0.0) +
            classify_result.get('processing_time', 0.0) +
            validate_result.get('processing_time', 0.0)
        )
        return f"{total_time:.2f}秒"


def convert_idp_to_obsidian(
    ocr_result: Dict[str, Any],
    ner_result: Dict[str, Any],
    classify_result: Dict[str, Any],
    validate_result: Dict[str, Any],
    output_path: str,
    original_document: str = ""
) -> str:
    """
    将IDP输出转换为Obsidian文档（便捷函数）

    Args:
        ocr_result: OCR处理结果
        ner_result: 实体抽取结果
        classify_result: 文档分类结果
        validate_result: 数据验证结果
        output_path: 输出路径
        original_document: 原始文档路径

    Returns:
        生成的Obsidian文档路径
    """
    converter = IDPToObsidianConverter()
    return converter.convert_to_obsidian(
        ocr_result,
        ner_result,
        classify_result,
        validate_result,
        output_path,
        original_document
    )


if __name__ == "__main__":
    # 测试代码
    ocr_result = {
        "text": "张三在2024年2月25日访问了北京清华大学，花费了100元。",
        "confidence": 0.95,
        "boxes": [[10, 10, 200, 30]],
        "language": "ch",
        "processing_time": 1.23
    }

    ner_result = {
        "entities": [
            {
                "text": "张三",
                "type": "PERSON",
                "start": 0,
                "end": 2,
                "confidence": 0.80
            },
            {
                "text": "北京清华大学",
                "type": "LOC",
                "start": 10,
                "end": 16,
                "confidence": 0.70
            }
        ],
        "relations": [
            {
                "source": "张三",
                "target": "北京清华大学",
                "type": "co_occurrence"
            }
        ],
        "processing_time": 0.45
    }

    classify_result = {
        "category": "报告",
        "confidence": 0.85,
        "categories": {
            "报告": 0.85,
            "SOP": 0.10,
            "方案": 0.05
        },
        "processing_time": 0.32
    }

    validate_result = {
        "is_valid": True,
        "errors": [],
        "warnings": [],
        "processing_time": 0.10
    }

    output_path = "F:/Obsidian Vault/00_Inbox_待审计"
    result = convert_idp_to_obsidian(
        ocr_result,
        ner_result,
        classify_result,
        validate_result,
        output_path,
        "测试文档.png"
    )

    print(f"转换完成: {result}")