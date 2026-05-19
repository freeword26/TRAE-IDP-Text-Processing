from typing import List, Dict, Any, Optional, Callable
import re
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HumanReadableValidationEngine:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.validation_types = {
            'FORMAT': '格式验证',
            'CONSISTENCY': '一致性验证',
            'COMPLETENESS': '完整性验证',
            'BUSINESS_LOGIC': '业务逻辑验证',
            'DOMAIN_RULE': '领域规则验证'
        }
        
        self._initialize_rules()
        self._initialize_custom_validators()
        
        logger.info("HumanReadableValidationEngine initialized")
    
    def _initialize_rules(self):
        self.rules = {
            'FORMAT': {
                'DATE_FORMAT': {
                    'pattern': r'^\d{4}年\d{1,2}月\d{1,2}日$|^\d{4}-\d{1,2}-\d{1,2}$|^\d{1,2}/\d{1,2}/\d{4}$',
                    'description': '日期格式验证'
                },
                'MONEY_FORMAT': {
                    'pattern': r'^[¥$€£]\s*\d+(?:,\d{3})*(?:\.\d{2})?$|^\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:元|美元|欧元|英镑|日元)$',
                    'description': '金额格式验证'
                },
                'PHONE_FORMAT': {
                    'pattern': r'^1[3-9]\d{9}$|^\d{3,4}-\d{7,8}$|^\(\d{3,4}\)\s*\d{7,8}$',
                    'description': '电话格式验证'
                },
                'EMAIL_FORMAT': {
                    'pattern': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                    'description': '邮箱格式验证'
                },
                'URL_FORMAT': {
                    'pattern': r'^https?://[^\s<>"{}|\\^`\[\]]+$',
                    'description': '网址格式验证'
                }
            },
            'CONSISTENCY': {
                'YEAR_CONSISTENCY': {
                    'description': '年份一致性验证',
                    'check': self._check_year_consistency
                },
                'PERSON_NAME_CONSISTENCY': {
                    'description': '人物名称一致性验证',
                    'check': self._check_person_name_consistency
                }
            },
            'COMPLETENESS': {
                'METADATA_COMPLETENESS': {
                    'description': '元数据完整性验证',
                    'required_fields': ['类型', '标题'],
                    'optional_fields': ['年份', '作者', '标签']
                },
                'PERSON_CARD_COMPLETENESS': {
                    'description': '人物卡片完整性验证',
                    'required_sections': ['人物概述', '主要著作', '核心思想', '历史背景', '影响与贡献']
                },
                'EVENT_CARD_COMPLETENESS': {
                    'description': '事件卡片完整性验证',
                    'required_sections': ['事件概述', '时间地点', '主要人物', '事件经过', '历史影响']
                }
            },
            'BUSINESS_LOGIC': {
                'YEAR_RANGE': {
                    'description': '年份范围验证',
                    'min_year': 1000,
                    'max_year': 2100
                },
                'PERSON_LIFESPAN': {
                    'description': '人物寿命验证',
                    'min_lifespan': 0,
                    'max_lifespan': 150
                },
                'EVENT_DATE_ORDER': {
                    'description': '事件日期顺序验证',
                    'check': self._check_event_date_order
                }
            },
            'DOMAIN_RULE': {
                'PHYSICS_DOMAIN': {
                    'description': '物理学领域规则验证',
                    'required_concepts': ['定律', '理论', '实验'],
                    'optional_concepts': ['公式', '定理', '原理']
                },
                'LITERATURE_DOMAIN': {
                    'description': '文学领域规则验证',
                    'required_concepts': ['作品', '作者', '风格'],
                    'optional_concepts': ['流派', '时期', '影响']
                },
                'PHILOSOPHY_DOMAIN': {
                    'description': '哲学领域规则验证',
                    'required_concepts': ['思想', '观点', '理论'],
                    'optional_concepts': ['学派', '影响', '传承']
                },
                'HISTORY_DOMAIN': {
                    'description': '历史领域规则验证',
                    'required_concepts': ['时间', '地点', '人物', '事件'],
                    'optional_concepts': ['影响', '意义', '遗产']
                }
            }
        }
    
    def _initialize_custom_validators(self):
        self.custom_validators = {}
    
    def add_custom_validator(self, name: str, validator: Callable[[Dict[str, Any]], Dict[str, Any]]):
        self.custom_validators[name] = validator
        logger.info(f"Added custom validator: {name}")
    
    def validate(self, data: Dict[str, Any], validation_types: List[str] = None) -> Dict[str, Any]:
        if validation_types is None:
            validation_types = list(self.validation_types.keys())
        
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': [],
            'validation_results': {},
            'score': 1.0
        }
        
        for validation_type in validation_types:
            if validation_type in self.rules:
                validation_result = self._validate_by_type(data, validation_type)
                result['validation_results'][validation_type] = validation_result
                
                if validation_result['status'] == 'invalid':
                    result['status'] = 'invalid'
                    result['errors'].extend(validation_result.get('errors', []))
                elif validation_result['status'] == 'warning':
                    result['warnings'].extend(validation_result.get('warnings', []))
        
        for validator_name, validator in self.custom_validators.items():
            custom_result = validator(data)
            result['validation_results'][validator_name] = custom_result
            
            if custom_result.get('status') == 'invalid':
                result['status'] = 'invalid'
                result['errors'].extend(custom_result.get('errors', []))
            elif custom_result.get('status') == 'warning':
                result['warnings'].extend(custom_result.get('warnings', []))
        
        total_validations = len(result['validation_results'])
        if total_validations > 0:
            passed_validations = sum(1 for v in result['validation_results'].values() if v.get('status') == 'valid')
            result['score'] = passed_validations / total_validations
        
        logger.info(f"Validation completed with status: {result['status']}, score: {result['score']:.2f}")
        return result
    
    def _validate_by_type(self, data: Dict[str, Any], validation_type: str) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        rules = self.rules.get(validation_type, {})
        
        for rule_name, rule in rules.items():
            if validation_type == 'FORMAT':
                validation_result = self._validate_format(data, rule_name, rule)
            elif validation_type == 'CONSISTENCY':
                validation_result = self._validate_consistency(data, rule_name, rule)
            elif validation_type == 'COMPLETENESS':
                validation_result = self._validate_completeness(data, rule_name, rule)
            elif validation_type == 'BUSINESS_LOGIC':
                validation_result = self._validate_business_logic(data, rule_name, rule)
            elif validation_type == 'DOMAIN_RULE':
                validation_result = self._validate_domain_rule(data, rule_name, rule)
            else:
                continue
            
            if validation_result['status'] == 'invalid':
                result['status'] = 'invalid'
                result['errors'].extend(validation_result.get('errors', []))
            elif validation_result['status'] == 'warning':
                result['warnings'].extend(validation_result.get('warnings', []))
        
        return result
    
    def _validate_format(self, data: Dict[str, Any], rule_name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        pattern = rule.get('pattern')
        if not pattern:
            return result
        
        for field_name, field_value in data.items():
            if isinstance(field_value, str):
                if not re.match(pattern, field_value):
                    error = {
                        'field': field_name,
                        'value': field_value,
                        'rule': rule_name,
                        'description': rule.get('description', ''),
                        'message': f'字段 {field_name} 的值 "{field_value}" 不符合 {rule.get("description", "")}'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
        
        return result
    
    def _validate_consistency(self, data: Dict[str, Any], rule_name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        check_function = rule.get('check')
        if not check_function:
            return result
        
        check_result = check_function(data)
        if check_result.get('status') == 'invalid':
            result['status'] = 'invalid'
            result['errors'].extend(check_result.get('errors', []))
        elif check_result.get('status') == 'warning':
            result['warnings'].extend(check_result.get('warnings', []))
        
        return result
    
    def _validate_completeness(self, data: Dict[str, Any], rule_name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        if rule_name == 'METADATA_COMPLETENESS':
            metadata = data.get('metadata', {})
            required_fields = rule.get('required_fields', [])
            
            for field in required_fields:
                if field not in metadata or not metadata[field]:
                    error = {
                        'field': field,
                        'rule': rule_name,
                        'description': rule.get('description', ''),
                        'message': f'元数据缺少必填字段: {field}'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
        
        elif rule_name in ['PERSON_CARD_COMPLETENESS', 'EVENT_CARD_COMPLETENESS']:
            content = data.get('content', '')
            required_sections = rule.get('required_sections', [])
            
            for section in required_sections:
                if section not in content:
                    error = {
                        'section': section,
                        'rule': rule_name,
                        'description': rule.get('description', ''),
                        'message': f'文档缺少必填章节: {section}'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
        
        return result
    
    def _validate_business_logic(self, data: Dict[str, Any], rule_name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        if rule_name == 'YEAR_RANGE':
            metadata = data.get('metadata', {})
            year = metadata.get('年份')
            
            if year:
                try:
                    year_int = int(year)
                    min_year = rule.get('min_year', 1000)
                    max_year = rule.get('max_year', 2100)
                    
                    if year_int < min_year or year_int > max_year:
                        error = {
                            'field': '年份',
                            'value': year,
                            'rule': rule_name,
                            'description': rule.get('description', ''),
                            'message': f'年份 {year} 超出有效范围 [{min_year}, {max_year}]'
                        }
                        result['status'] = 'invalid'
                        result['errors'].append(error)
                except ValueError:
                    error = {
                        'field': '年份',
                        'value': year,
                        'rule': rule_name,
                        'description': rule.get('description', ''),
                        'message': f'年份 {year} 不是有效的整数'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
        
        elif rule_name == 'PERSON_LIFESPAN':
            metadata = data.get('metadata', {})
            birth_year = metadata.get('生年')
            death_year = metadata.get('卒年')
            
            if birth_year and death_year:
                try:
                    birth_int = int(birth_year)
                    death_int = int(death_year)
                    lifespan = death_int - birth_int
                    
                    min_lifespan = rule.get('min_lifespan', 0)
                    max_lifespan = rule.get('max_lifespan', 150)
                    
                    if lifespan < min_lifespan or lifespan > max_lifespan:
                        error = {
                            'field': '寿命',
                            'value': lifespan,
                            'rule': rule_name,
                            'description': rule.get('description', ''),
                            'message': f'人物寿命 {lifespan} 年超出有效范围 [{min_lifespan}, {max_lifespan}]'
                        }
                        result['status'] = 'invalid'
                        result['errors'].append(error)
                except ValueError:
                    error = {
                        'field': '寿命',
                        'rule': rule_name,
                        'description': rule.get('description', ''),
                        'message': f'生年或卒年不是有效的整数'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
        
        return result
    
    def _validate_domain_rule(self, data: Dict[str, Any], rule_name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        metadata = data.get('metadata', {})
        content = data.get('content', '')
        tags = metadata.get('标签', [])
        
        required_concepts = rule.get('required_concepts', [])
        optional_concepts = rule.get('optional_concepts', [])
        
        matched_required = 0
        matched_optional = 0
        
        for concept in required_concepts:
            if concept in content or concept in str(tags):
                matched_required += 1
        
        for concept in optional_concepts:
            if concept in content or concept in str(tags):
                matched_optional += 1
        
        if matched_required == 0:
            warning = {
                'rule': rule_name,
                'description': rule.get('description', ''),
                'message': f'文档缺少 {rule.get("description", "")} 的核心概念'
            }
            result['warnings'].append(warning)
        
        return result
    
    def _check_year_consistency(self, data: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        metadata = data.get('metadata', {})
        filename_year = None
        metadata_year = metadata.get('年份')
        
        document_path = data.get('document_path', '')
        filename_match = re.match(r'^(\d{4})-', document_path)
        if filename_match:
            filename_year = filename_match.group(1)
        
        if filename_year and metadata_year:
            if filename_year != metadata_year:
                error = {
                    'field': '年份',
                    'filename_year': filename_year,
                    'metadata_year': metadata_year,
                    'rule': 'YEAR_CONSISTENCY',
                    'description': '年份一致性验证',
                    'message': f'文件名中的年份 ({filename_year}) 与元数据中的年份 ({metadata_year}) 不一致'
                }
                result['status'] = 'invalid'
                result['errors'].append(error)
        
        return result
    
    def _check_person_name_consistency(self, data: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        metadata = data.get('metadata', {})
        title = metadata.get('标题', '')
        document_path = data.get('document_path', '')
        
        filename_match = re.match(r'^PER-(.+?)\.md$', document_path, re.IGNORECASE)
        if filename_match:
            filename_name = filename_match.group(1)
            
            if filename_name not in title:
                warning = {
                    'field': '人物名称',
                    'filename_name': filename_name,
                    'title': title,
                    'rule': 'PERSON_NAME_CONSISTENCY',
                    'description': '人物名称一致性验证',
                    'message': f'文件名中的人物名称 ({filename_name}) 与标题中的名称 ({title}) 不完全一致'
                }
                result['warnings'].append(warning)
        
        return result
    
    def _check_event_date_order(self, data: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            'status': 'valid',
            'errors': [],
            'warnings': []
        }
        
        metadata = data.get('metadata', {})
        start_date = metadata.get('开始日期')
        end_date = metadata.get('结束日期')
        
        if start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                
                if start_dt > end_dt:
                    error = {
                        'field': '日期',
                        'start_date': start_date,
                        'end_date': end_date,
                        'rule': 'EVENT_DATE_ORDER',
                        'description': '事件日期顺序验证',
                        'message': f'开始日期 ({start_date}) 晚于结束日期 ({end_date})'
                    }
                    result['status'] = 'invalid'
                    result['errors'].append(error)
            except ValueError:
                error = {
                    'field': '日期',
                    'rule': 'EVENT_DATE_ORDER',
                    'description': '事件日期顺序验证',
                    'message': '日期格式不正确,应为 YYYY-MM-DD'
                }
                result['status'] = 'invalid'
                result['errors'].append(error)
        
        return result
