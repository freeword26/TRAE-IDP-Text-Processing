"""
IDP到Obsidian同步模块
自动将IDP输出同步到Obsidian Vault
"""

import os
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent
from loguru import logger
import json

from idp_system.core.converter.idp_to_obsidian_converter import convert_idp_to_obsidian


class IDPResultFileHandler(FileSystemEventHandler):
    """IDP结果文件处理器"""

    def __init__(self, obsidian_vault_dir: str):
        """初始化处理器"""
        self.obsidian_vault_dir = Path(obsidian_vault_dir)
        self.obsidian_vault_dir.mkdir(parents=True, exist_ok=True)

    def on_created(self, event: FileCreatedEvent):
        """文件创建事件"""
        if event.is_directory:
            return

        # 只处理JSON文件
        if not event.src_path.endswith('.json'):
            return

        logger.info(f"检测到新文件: {event.src_path}")

        # 读取IDP结果文件
        try:
            with open(event.src_path, 'r', encoding='utf-8') as f:
                idp_result = json.load(f)

            # 转换为Obsidian文档
            self._convert_idp_result(idp_result, event.src_path)

        except Exception as e:
            logger.error(f"处理文件失败: {event.src_path}, 错误: {e}")

    def on_modified(self, event: FileModifiedEvent):
        """文件修改事件"""
        if event.is_directory:
            return

        # 只处理JSON文件
        if not event.src_path.endswith('.json'):
            return

        logger.info(f"检测到文件修改: {event.src_path}")

        # 读取IDP结果文件
        try:
            with open(event.src_path, 'r', encoding='utf-8') as f:
                idp_result = json.load(f)

            # 转换为Obsidian文档
            self._convert_idp_result(idp_result, event.src_path)

        except Exception as e:
            logger.error(f"处理文件失败: {event.src_path}, 错误: {e}")

    def _convert_idp_result(self, idp_result: Dict[str, Any], source_file: str):
        """转换IDP结果为Obsidian文档"""
        try:
            # 提取IDP处理结果
            ocr_result = idp_result.get('ocr_result', {})
            ner_result = idp_result.get('ner_result', {})
            classify_result = idp_result.get('classify_result', {})
            validate_result = idp_result.get('validate_result', {})

            # 获取原始文档路径
            original_document = idp_result.get('original_document', source_file)

            # 转换为Obsidian文档
            output_file = convert_idp_to_obsidian(
                ocr_result,
                ner_result,
                classify_result,
                validate_result,
                str(self.obsidian_vault_dir),
                original_document
            )

            logger.info(f"转换成功: {output_file}")

        except Exception as e:
            logger.error(f"转换失败: {e}")


class IDPObsidianSync:
    """IDP到Obsidian同步器"""

    def __init__(
        self,
        idp_output_dir: str,
        obsidian_vault_dir: str,
        auto_sync: bool = True
    ):
        """
        初始化同步器

        Args:
            idp_output_dir: IDP输出目录
            obsidian_vault_dir: Obsidian Vault目录
            auto_sync: 是否自动同步
        """
        self.idp_output_dir = Path(idp_output_dir)
        self.obsidian_vault_dir = Path(obsidian_vault_dir)
        self.auto_sync = auto_sync
        self.observer = None

        # 创建目录
        self.idp_output_dir.mkdir(parents=True, exist_ok=True)
        self.obsidian_vault_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"IDP输出目录: {self.idp_output_dir}")
        logger.info(f"Obsidian Vault目录: {self.obsidian_vault_dir}")

    def start_sync(self):
        """启动自动同步"""
        if not self.auto_sync:
            logger.info("自动同步已禁用")
            return

        # 创建文件处理器
        event_handler = IDPResultFileHandler(str(self.obsidian_vault_dir))

        # 创建观察者
        self.observer = Observer()
        self.observer.schedule(event_handler, str(self.idp_output_dir), recursive=True)

        # 启动观察者
        self.observer.start()

        logger.info("自动同步已启动")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_sync()

    def stop_sync(self):
        """停止自动同步"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            logger.info("自动同步已停止")

    def sync_all(self):
        """同步所有IDP输出文件"""
        logger.info("开始同步所有IDP输出文件")

        # 查找所有JSON文件
        json_files = list(self.idp_output_dir.rglob("*.json"))

        logger.info(f"找到 {len(json_files)} 个IDP结果文件")

        # 同步每个文件
        for json_file in json_files:
            try:
                # 读取IDP结果文件
                with open(json_file, 'r', encoding='utf-8') as f:
                    idp_result = json.load(f)

                # 提取IDP处理结果
                ocr_result = idp_result.get('ocr_result', {})
                ner_result = idp_result.get('ner_result', {})
                classify_result = idp_result.get('classify_result', {})
                validate_result = idp_result.get('validate_result', {})

                # 获取原始文档路径
                original_document = idp_result.get('original_document', str(json_file))

                # 转换为Obsidian文档
                output_file = convert_idp_to_obsidian(
                    ocr_result,
                    ner_result,
                    classify_result,
                    validate_result,
                    str(self.obsidian_vault_dir),
                    original_document
                )

                logger.info(f"同步成功: {output_file}")

            except Exception as e:
                logger.error(f"同步失败: {json_file}, 错误: {e}")

        logger.info("同步完成")

    def sync_file(self, idp_result_file: str):
        """同步单个IDP结果文件"""
        logger.info(f"开始同步文件: {idp_result_file}")

        try:
            # 读取IDP结果文件
            with open(idp_result_file, 'r', encoding='utf-8') as f:
                idp_result = json.load(f)

            # 提取IDP处理结果
            ocr_result = idp_result.get('ocr_result', {})
            ner_result = idp_result.get('ner_result', {})
            classify_result = idp_result.get('classify_result', {})
            validate_result = idp_result.get('validate_result', {})

            # 获取原始文档路径
            original_document = idp_result.get('original_document', idp_result_file)

            # 转换为Obsidian文档
            output_file = convert_idp_to_obsidian(
                ocr_result,
                ner_result,
                classify_result,
                validate_result,
                str(self.obsidian_vault_dir),
                original_document
            )

            logger.info(f"同步成功: {output_file}")

            return output_file

        except Exception as e:
            logger.error(f"同步失败: {idp_result_file}, 错误: {e}")
            return None


def sync_idp_to_obsidian(
    idp_output_dir: str,
    obsidian_vault_dir: str,
    auto_sync: bool = False
) -> IDPObsidianSync:
    """
    同步IDP输出到Obsidian Vault（便捷函数）

    Args:
        idp_output_dir: IDP输出目录
        obsidian_vault_dir: Obsidian Vault目录
        auto_sync: 是否自动同步

    Returns:
        同步器实例
    """
    sync = IDPObsidianSync(idp_output_dir, obsidian_vault_dir, auto_sync)

    if auto_sync:
        sync.start_sync()

    return sync


if __name__ == "__main__":
    # 测试代码
    idp_output_dir = "F:/软件开发/8_集成层/IDP智能文本处理/idp_system/data/output"
    obsidian_vault_dir = "F:/Obsidian Vault/00_Inbox_待审计"

    # 创建同步器
    sync = sync_idp_to_obsidian(idp_output_dir, obsidian_vault_dir, auto_sync=False)

    # 同步所有文件
    sync.sync_all()