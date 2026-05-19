from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentClassifier:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.document_types = {
            'CONTRACT': '合同',
            'INVOICE': '发票',
            'REPORT': '报告',
            'FORM': '表单',
            'CERTIFICATE': '证书',
            'RESUME': '简历',
            'ID_CARD': '身份证',
            'BANK_STATEMENT': '银行流水',
            'FINANCIAL_REPORT': '财务报表',
            'PURCHASE_ORDER': '采购订单',
            'RECEIPT': '收据',
            'AGREEMENT': '协议',
            'NOTICE': '通知',
            'MANUAL': '手册',
            'SPECIFICATION': '规格书',
            'OTHER': '其他'
        }
        
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            ngram_range=(1, 2),
            stop_words=None
        )
        
        self.classifier = MultinomialNB()
        self.is_trained = False
        
        self._initialize_keywords()
        
        logger.info("DocumentClassifier initialized")
    
    def _initialize_keywords(self):
        self.type_keywords = {
            'CONTRACT': [
                '合同', '协议', '甲方', '乙方', '签署', '违约', '责任',
                '条款', '期限', '履行', '终止', '解除', '赔偿'
            ],
            'INVOICE': [
                '发票', '开票', '税号', '金额', '税率', '价税合计',
                '购买方', '销售方', '货物', '服务', '日期'
            ],
            'REPORT': [
                '报告', '总结', '分析', '结论', '建议', '评估',
                '调查', '研究', '数据', '趋势', '预测'
            ],
            'FORM': [
                '表单', '表格', '填写', '申请', '登记', '申报',
                '审批', '审核', '签字', '盖章', '日期'
            ],
            'CERTIFICATE': [
                '证书', '证明', '资质', '认证', '授权', '许可',
                '编号', '颁发', '有效期', '机构', '印章'
            ],
            'RESUME': [
                '简历', '个人', '教育', '工作', '经历', '技能',
                '学历', '学位', '专业', '联系方式', '求职'
            ],
            'ID_CARD': [
                '身份证', '姓名', '性别', '民族', '出生', '住址',
                '公民身份', '号码', '签发', '有效期'
            ],
            'BANK_STATEMENT': [
                '银行', '流水', '账户', '交易', '余额', '存入',
                '支出', '日期', '摘要', '对方户名'
            ],
            'FINANCIAL_REPORT': [
                '财务', '报表', '资产负债', '利润', '现金流量',
                '营业收入', '净利润', '资产总额', '负债', '股东权益'
            ],
            'PURCHASE_ORDER': [
                '采购', '订单', '供应商', '商品', '数量', '单价',
                '总计', '交货', '付款', '条件'
            ],
            'RECEIPT': [
                '收据', '收到', '金额', '收款人', '付款人',
                '事由', '日期', '编号'
            ],
            'AGREEMENT': [
                '协议', '约定', '合作', '条款', '义务', '权利',
                '保密', '知识产权', '争议', '解决'
            ],
            'NOTICE': [
                '通知', '公告', '告知', '声明', '通告',
                '事宜', '时间', '地点', '事项'
            ],
            'MANUAL': [
                '手册', '指南', '操作', '说明', '步骤',
                '流程', '方法', '注意', '警告'
            ],
            'SPECIFICATION': [
                '规格', '技术', '参数', '指标', '性能',
                '标准', '要求', '测试', '验证'
            ]
        }
    
    def train(self, texts: List[str], labels: List[str]):
        logger.info(f"Training classifier with {len(texts)} samples...")
        
        X = self.vectorizer.fit_transform(texts)
        y = np.array(labels)
        
        self.classifier.fit(X, y)
        self.is_trained = True
        
        logger.info("Classifier training completed")
    
    def predict(self, text: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.is_trained:
            logger.warning("Classifier not trained, using keyword-based prediction")
            return self._predict_by_keywords(text, top_k)
        
        X = self.vectorizer.transform([text])
        probabilities = self.classifier.predict_proba(X)[0]
        
        classes = self.classifier.classes_
        sorted_indices = np.argsort(probabilities)[::-1][:top_k]
        
        predictions = []
        for idx in sorted_indices:
            predictions.append({
                'type': classes[idx],
                'type_name': self.document_types.get(classes[idx], classes[idx]),
                'confidence': float(probabilities[idx])
            })
        
        return predictions
    
    def _predict_by_keywords(self, text: str, top_k: int = 3) -> List[Dict[str, Any]]:
        scores = {}
        
        for doc_type, keywords in self.type_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in text:
                    score += 1
            scores[doc_type] = score
        
        sorted_types = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        predictions = []
        for doc_type, score in sorted_types[:top_k]:
            confidence = min(score / 10.0, 1.0)
            predictions.append({
                'type': doc_type,
                'type_name': self.document_types.get(doc_type, doc_type),
                'confidence': confidence
            })
        
        return predictions
    
    def batch_predict(self, texts: List[str], 
                    top_k: int = 3) -> List[List[Dict[str, Any]]]:
        results = []
        
        for text in texts:
            predictions = self.predict(text, top_k)
            results.append(predictions)
        
        return results
    
    def classify_document(self, text: str, 
                       layout_result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        predictions = self.predict(text, top_k=3)
        
        top_prediction = predictions[0]
        
        result = {
            'predicted_type': top_prediction['type'],
            'predicted_type_name': top_prediction['type_name'],
            'confidence': top_prediction['confidence'],
            'all_predictions': predictions,
            'method': 'model' if self.is_trained else 'keyword'
        }
        
        if layout_result:
            structure = layout_result.get('structure', {})
            result['layout_evidence'] = self._analyze_layout_evidence(structure)
        
        return result
    
    def _analyze_layout_evidence(self, structure: Dict[str, Any]) -> Dict[str, Any]:
        evidence = {}
        
        if structure.get('titles'):
            titles = structure['titles']
            title_texts = [t['text'] for t in titles]
            evidence['has_titles'] = len(title_texts) > 0
            evidence['title_keywords'] = self._extract_title_keywords(title_texts)
        
        if structure.get('tables'):
            evidence['has_tables'] = len(structure['tables']) > 0
            evidence['table_count'] = len(structure['tables'])
        
        if structure.get('signatures'):
            evidence['has_signatures'] = len(structure['signatures']) > 0
        
        if structure.get('stamps'):
            evidence['has_stamps'] = len(structure['stamps']) > 0
        
        return evidence
    
    def _extract_title_keywords(self, titles: List[str]) -> List[str]:
        keywords = []
        
        for title in titles:
            for doc_type, type_keywords in self.type_keywords.items():
                for keyword in type_keywords:
                    if keyword in title and keyword not in keywords:
                        keywords.append(keyword)
        
        return keywords
    
    def save_model(self, save_path: str):
        import joblib
        
        model_data = {
            'vectorizer': self.vectorizer,
            'classifier': self.classifier,
            'is_trained': self.is_trained,
            'document_types': self.document_types,
            'type_keywords': self.type_keywords
        }
        
        joblib.dump(model_data, save_path)
        logger.info(f"Model saved to: {save_path}")
    
    def load_model(self, load_path: str):
        import joblib
        
        model_data = joblib.load(load_path)
        
        self.vectorizer = model_data['vectorizer']
        self.classifier = model_data['classifier']
        self.is_trained = model_data['is_trained']
        self.document_types = model_data['document_types']
        self.type_keywords = model_data['type_keywords']
        
        logger.info(f"Model loaded from: {load_path}")


if __name__ == "__main__":
    classifier = DocumentClassifier()
    
    test_texts = [
        "本合同由甲方北京某某科技有限公司与乙方上海某某股份有限公司签署",
        "发票号码：12345678，开票日期：2024年1月1日，金额：¥10,000.00",
        "2023年度财务报告，营业收入：1亿元，净利润：2000万元",
        "采购订单：商品A，数量100，单价¥50，总计¥5,000"
    ]
    
    test_labels = ['CONTRACT', 'INVOICE', 'FINANCIAL_REPORT', 'PURCHASE_ORDER']
    
    classifier.train(test_texts, test_labels)
    
    test_text = "本协议由双方签署，约定服务期限为1年，违约金比例为30%"
    predictions = classifier.predict(test_text, top_k=3)
    
    print(f"Predictions:")
    for pred in predictions:
        print(f"  {pred['type_name']}: {pred['confidence']:.2f}")