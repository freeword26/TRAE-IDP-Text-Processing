"""
OCR处理模块
提供文字识别功能，支持Tesseract和PaddleOCR
"""

import pytesseract
from PIL import Image
from paddleocr import PaddleOCR
import numpy as np
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from loguru import logger
import cv2
import time
import os

@dataclass
class OCRResult:
    """OCR处理结果"""
    text: str
    confidence: float
    boxes: List[List[int]]
    language: str
    processing_time: float

class OCRProcessor:
    """OCR处理器"""
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """初始化OCR处理器"""
        if tesseract_path and os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        # 初始化Tesseract配置
        self.tesseract_config = r'--oem 3 --psm 6'
        
        # 初始化PaddleOCR
        try:
            self.paddle_ocr = PaddleOCR(
                use_angle_cls=True,
                lang='ch',
                use_gpu=False,
                show_log=False
            )
            logger.info("PaddleOCR初始化成功")
        except Exception as e:
            logger.warning(f"PaddleOCR初始化失败: {e}")
            self.paddle_ocr = None
        
        logger.info("OCR处理器初始化完成")
    
    def process_image_tesseract(
        self, 
        image_path: str,
        language: str = 'chi_sim+eng'
    ) -> OCRResult:
        """使用Tesseract处理图片"""
        start_time = time.time()
        
        try:
            # 打开图片
            image = Image.open(image_path)
            
            # OCR识别
            text = pytesseract.image_to_string(
                image, 
                lang=language,
                config=self.tesseract_config
            )
            
            # 获取置信度
            data = pytesseract.image_to_data(
                image, 
                lang=language,
                config=self.tesseract_config,
                output_type=pytesseract.Output.DICT
            )
            
            # 计算平均置信度
            confidences = [int(conf) for conf in data['conf'] if conf != '-1']
            avg_confidence = np.mean(confidences) / 100.0 if confidences else 0.0
            
            # 获取文本框
            boxes = []
            for i in range(len(data['text'])):
                if data['text'][i].strip():
                    left = data['left'][i]
                    top = data['top'][i]
                    width = data['width'][i]
                    height = data['height'][i]
                    boxes.append([left, top, left + width, top + height])
            
            processing_time = time.time() - start_time
            
            logger.info(f"Tesseract OCR处理完成: {image_path}, 耗时: {processing_time:.2f}s")
            
            return OCRResult(
                text=text.strip(),
                confidence=avg_confidence,
                boxes=boxes,
                language=language,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Tesseract OCR处理失败: {e}")
            raise
    
    def process_image_paddleocr(
        self, 
        image_path: str
    ) -> OCRResult:
        """使用PaddleOCR处理图片"""
        start_time = time.time()
        
        if not self.paddle_ocr:
            raise ValueError("PaddleOCR未初始化")
        
        try:
            # OCR识别
            result = self.paddle_ocr.ocr(image_path, cls=True)
            
            # 提取文本和置信度
            texts = []
            confidences = []
            boxes = []
            
            if result and result[0]:
                for line in result[0]:
                    box = line[0]
                    text_info = line[1]
                    text = text_info[0]
                    confidence = text_info[1]
                    
                    texts.append(text)
                    confidences.append(confidence)
                    boxes.append([int(p[0]) for p in box])
            
            full_text = '\n'.join(texts)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            processing_time = time.time() - start_time
            
            logger.info(f"PaddleOCR处理完成: {image_path}, 耗时: {processing_time:.2f}s")
            
            return OCRResult(
                text=full_text,
                confidence=avg_confidence,
                boxes=boxes,
                language='ch',
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"PaddleOCR处理失败: {e}")
            raise
    
    def process_image_auto(
        self, 
        image_path: str,
        language: str = 'ch'
    ) -> OCRResult:
        """自动选择OCR引擎处理图片"""
        # 检测图片语言
        if language == 'ch':
            # 中文使用PaddleOCR
            return self.process_image_paddleocr(image_path)
        else:
            # 英文使用Tesseract
            return self.process_image_tesseract(image_path, language='eng')
    
    def preprocess_image(
        self, 
        image_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """图片预处理"""
        try:
            # 读取图片
            image = cv2.imread(image_path)
            
            if image is None:
                raise ValueError(f"无法读取图片: {image_path}")
            
            # 灰度化
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # 降噪
            denoised = cv2.fastNlMeansDenoising(gray)
            
            # 二值化
            _, binary = cv2.threshold(
                denoised, 
                0, 
                255, 
                cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )
            
            # 保存或返回
            if output_path:
                cv2.imwrite(output_path, binary)
                return output_path
            else:
                return binary
                
        except Exception as e:
            logger.error(f"图片预处理失败: {e}")
            raise

# 创建全局OCR处理器实例
ocr_processor = OCRProcessor(tesseract_path="C:/Program Files/Tesseract-OCR/tesseract.exe")