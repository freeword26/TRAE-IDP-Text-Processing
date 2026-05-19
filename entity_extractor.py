from typing import List, Dict, Any, Optional, Set
import re
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EntityExtractor:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        self.entity_types = {
            'PERSON': '人物',
            'ORG': '机构',
            'COMPANY': '公司',
            'LOCATION': '地点',
            'DATE': '日期',
            'MONEY': '金额',
            'PERCENT': '百分比',
            'PHONE': '电话',
            'EMAIL': '邮箱',
            'ID_CARD': '身份证号',
            'BANK_ACCOUNT': '银行账号',
            'CONTRACT_NUMBER': '合同号',
            'INVOICE_NUMBER': '发票号',
            'TAX_ID': '税号',
            'ADDRESS': '地址',
            'URL': '网址',
            'LAW': '法律条款',
            'RISK': '风险条款'
        }
        
        self._initialize_patterns()
        self._initialize_dictionaries()
        
        logger.info("EntityExtractor initialized")
    
    def _initialize_patterns(self):
        self.patterns = {
            'DATE': [
                r'\d{4}年\d{1,2}月\d{1,2}日',
                r'\d{4}-\d{1,2}-\d{1,2}',
                r'\d{1,2}/\d{1,2}/\d{4}',
                r'\d{4}\.\d{1,2}\.\d{1,2}'
            ],
            'MONEY': [
                r'[¥$€£]\s*\d+(?:,\d{3})*(?:\.\d{2})?',
                r'\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:元|美元|欧元|英镑|日元)',
                r'(?:人民币|美元|欧元|英镑|日元)\s*\d+(?:,\d{3})*(?:\.\d{2})?'
            ],
            'PERCENT': [
                r'\d+(?:\.\d+)?%',
                r'\d+(?:\.\d+)?\s*%'
            ],
            'PHONE': [
                r'1[3-9]\d{9}',
                r'\d{3,4}-\d{7,8}',
                r'\(\d{3,4}\)\s*\d{7,8}'
            ],
            'EMAIL': [
                r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            ],
            'ID_CARD': [
                r'[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]'
            ],
            'BANK_ACCOUNT': [
                r'\d{16,19}'
            ],
            'CONTRACT_NUMBER': [
                r'[A-Za-z0-9]{8,20}'
            ],
            'INVOICE_NUMBER': [
                r'\d{8,12}'
            ],
            'TAX_ID': [
                r'\d{15}|[0-9A-Z]{18,20}'
            ],
            'URL': [
                r'https?://[^\s<>"{}|\\^`\[\]]+'
            ]
        }
    
    def _initialize_dictionaries(self):
        self.dictionaries = {
            'COMPANY': [
                '有限公司', '股份有限公司', '集团', '公司', '企业',
                '银行', '保险', '证券', '基金', '信托'
            ],
            'ORG': [
                '政府', '部门', '委员会', '协会', '学会', '研究院',
                '大学', '学院', '医院', '学校'
            ],
            'RISK': [
                '违约', '赔偿', '责任', '损失', '风险',
                '保证', '担保', '抵押', '质押',
                '解除', '终止', '撤销', '无效',
                '争议', '纠纷', '诉讼', '仲裁',
                '保密', '知识产权', '专利', '商标'
            ],
            'LAW': [
                '合同法', '民法典', '公司法', '劳动法',
                '仲裁法', '民事诉讼法', '刑事诉讼法'
            ]
        }
    
    def extract_entities(self, text: str, 
                      entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
        if entity_types is None:
            entity_types = list(self.entity_types.keys())
        
        entities = {
            'PERSON': self._extract_persons(text),
            'ORG': self._extract_organizations(text),
            'COMPANY': self._extract_companies(text),
            'LOCATION': self._extract_locations(text),
            'DATE': self._extract_dates(text),
            'MONEY': self._extract_money(text),
            'PERCENT': self._extract_percentages(text),
            'PHONE': self._extract_phones(text),
            'EMAIL': self._extract_emails(text),
            'ID_CARD': self._extract_id_cards(text),
            'BANK_ACCOUNT': self._extract_bank_accounts(text),
            'CONTRACT_NUMBER': self._extract_contract_numbers(text),
            'INVOICE_NUMBER': self._extract_invoice_numbers(text),
            'TAX_ID': self._extract_tax_ids(text),
            'ADDRESS': self._extract_addresses(text),
            'URL': self._extract_urls(text),
            'LAW': self._extract_laws(text),
            'RISK': self._extract_risks(text)
        }
        
        filtered_entities = {
            k: v for k, v in entities.items() 
            if k in entity_types and v
        }
        
        return {
            'entities': filtered_entities,
            'statistics': self._compute_entity_statistics(filtered_entities),
            'confidence': self._compute_overall_confidence(filtered_entities)
        }
    
    def _extract_persons(self, text: str) -> List[Dict[str, Any]]:
        persons = []
        
        pattern = r'([一-龥]{2,4})(?:[，、；和与]|签字|签署|法定代表人|负责人|联系人)'
        matches = re.finditer(pattern, text)
        
        for match in matches:
            person = {
                'text': match.group(1),
                'start': match.start(),
                'end': match.end(),
                'type': 'PERSON',
                'confidence': 0.85
            }
            persons.append(person)
        
        return self._deduplicate_entities(persons)
    
    def _extract_organizations(self, text: str) -> List[Dict[str, Any]]:
        orgs = []
        
        for org_type in self.dictionaries['ORG']:
            pattern = rf'([一-龥a-zA-Z0-9]+(?:{org_type}))'
            matches = re.finditer(pattern, text)
            
            for match in matches:
                org = {
                    'text': match.group(1),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'ORG',
                    'confidence': 0.80
                }
                orgs.append(org)
        
        return self._deduplicate_entities(orgs)
    
    def _extract_companies(self, text: str) -> List[Dict[str, Any]]:
        companies = []
        
        for company_suffix in self.dictionaries['COMPANY']:
            pattern = rf'([一-龥a-zA-Z0-9]+(?:{company_suffix}))'
            matches = re.finditer(pattern, text)
            
            for match in matches:
                company = {
                    'text': match.group(1),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'COMPANY',
                    'confidence': 0.90
                }
                companies.append(company)
        
        return self._deduplicate_entities(companies)
    
    def _extract_locations(self, text: str) -> List[Dict[str, Any]]:
        locations = []
        
        provinces = ['北京', '上海', '天津', '重庆', '河北', '山西', '辽宁', '吉林', 
                    '黑龙江', '江苏', '浙江', '安徽', '福建', '江西', '山东', '河南', 
                    '湖北', '湖南', '广东', '海南', '四川', '贵州', '云南', '陕西', 
                    '甘肃', '青海', '台湾', '内蒙古', '广西', '西藏', '宁夏', '新疆', 
                    '香港', '澳门']
        
        for province in provinces:
            pattern = rf'({province}(?:市|省|自治区|特别行政区)?[一-龥a-zA-Z0-9]*(?:市|区|县|街道|路|号)?[一-龥a-zA-Z0-9]*)'
            matches = re.finditer(pattern, text)
            
            for match in matches:
                location = {
                    'text': match.group(1),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'LOCATION',
                    'confidence': 0.75
                }
                locations.append(location)
        
        return self._deduplicate_entities(locations)
    
    def _extract_dates(self, text: str) -> List[Dict[str, Any]]:
        dates = []
        
        for pattern in self.patterns['DATE']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                date_text = match.group()
                normalized_date = self._normalize_date(date_text)
                
                date = {
                    'text': date_text,
                    'normalized': normalized_date,
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'DATE',
                    'confidence': 0.95
                }
                dates.append(date)
        
        return self._deduplicate_entities(dates)
    
    def _normalize_date(self, date_text: str) -> Optional[str]:
        try:
            date_text = date_text.replace('年', '-').replace('月', '-').replace('日', '')
            date_text = date_text.replace('/', '-').replace('.', '-')
            
            datetime_obj = datetime.strptime(date_text, '%Y-%m-%d')
            return datetime_obj.strftime('%Y-%m-%d')
        except:
            return None
    
    def _extract_money(self, text: str) -> List[Dict[str, Any]]:
        money_list = []
        
        for pattern in self.patterns['MONEY']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                money_text = match.group()
                normalized_money = self._normalize_money(money_text)
                
                money = {
                    'text': money_text,
                    'normalized': normalized_money,
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'MONEY',
                    'confidence': 0.95
                }
                money_list.append(money)
        
        return self._deduplicate_entities(money_list)
    
    def _normalize_money(self, money_text: str) -> Optional[float]:
        try:
            money_text = money_text.replace('¥', '').replace('$', '').replace('€', '').replace('£', '')
            money_text = money_text.replace(',', '').replace('元', '').replace('美元', '').replace('欧元', '')
            money_text = money_text.replace('英镑', '').replace('日元', '').strip()
            
            return float(money_text)
        except:
            return None
    
    def _extract_percentages(self, text: str) -> List[Dict[str, Any]]:
        percentages = []
        
        for pattern in self.patterns['PERCENT']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                percent_text = match.group()
                normalized_percent = self._normalize_percentage(percent_text)
                
                percent = {
                    'text': percent_text,
                    'normalized': normalized_percent,
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'PERCENT',
                    'confidence': 0.95
                }
                percentages.append(percent)
        
        return self._deduplicate_entities(percentages)
    
    def _normalize_percentage(self, percent_text: str) -> Optional[float]:
        try:
            percent_text = percent_text.replace('%', '').strip()
            return float(percent_text)
        except:
            return None
    
    def _extract_phones(self, text: str) -> List[Dict[str, Any]]:
        phones = []
        
        for pattern in self.patterns['PHONE']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                phone = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'PHONE',
                    'confidence': 0.95
                }
                phones.append(phone)
        
        return self._deduplicate_entities(phones)
    
    def _extract_emails(self, text: str) -> List[Dict[str, Any]]:
        emails = []
        
        for pattern in self.patterns['EMAIL']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                email = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'EMAIL',
                    'confidence': 0.95
                }
                emails.append(email)
        
        return self._deduplicate_entities(emails)
    
    def _extract_id_cards(self, text: str) -> List[Dict[str, Any]]:
        id_cards = []
        
        for pattern in self.patterns['ID_CARD']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                id_card = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'ID_CARD',
                    'confidence': 0.95
                }
                id_cards.append(id_card)
        
        return self._deduplicate_entities(id_cards)
    
    def _extract_bank_accounts(self, text: str) -> List[Dict[str, Any]]:
        accounts = []
        
        for pattern in self.patterns['BANK_ACCOUNT']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                account = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'BANK_ACCOUNT',
                    'confidence': 0.85
                }
                accounts.append(account)
        
        return self._deduplicate_entities(accounts)
    
    def _extract_contract_numbers(self, text: str) -> List[Dict[str, Any]]:
        numbers = []
        
        for pattern in self.patterns['CONTRACT_NUMBER']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                number = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'CONTRACT_NUMBER',
                    'confidence': 0.80
                }
                numbers.append(number)
        
        return self._deduplicate_entities(numbers)
    
    def _extract_invoice_numbers(self, text: str) -> List[Dict[str, Any]]:
        numbers = []
        
        for pattern in self.patterns['INVOICE_NUMBER']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                number = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'INVOICE_NUMBER',
                    'confidence': 0.85
                }
                numbers.append(number)
        
        return self._deduplicate_entities(numbers)
    
    def _extract_tax_ids(self, text: str) -> List[Dict[str, Any]]:
        tax_ids = []
        
        for pattern in self.patterns['TAX_ID']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                tax_id = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'TAX_ID',
                    'confidence': 0.90
                }
                tax_ids.append(tax_id)
        
        return self._deduplicate_entities(tax_ids)
    
    def _extract_addresses(self, text: str) -> List[Dict[str, Any]]:
        addresses = []
        
        pattern = r'([一-龥a-zA-Z0-9]+(?:省|市|区|县|街道|路|号|号楼|室)[一-龥a-zA-Z0-9]*)'
        matches = re.finditer(pattern, text)
        
        for match in matches:
            address = {
                'text': match.group(1),
                'start': match.start(),
                'end': match.end(),
                'type': 'ADDRESS',
                'confidence': 0.70
            }
            addresses.append(address)
        
        return self._deduplicate_entities(addresses)
    
    def _extract_urls(self, text: str) -> List[Dict[str, Any]]:
        urls = []
        
        for pattern in self.patterns['URL']:
            matches = re.finditer(pattern, text)
            
            for match in matches:
                url = {
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end(),
                    'type': 'URL',
                    'confidence': 0.95
                }
                urls.append(url)
        
        return self._deduplicate_entities(urls)
    
    def _extract_laws(self, text: str) -> List[Dict[str, Any]]:
        laws = []
        
        for law in self.dictionaries['LAW']:
            if law in text:
                pattern = rf'({law})'
                matches = re.finditer(pattern, text)
                
                for match in matches:
                    law_entity = {
                        'text': match.group(1),
                        'start': match.start(),
                        'end': match.end(),
                        'type': 'LAW',
                        'confidence': 0.90
                    }
                    laws.append(law_entity)
        
        return self._deduplicate_entities(laws)
    
    def _extract_risks(self, text: str) -> List[Dict[str, Any]]:
        risks = []
        
        for risk in self.dictionaries['RISK']:
            if risk in text:
                pattern = rf'({risk})'
                matches = re.finditer(pattern, text)
                
                for match in matches:
                    risk_entity = {
                        'text': match.group(1),
                        'start': match.start(),
                        'end': match.end(),
                        'type': 'RISK',
                        'confidence': 0.85
                    }
                    risks.append(risk_entity)
        
        return self._deduplicate_entities(risks)
    
    def _deduplicate_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen = set()
        deduplicated = []
        
        for entity in entities:
            key = (entity['text'], entity['type'])
            if key not in seen:
                seen.add(key)
                deduplicated.append(entity)
        
        return deduplicated
    
    def _compute_entity_statistics(self, entities: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        statistics = {}
        
        for entity_type, entity_list in entities.items():
            statistics[entity_type] = {
                'count': len(entity_list),
                'avg_confidence': sum(e['confidence'] for e in entity_list) / len(entity_list) if entity_list else 0.0
            }
        
        return statistics
    
    def _compute_overall_confidence(self, entities: Dict[str, List[Dict[str, Any]]]) -> float:
        all_entities = []
        
        for entity_list in entities.values():
            all_entities.extend(entity_list)
        
        if not all_entities:
            return 0.0
        
        return sum(e['confidence'] for e in all_entities) / len(all_entities)
    
    def extract_key_fields(self, text: str, 
                        field_definitions: Dict[str, str]) -> Dict[str, Any]:
        entities = self.extract_entities(text)
        key_fields = {}
        
        for field_name, entity_type in field_definitions.items():
            if entity_type in entities['entities']:
                field_values = entities['entities'][entity_type]
                if field_values:
                    key_fields[field_name] = field_values[0]['text']
        
        return key_fields


if __name__ == "__main__":
    extractor = EntityExtractor()
    
    test_text = """
    合同编号：HT20240101
    甲方：北京某某科技有限公司
    乙方：上海某某股份有限公司
    法定代表人：张三
    联系电话：13800138000
    签订日期：2024年1月1日
    合同金额：¥1,000,000.00
    违约金比例：30%
    """
    
    entities = extractor.extract_entities(test_text)
    
    print(f"Extracted Entities:")
    for entity_type, entity_list in entities['entities'].items():
        if entity_list:
            print(f"  {entity_type}: {len(entity_list)} items")
            for entity in entity_list[:3]:
                print(f"    - {entity['text']} (confidence: {entity['confidence']:.2f})")