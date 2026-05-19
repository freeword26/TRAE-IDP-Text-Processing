from typing import List, Dict, Any, Optional
from datetime import datetime
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ValidationEngine:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.validation_rules = {
            'date': self._validate_dates,
            'money': self._validate_money,
            'percentage': self._validate_percentages,
            'phone': self._validate_phones,
            'email': self._validate_emails,
            'id_card': self._validate_id_cards,
            'tax_id': self._validate_tax_ids,
            'contract_number': self._validate_contract_numbers,
            'consistency': self._validate_consistency,
            'completeness': self._validate_completeness,
            'business_logic': self._validate_business_logic
        }
        
        self._initialize_business_rules()
        
        logger.info("ValidationEngine initialized")
    
    def _initialize_business_rules(self):
        self.business_rules = {
            'CONTRACT': {
                'required_fields': ['合同编号', '甲方', '乙方', '签署日期', '合同金额'],
                'date_rules': {
                    'min_duration_days': 1,
                    'max_duration_years': 50
                },
                'money_rules': {
                    'min_amount': 0,
                    'max_amount': 10000000000
                },
                'percentage_rules': {
                    'max_penalty_rate': 0.5,
                    'max_deposit_rate': 0.5
                }
            },
            'INVOICE': {
                'required_fields': ['发票号码', '开票日期', '购买方', '销售方', '金额'],
                'date_rules': {
                    'max_future_days': 30
                },
                'money_rules': {
                    'min_amount': 0.01,
                    'max_amount': 100000000
                }
            },
            'FINANCIAL_REPORT': {
                'required_fields': ['报告期', '营业收入', '净利润', '资产总额'],
                'consistency_rules': {
                    'assets_equal_liabilities_plus_equity': True,
                    'income_minus_expense_equals_profit': True
                }
            }
        }
    
    def validate(self, extracted_data: Dict[str, Any],
                document_type: Optional[str] = None) -> Dict[str, Any]:
        validation_results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': [],
            'validation_details': {},
            'overall_score': 0.0
        }
        
        for rule_name, rule_func in self.validation_rules.items():
            try:
                rule_result = rule_func(extracted_data, document_type)
                
                validation_results['validation_details'][rule_name] = rule_result
                
                if not rule_result['is_valid']:
                    validation_results['is_valid'] = False
                    validation_results['errors'].extend(rule_result.get('errors', []))
                
                validation_results['warnings'].extend(rule_result.get('warnings', []))
                validation_results['suggestions'].extend(rule_result.get('suggestions', []))
            
            except Exception as e:
                logger.warning(f"Validation rule {rule_name} failed: {e}")
                validation_results['warnings'].append(f"验证规则 {rule_name} 执行失败: {str(e)}")
        
        validation_results['overall_score'] = self._compute_overall_score(validation_results)
        
        return validation_results
    
    def _validate_dates(self, data: Dict[str, Any], 
                       document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        dates = entities.get('DATE', [])
        
        if not dates:
            result['warnings'].append("未找到日期信息")
            return result
        
        for date_entity in dates:
            date_text = date_entity.get('text', '')
            normalized_date = date_entity.get('normalized')
            
            if normalized_date:
                try:
                    date_obj = datetime.strptime(normalized_date, '%Y-%m-%d')
                    
                    if date_obj > datetime.now():
                        result['warnings'].append(f"日期 {date_text} 是未来日期")
                    
                    if date_obj.year < 1900:
                        result['errors'].append(f"日期 {date_text} 过早，可能不正确")
                        result['is_valid'] = False
                
                except Exception as e:
                    result['warnings'].append(f"日期 {date_text} 格式无法解析: {str(e)}")
        
        return result
    
    def _validate_money(self, data: Dict[str, Any], 
                      document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        money_list = entities.get('MONEY', [])
        
        if not money_list:
            result['warnings'].append("未找到金额信息")
            return result
        
        for money_entity in money_list:
            money_text = money_entity.get('text', '')
            normalized_money = money_entity.get('normalized')
            
            if normalized_money is None:
                result['warnings'].append(f"金额 {money_text} 无法解析")
                continue
            
            if normalized_money < 0:
                result['errors'].append(f"金额 {money_text} 为负数")
                result['is_valid'] = False
            
            if normalized_money > 10000000000:
                result['warnings'].append(f"金额 {money_text} 过大，请确认")
        
        return result
    
    def _validate_percentages(self, data: Dict[str, Any], 
                           document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        percentages = entities.get('PERCENT', [])
        
        if not percentages:
            return result
        
        for percent_entity in percentages:
            percent_text = percent_entity.get('text', '')
            normalized_percent = percent_entity.get('normalized')
            
            if normalized_percent is None:
                result['warnings'].append(f"百分比 {percent_text} 无法解析")
                continue
            
            if normalized_percent < 0:
                result['errors'].append(f"百分比 {percent_text} 为负数")
                result['is_valid'] = False
            
            if normalized_percent > 100:
                result['warnings'].append(f"百分比 {percent_text} 超过100%")
        
        return result
    
    def _validate_phones(self, data: Dict[str, Any], 
                        document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        phones = entities.get('PHONE', [])
        
        if not phones:
            return result
        
        for phone_entity in phones:
            phone_text = phone_entity.get('text', '')
            
            if not re.match(r'^1[3-9]\d{9}$', phone_text.replace('-', '').replace(' ', '')):
                result['warnings'].append(f"电话号码 {phone_text} 格式可能不正确")
        
        return result
    
    def _validate_emails(self, data: Dict[str, Any], 
                        document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        emails = entities.get('EMAIL', [])
        
        if not emails:
            return result
        
        for email_entity in emails:
            email_text = email_entity.get('text', '')
            
            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email_text):
                result['warnings'].append(f"邮箱 {email_text} 格式不正确")
        
        return result
    
    def _validate_id_cards(self, data: Dict[str, Any], 
                         document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        id_cards = entities.get('ID_CARD', [])
        
        if not id_cards:
            return result
        
        for id_card_entity in id_cards:
            id_card_text = id_card_entity.get('text', '')
            
            if not re.match(r'^[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]$', id_card_text):
                result['warnings'].append(f"身份证号 {id_card_text} 格式不正确")
        
        return result
    
    def _validate_tax_ids(self, data: Dict[str, Any], 
                        document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        tax_ids = entities.get('TAX_ID', [])
        
        if not tax_ids:
            return result
        
        for tax_id_entity in tax_ids:
            tax_id_text = tax_id_entity.get('text', '')
            
            if not re.match(r'^\d{15}$|^[0-9A-Z]{18,20}$', tax_id_text):
                result['warnings'].append(f"税号 {tax_id_text} 格式不正确")
        
        return result
    
    def _validate_contract_numbers(self, data: Dict[str, Any], 
                                document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        contract_numbers = entities.get('CONTRACT_NUMBER', [])
        
        if not contract_numbers:
            return result
        
        for contract_number_entity in contract_numbers:
            contract_number_text = contract_number_entity.get('text', '')
            
            if len(contract_number_text) < 8 or len(contract_number_text) > 20:
                result['warnings'].append(f"合同号 {contract_number_text} 长度可能不正确")
        
        return result
    
    def _validate_consistency(self, data: Dict[str, Any], 
                            document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        entities = data.get('entities', {})
        
        dates = entities.get('DATE', [])
        if len(dates) > 1:
            date_values = [d.get('normalized') for d in dates if d.get('normalized')]
            if date_values:
                date_values.sort()
                if date_values[-1] < date_values[0]:
                    result['warnings'].append("日期顺序可能不一致")
        
        companies = entities.get('COMPANY', [])
        if len(companies) > 1:
            company_names = [c['text'] for c in companies]
            if len(set(company_names)) < len(company_names):
                result['warnings'].append("存在重复的公司名称")
        
        return result
    
    def _validate_completeness(self, data: Dict[str, Any], 
                             document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        if not document_type or document_type not in self.business_rules:
            return result
        
        rules = self.business_rules[document_type]
        required_fields = rules.get('required_fields', [])
        
        entities = data.get('entities', {})
        
        for field in required_fields:
            field_found = False
            
            for entity_type, entity_list in entities.items():
                for entity in entity_list:
                    if field in entity.get('text', ''):
                        field_found = True
                        break
                if field_found:
                    break
            
            if not field_found:
                result['warnings'].append(f"缺少必填字段: {field}")
        
        return result
    
    def _validate_business_logic(self, data: Dict[str, Any], 
                               document_type: Optional[str] = None) -> Dict[str, Any]:
        result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        if not document_type or document_type not in self.business_rules:
            return result
        
        rules = self.business_rules[document_type]
        entities = data.get('entities', {})
        
        if document_type == 'CONTRACT':
            percentages = entities.get('PERCENT', [])
            for percent_entity in percentages:
                percent_text = percent_entity.get('text', '')
                normalized_percent = percent_entity.get('normalized')
                
                if '违约' in percent_text and normalized_percent:
                    max_penalty = rules['percentage_rules'].get('max_penalty_rate', 0.5)
                    if normalized_percent > max_penalty * 100:
                        result['warnings'].append(f"违约金比例 {percent_text} 超过{max_penalty*100}%")
        
        return result
    
    def _compute_overall_score(self, validation_results: Dict[str, Any]) -> float:
        if not validation_results['errors'] and not validation_results['warnings']:
            return 1.0
        
        error_count = len(validation_results['errors'])
        warning_count = len(validation_results['warnings'])
        
        score = 1.0 - (error_count * 0.2) - (warning_count * 0.05)
        score = max(score, 0.0)
        
        return score
    
    def generate_validation_report(self, validation_results: Dict[str, Any]) -> str:
        report_lines = []
        
        report_lines.append("# 文档验证报告")
        report_lines.append("")
        
        report_lines.append("## 验证结果")
        report_lines.append(f"- 整体状态: {'通过' if validation_results['is_valid'] else '未通过'}")
        report_lines.append(f"- 总体评分: {validation_results['overall_score']:.2f}")
        report_lines.append(f"- 错误数量: {len(validation_results['errors'])}")
        report_lines.append(f"- 警告数量: {len(validation_results['warnings'])}")
        report_lines.append("")
        
        if validation_results['errors']:
            report_lines.append("## 错误")
            for i, error in enumerate(validation_results['errors'], 1):
                report_lines.append(f"{i}. {error}")
            report_lines.append("")
        
        if validation_results['warnings']:
            report_lines.append("## 警告")
            for i, warning in enumerate(validation_results['warnings'], 1):
                report_lines.append(f"{i}. {warning}")
            report_lines.append("")
        
        if validation_results['suggestions']:
            report_lines.append("## 建议")
            for i, suggestion in enumerate(validation_results['suggestions'], 1):
                report_lines.append(f"{i}. {suggestion}")
            report_lines.append("")
        
        return "\n".join(report_lines)


if __name__ == "__main__":
    validator = ValidationEngine()
    
    test_data = {
        'entities': {
            'DATE': [
                {'text': '2024年1月1日', 'normalized': '2024-01-01'},
                {'text': '2023年12月31日', 'normalized': '2023-12-31'}
            ],
            'MONEY': [
                {'text': '¥1,000,000.00', 'normalized': 1000000.0}
            ],
            'PERCENT': [
                {'text': '30%', 'normalized': 30.0}
            ],
            'COMPANY': [
                {'text': '北京某某科技有限公司'}
            ]
        }
    }
    
    validation_results = validator.validate(test_data, 'CONTRACT')
    
    print(f"Validation Results:")
    print(f"  Is Valid: {validation_results['is_valid']}")
    print(f"  Overall Score: {validation_results['overall_score']:.2f}")
    print(f"  Errors: {len(validation_results['errors'])}")
    print(f"  Warnings: {len(validation_results['warnings'])}")
    
    report = validator.generate_validation_report(validation_results)
    print(f"\nValidation Report:\n{report}")