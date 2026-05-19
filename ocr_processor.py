from typing import List, Dict, Any, Optional, Union
import numpy as np
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCRProcessor:
    def __init__(self, engine: str = 'tesseract', config: Dict[str, Any] = None):
        self.engine = engine
        self.config = config or {}
        
        self._initialize_engine()
        
        logger.info(f"OCRProcessor initialized with engine: {engine}")
    
    def _initialize_engine(self):
        if self.engine == 'tesseract':
            try:
                import pytesseract
                self.pytesseract = pytesseract
                logger.info("Tesseract OCR engine initialized")
            except ImportError:
                logger.warning("pytesseract not installed, using fallback")
                self.pytesseract = None
        elif self.engine == 'paddleocr':
            try:
                from paddleocr import PaddleOCR
                self.paddle_ocr = PaddleOCR(use_angle_cls=True, lang='ch')
                logger.info("PaddleOCR engine initialized")
            except ImportError:
                logger.warning("paddleocr not installed, using fallback")
                self.paddle_ocr = None
        else:
            logger.warning(f"Unknown OCR engine: {self.engine}, using fallback")
            self.pytesseract = None
            self.paddle_ocr = None
    
    def preprocess_image(self, image: Union[str, Image.Image]) -> Image.Image:
        if isinstance(image, str):
            image = Image.open(image)
        
        image = image.convert('RGB')
        
        if self.config.get('auto_rotate', False):
            image = self._auto_rotate(image)
        
        if self.config.get('denoise', False):
            image = self._denoise(image)
        
        if self.config.get('enhance_contrast', False):
            image = self._enhance_contrast(image)
        
        return image
    
    def _auto_rotate(self, image: Image.Image) -> Image.Image:
        try:
            import cv2
            import numpy as np
            
            img_array = np.array(image)
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            gray = cv2.bitwise_not(gray)
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
            coords = np.column_stack(np.where(thresh > 0))
            angle = cv2.minAreaRect(coords)[-1]
            
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            
            (h, w) = img_array.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(img_array, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            
            return Image.fromarray(rotated)
        except Exception as e:
            logger.warning(f"Auto rotation failed: {e}")
            return image
    
    def _denoise(self, image: Image.Image) -> Image.Image:
        try:
            import cv2
            import numpy as np
            
            img_array = np.array(image)
            denoised = cv2.fastNlMeansDenoisingColored(img_array, None, 10, 10, 7, 21)
            
            return Image.fromarray(denoised)
        except Exception as e:
            logger.warning(f"Denoise failed: {e}")
            return image
    
    def _enhance_contrast(self, image: Image.Image) -> Image.Image:
        try:
            from PIL import ImageEnhance
            
            enhancer = ImageEnhance.Contrast(image)
            enhanced = enhancer.enhance(1.5)
            
            return enhanced
        except Exception as e:
            logger.warning(f"Contrast enhancement failed: {e}")
            return image
    
    def extract_text(self, image: Union[str, Image.Image], 
                   preprocess: bool = True) -> Dict[str, Any]:
        if preprocess:
            image = self.preprocess_image(image)
        
        if self.engine == 'tesseract' and self.pytesseract:
            return self._extract_with_tesseract(image)
        elif self.engine == 'paddleocr' and self.paddle_ocr:
            return self._extract_with_paddleocr(image)
        else:
            return self._extract_fallback(image)
    
    def _extract_with_tesseract(self, image: Image.Image) -> Dict[str, Any]:
        try:
            text = self.pytesseract.image_to_string(
                image,
                lang='chi_sim+eng',
                config='--psm 6'
            )
            
            confidence = self.pytesseract.image_to_data(
                image,
                output_type=self.pytesseract.Output.DICT
            )
            
            avg_confidence = np.mean([c for c in confidence['conf'] if c != -1])
            
            return {
                'text': text,
                'confidence': avg_confidence,
                'engine': 'tesseract',
                'details': confidence
            }
        except Exception as e:
            logger.error(f"Tesseract extraction failed: {e}")
            return self._extract_fallback(image)
    
    def _extract_with_paddleocr(self, image: Image.Image) -> Dict[str, Any]:
        try:
            import numpy as np
            
            img_array = np.array(image)
            result = self.paddle_ocr.ocr(img_array, cls=True)
            
            texts = []
            confidences = []
            boxes = []
            
            for line in result[0]:
                box, (text, confidence) = line
                texts.append(text)
                confidences.append(confidence)
                boxes.append(box)
            
            full_text = '\n'.join(texts)
            avg_confidence = np.mean(confidences) if confidences else 0.0
            
            return {
                'text': full_text,
                'confidence': avg_confidence,
                'engine': 'paddleocr',
                'details': {
                    'texts': texts,
                    'confidences': confidences,
                    'boxes': boxes
                }
            }
        except Exception as e:
            logger.error(f"PaddleOCR extraction failed: {e}")
            return self._extract_fallback(image)
    
    def _extract_fallback(self, image: Image.Image) -> Dict[str, Any]:
        logger.warning("Using fallback OCR (simulated)")
        
        return {
            'text': '',
            'confidence': 0.0,
            'engine': 'fallback',
            'details': {}
        }
    
    def extract_text_with_layout(self, image: Union[str, Image.Image],
                              preprocess: bool = True) -> Dict[str, Any]:
        result = self.extract_text(image, preprocess)
        
        if self.engine == 'paddleocr' and 'details' in result:
            details = result['details']
            
            layout_info = []
            for i, (text, confidence, box) in enumerate(zip(
                details.get('texts', []),
                details.get('confidences', []),
                details.get('boxes', [])
            )):
                layout_info.append({
                    'text': text,
                    'confidence': confidence,
                    'box': box,
                    'position': self._calculate_position(box)
                })
            
            result['layout'] = layout_info
        
        return result
    
    def _calculate_position(self, box: List[List[float]]) -> Dict[str, float]:
        if not box or len(box) < 4:
            return {'x': 0, 'y': 0, 'width': 0, 'height': 0}
        
        x_coords = [point[0] for point in box]
        y_coords = [point[1] for point in box]
        
        return {
            'x': min(x_coords),
            'y': min(y_coords),
            'width': max(x_coords) - min(x_coords),
            'height': max(y_coords) - min(y_coords)
        }
    
    def batch_extract(self, images: List[Union[str, Image.Image]],
                   preprocess: bool = True) -> List[Dict[str, Any]]:
        results = []
        
        for i, image in enumerate(images):
            logger.info(f"Processing image {i+1}/{len(images)}")
            result = self.extract_text(image, preprocess)
            results.append(result)
        
        return results


if __name__ == "__main__":
    processor = OCRProcessor(engine='tesseract')
    
    test_image = Image.new('RGB', (800, 600), color='white')
    
    result = processor.extract_text(test_image)
    print(f"OCR Result: {result}")