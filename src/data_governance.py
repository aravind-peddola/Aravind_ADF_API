"""
Data Quality and Governance Module for ADF Pipeline Analyzer
Provides data quality checks, governance insights, and compliance reporting
"""

import re
import json
from typing import Dict, List, Any, Tuple, Set
import logging
from collections import defaultdict

class DataGovernance:
    """
    Data governance and quality analysis for ADF pipelines
    """
    
    # Common PII patterns
    PII_PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
        'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
        'ip_address': r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'
    }
    
    # Sensitive data keywords
    SENSITIVE_KEYWORDS = {
        'high': ['password', 'secret', 'key', 'token', 'credential', 'private'],
        'medium': ['personal', 'confidential', 'restricted', 'internal'],
        'low': ['customer', 'user', 'employee', 'member']
    }
    
    # Data classification levels
    DATA_CLASSIFICATIONS = ['Public', 'Internal', 'Confidential', 'Restricted', 'Secret']
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def analyze_data_governance(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive data governance analysis
        
        Args:
            analysis_results: Complete ADF analysis results
            
        Returns:
            Data governance analysis including PII, classifications, and compliance
        """
        try:
            governance_analysis = {
                "pii_analysis": self._analyze_pii_exposure(analysis_results),
                "data_classification": self._classify_data_sensitivity(analysis_results),
                "compliance_assessment": self._assess_compliance_posture(analysis_results),
                "access_control_review": self._review_access_controls(analysis_results),
                "data_retention_analysis": self._analyze_data_retention(analysis_results),
                "encryption_assessment": self._assess_encryption_usage(analysis_results),
                "audit_trail_analysis": self._analyze_audit_trails(analysis_results)
            }
            
            return governance_analysis
            
        except Exception as e:
            self.logger.error(f"Error in data governance analysis: {str(e)}")
            return {"error": str(e)}
    
    def _analyze_pii_exposure(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze potential PII exposure in datasets and pipelines"""
        try:
            pii_analysis = {
                "potential_pii_datasets": [],
                "pii_patterns_found": defaultdict(list),
                "high_risk_pipelines": [],
                "recommendations": []
            }
            
            # Analyze datasets for PII indicators
            datasets = analysis_results.get('datasets', [])
            for dataset in datasets:
                dataset_name = dataset.get('name', '')
                dataset_type = dataset.get('type', '')
                properties = dataset.get('properties', {})
                
                # Check dataset name and properties for PII indicators
                pii_risk_score = self._calculate_pii_risk_score(dataset_name, properties)
                
                if pii_risk_score > 0.5:  # High PII risk threshold
                    pii_analysis['potential_pii_datasets'].append({
                        'dataset_name': dataset_name,
                        'dataset_type': dataset_type,
                        'risk_score': pii_risk_score,
                        'risk_factors': self._identify_risk_factors(dataset_name, properties)
                    })
            
            # Analyze pipelines for PII handling
            pipelines = analysis_results.get('pipelines', [])
            for pipeline in pipelines:
                pipeline_name = pipeline.get('pipeline_name', '')
                activities = pipeline.get('activities', [])
                
                pii_activities = self._identify_pii_activities(activities)
                if pii_activities:
                    pii_analysis['high_risk_pipelines'].append({
                        'pipeline_name': pipeline_name,
                        'pii_activities': pii_activities,
                        'risk_level': 'High' if len(pii_activities) > 3 else 'Medium'
                    })
            
            # Generate recommendations
            if pii_analysis['potential_pii_datasets']:
                pii_analysis['recommendations'].extend([
                    "Implement data masking for PII datasets",
                    "Add data classification labels to sensitive datasets",
                    "Review access permissions for PII-containing datasets",
                    "Consider implementing column-level encryption"
                ])
            
            return pii_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing PII exposure: {str(e)}")
            return {}
    
    def _calculate_pii_risk_score(self, name: str, properties: Dict[str, Any]) -> float:
        """Calculate PII risk score for a dataset"""
        try:
            risk_score = 0.0
            text_to_analyze = f"{name} {json.dumps(properties)}".lower()
            
            # Check for PII patterns
            for pii_type, pattern in self.PII_PATTERNS.items():
                if re.search(pattern, text_to_analyze):
                    risk_score += 0.3
            
            # Check for sensitive keywords
            for sensitivity, keywords in self.SENSITIVE_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in text_to_analyze:
                        if sensitivity == 'high':
                            risk_score += 0.4
                        elif sensitivity == 'medium':
                            risk_score += 0.2
                        else:
                            risk_score += 0.1
            
            return min(risk_score, 1.0)  # Cap at 1.0
            
        except Exception as e:
            self.logger.error(f"Error calculating PII risk score: {str(e)}")
            return 0.0
    
    def _identify_risk_factors(self, name: str, properties: Dict[str, Any]) -> List[str]:
        """Identify specific risk factors in dataset"""
        risk_factors = []
        text_to_analyze = f"{name} {json.dumps(properties)}".lower()
        
        # Check for specific risk indicators
        for pii_type, pattern in self.PII_PATTERNS.items():
            if re.search(pattern, text_to_analyze):
                risk_factors.append(f"Potential {pii_type} data")
        
        for sensitivity, keywords in self.SENSITIVE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_to_analyze:
                    risk_factors.append(f"Contains '{keyword}' - {sensitivity} sensitivity")
        
        return risk_factors
    
    def _identify_pii_activities(self, activities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify activities that handle PII data"""
        pii_activities = []
        
        for activity in activities:
            activity_name = activity.get('activity_name', '')
            activity_type = activity.get('activity_type', '')
            
            # Check copy activities for PII handling
            if activity_type == 'Copy':
                source_details = activity.get('source_details', {})
                sink_details = activity.get('sink_details', {})
                
                # Analyze source and sink for PII indicators
                pii_risk = (
                    self._calculate_pii_risk_score(str(source_details), {}) +
                    self._calculate_pii_risk_score(str(sink_details), {})
                )
                
                if pii_risk > 0.3:
                    pii_activities.append({
                        'activity_name': activity_name,
                        'activity_type': activity_type,
                        'pii_risk_score': pii_risk,
                        'concern': 'Potential PII data movement'
                    })
        
        return pii_activities
    
    def _classify_data_sensitivity(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Classify datasets based on sensitivity levels"""
        try:
            classification = {
                'classified_datasets': [],
                'unclassified_datasets': [],
                'classification_distribution': defaultdict(int),
                'recommendations': []
            }
            
            datasets = analysis_results.get('datasets', [])
            
            for dataset in datasets:
                dataset_name = dataset.get('name', '')
                dataset_type = dataset.get('type', '')
                properties = dataset.get('properties', {})
                
                # Determine classification level
                sensitivity_level = self._determine_sensitivity_level(dataset_name, properties)
                
                classified_dataset = {
                    'dataset_name': dataset_name,
                    'dataset_type': dataset_type,
                    'classification': sensitivity_level,
                    'confidence': self._calculate_classification_confidence(dataset_name, properties)
                }
                
                if sensitivity_level != 'Unclassified':
                    classification['classified_datasets'].append(classified_dataset)
                    classification['classification_distribution'][sensitivity_level] += 1
                else:
                    classification['unclassified_datasets'].append(classified_dataset)
            
            # Generate recommendations
            if classification['unclassified_datasets']:
                classification['recommendations'].append(
                    f"Review and classify {len(classification['unclassified_datasets'])} unclassified datasets"
                )
            
            high_sensitivity_count = (
                classification['classification_distribution']['Confidential'] +
                classification['classification_distribution']['Restricted'] +
                classification['classification_distribution']['Secret']
            )
            
            if high_sensitivity_count > 0:
                classification['recommendations'].extend([
                    f"Implement additional controls for {high_sensitivity_count} high-sensitivity datasets",
                    "Review access permissions for confidential and restricted data",
                    "Consider implementing data loss prevention (DLP) policies"
                ])
            
            return classification
            
        except Exception as e:
            self.logger.error(f"Error classifying data sensitivity: {str(e)}")
            return {}
    
    def _determine_sensitivity_level(self, name: str, properties: Dict[str, Any]) -> str:
        """Determine data sensitivity classification"""
        try:
            text_to_analyze = f"{name} {json.dumps(properties)}".lower()
            
            # Secret level indicators
            if any(keyword in text_to_analyze for keyword in ['secret', 'classified', 'top-secret']):
                return 'Secret'
            
            # Restricted level indicators
            if any(keyword in text_to_analyze for keyword in ['restricted', 'private', 'confidential']):
                return 'Restricted'
            
            # Confidential level indicators (PII, financial data, etc.)
            pii_score = self._calculate_pii_risk_score(text_to_analyze, {})
            if pii_score > 0.5:
                return 'Confidential'
            
            # Internal level indicators
            if any(keyword in text_to_analyze for keyword in ['internal', 'employee', 'hr', 'finance']):
                return 'Internal'
            
            # Public level indicators
            if any(keyword in text_to_analyze for keyword in ['public', 'marketing', 'website']):
                return 'Public'
            
            return 'Unclassified'
            
        except Exception as e:
            self.logger.error(f"Error determining sensitivity level: {str(e)}")
            return 'Unclassified'
    
    def _calculate_classification_confidence(self, name: str, properties: Dict[str, Any]) -> float:
        """Calculate confidence level for classification"""
        try:
            # Simple confidence calculation based on keyword matches
            text_to_analyze = f"{name} {json.dumps(properties)}".lower()
            
            confidence_indicators = 0
            total_indicators = len(self.SENSITIVE_KEYWORDS['high']) + len(self.SENSITIVE_KEYWORDS['medium'])
            
            for keyword_list in self.SENSITIVE_KEYWORDS.values():
                for keyword in keyword_list:
                    if keyword in text_to_analyze:
                        confidence_indicators += 1
            
            return min(confidence_indicators / total_indicators * 2, 1.0)  # Scale to 0-1
            
        except Exception as e:
            self.logger.error(f"Error calculating classification confidence: {str(e)}")
            return 0.0
    
    def _assess_compliance_posture(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess compliance posture for common regulations"""
        try:
            compliance_assessment = {
                'gdpr_compliance': self._assess_gdpr_compliance(analysis_results),
                'sox_compliance': self._assess_sox_compliance(analysis_results),
                'hipaa_compliance': self._assess_hipaa_compliance(analysis_results),
                'overall_compliance_score': 0,
                'compliance_gaps': [],
                'recommendations': []
            }
            
            # Calculate overall compliance score
            compliance_scores = [
                compliance_assessment['gdpr_compliance'].get('score', 0),
                compliance_assessment['sox_compliance'].get('score', 0),
                compliance_assessment['hipaa_compliance'].get('score', 0)
            ]
            
            compliance_assessment['overall_compliance_score'] = sum(compliance_scores) / len(compliance_scores)
            
            # Identify compliance gaps
            for regulation, assessment in compliance_assessment.items():
                if isinstance(assessment, dict) and assessment.get('score', 1) < 0.7:
                    compliance_assessment['compliance_gaps'].append({
                        'regulation': regulation.upper(),
                        'score': assessment.get('score', 0),
                        'gaps': assessment.get('gaps', [])
                    })
            
            return compliance_assessment
            
        except Exception as e:
            self.logger.error(f"Error assessing compliance posture: {str(e)}")
            return {}
    
    def _assess_gdpr_compliance(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess GDPR compliance requirements"""
        try:
            gdpr_requirements = {
                'data_mapping': False,
                'consent_management': False,
                'data_retention': False,
                'right_to_erasure': False,
                'data_portability': False,
                'privacy_by_design': False
            }
            
            gaps = []
            
            # Check for PII handling
            datasets = analysis_results.get('datasets', [])
            pii_datasets = [d for d in datasets if self._calculate_pii_risk_score(d.get('name', ''), d.get('properties', {})) > 0.3]
            
            if pii_datasets:
                # Data mapping requirement
                gdpr_requirements['data_mapping'] = True
                
                # Check for retention policies (simplified check)
                # In reality, this would check actual retention configurations
                gdpr_requirements['data_retention'] = False
                gaps.append("No clear data retention policies found")
                
                # Check for erasure capabilities
                gdpr_requirements['right_to_erasure'] = False
                gaps.append("No data erasure mechanisms identified")
            
            # Calculate compliance score
            compliant_requirements = sum(gdpr_requirements.values())
            total_requirements = len(gdpr_requirements)
            score = compliant_requirements / total_requirements if total_requirements > 0 else 1.0
            
            return {
                'score': score,
                'requirements': gdpr_requirements,
                'gaps': gaps,
                'pii_datasets_count': len(pii_datasets)
            }
            
        except Exception as e:
            self.logger.error(f"Error assessing GDPR compliance: {str(e)}")
            return {'score': 0, 'gaps': ['Error in assessment']}
    
    def _assess_sox_compliance(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess SOX compliance requirements"""
        try:
            sox_requirements = {
                'audit_trails': False,
                'access_controls': False,
                'change_management': False,
                'data_integrity': False
            }
            
            gaps = []
            
            # Check for financial data indicators
            datasets = analysis_results.get('datasets', [])
            financial_indicators = ['finance', 'accounting', 'revenue', 'expense', 'budget']
            
            financial_datasets = []
            for dataset in datasets:
                dataset_name = dataset.get('name', '').lower()
                if any(indicator in dataset_name for indicator in financial_indicators):
                    financial_datasets.append(dataset)
            
            if financial_datasets:
                # Audit trail check (simplified)
                sox_requirements['audit_trails'] = True
                
                # Access control check
                gaps.append("Review access controls for financial data")
                
                # Change management
                gaps.append("Implement change management processes")
                
                # Data integrity
                gaps.append("Implement data integrity validation")
            
            score = sum(sox_requirements.values()) / len(sox_requirements) if sox_requirements else 1.0
            
            return {
                'score': score,
                'requirements': sox_requirements,
                'gaps': gaps,
                'financial_datasets_count': len(financial_datasets)
            }
            
        except Exception as e:
            self.logger.error(f"Error assessing SOX compliance: {str(e)}")
            return {'score': 0, 'gaps': ['Error in assessment']}
    
    def _assess_hipaa_compliance(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess HIPAA compliance requirements"""
        try:
            hipaa_requirements = {
                'encryption_at_rest': False,
                'encryption_in_transit': False,
                'access_logging': False,
                'minimum_necessary': False,
                'business_associate_agreements': False
            }
            
            gaps = []
            
            # Check for healthcare data indicators
            datasets = analysis_results.get('datasets', [])
            healthcare_indicators = ['patient', 'medical', 'health', 'clinical', 'phi', 'hipaa']
            
            healthcare_datasets = []
            for dataset in datasets:
                dataset_name = dataset.get('name', '').lower()
                dataset_props = str(dataset.get('properties', {})).lower()
                
                if any(indicator in f"{dataset_name} {dataset_props}" for indicator in healthcare_indicators):
                    healthcare_datasets.append(dataset)
            
            if healthcare_datasets:
                gaps.extend([
                    "Verify encryption at rest for healthcare data",
                    "Verify encryption in transit for healthcare data",
                    "Implement comprehensive access logging",
                    "Review minimum necessary access policies",
                    "Ensure business associate agreements are in place"
                ])
            
            score = 1.0 if not healthcare_datasets else 0.2  # Conservative score for healthcare data
            
            return {
                'score': score,
                'requirements': hipaa_requirements,
                'gaps': gaps,
                'healthcare_datasets_count': len(healthcare_datasets)
            }
            
        except Exception as e:
            self.logger.error(f"Error assessing HIPAA compliance: {str(e)}")
            return {'score': 0, 'gaps': ['Error in assessment']}
    
    def _review_access_controls(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Review access control configurations"""
        try:
            access_review = {
                'linked_services_review': [],
                'dataset_access_review': [],
                'pipeline_access_review': [],
                'recommendations': []
            }
            
            # Review linked services for access controls
            linked_services = analysis_results.get('linked_services', [])
            for service in linked_services:
                service_name = service.get('name', '')
                service_type = service.get('type', '')
                
                access_review['linked_services_review'].append({
                    'service_name': service_name,
                    'service_type': service_type,
                    'recommendation': 'Review authentication method and permissions'
                })
            
            # General access control recommendations
            access_review['recommendations'].extend([
                "Implement role-based access control (RBAC)",
                "Review and audit service principal permissions",
                "Implement least privilege access principles",
                "Set up regular access reviews and certifications"
            ])
            
            return access_review
            
        except Exception as e:
            self.logger.error(f"Error reviewing access controls: {str(e)}")
            return {}
    
    def _analyze_data_retention(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze data retention policies and practices"""
        try:
            retention_analysis = {
                'datasets_without_retention': [],
                'retention_policy_gaps': [],
                'recommendations': []
            }
            
            datasets = analysis_results.get('datasets', [])
            
            for dataset in datasets:
                dataset_name = dataset.get('name', '')
                properties = dataset.get('properties', {})
                
                # Check for retention policy indicators
                has_retention_policy = self._check_retention_policy(properties)
                
                if not has_retention_policy:
                    retention_analysis['datasets_without_retention'].append(dataset_name)
            
            if retention_analysis['datasets_without_retention']:
                retention_analysis['recommendations'].extend([
                    "Implement data retention policies for all datasets",
                    "Set up automated data archival processes",
                    "Document retention requirements per data classification",
                    "Implement data lifecycle management"
                ])
            
            return retention_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing data retention: {str(e)}")
            return {}
    
    def _check_retention_policy(self, properties: Dict[str, Any]) -> bool:
        """Check if dataset has retention policy indicators"""
        try:
            props_str = json.dumps(properties).lower()
            retention_indicators = ['retention', 'lifecycle', 'archive', 'expiry', 'ttl']
            
            return any(indicator in props_str for indicator in retention_indicators)
            
        except Exception as e:
            self.logger.error(f"Error checking retention policy: {str(e)}")
            return False
    
    def _assess_encryption_usage(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess encryption implementation across datasets"""
        try:
            encryption_assessment = {
                'encrypted_datasets': [],
                'unencrypted_datasets': [],
                'encryption_recommendations': []
            }
            
            datasets = analysis_results.get('datasets', [])
            
            for dataset in datasets:
                dataset_name = dataset.get('name', '')
                dataset_type = dataset.get('type', '')
                properties = dataset.get('properties', {})
                
                # Check for encryption indicators
                is_encrypted = self._check_encryption_indicators(properties, dataset_type)
                
                encryption_info = {
                    'dataset_name': dataset_name,
                    'dataset_type': dataset_type,
                    'encryption_status': 'Encrypted' if is_encrypted else 'Unknown/Unencrypted'
                }
                
                if is_encrypted:
                    encryption_assessment['encrypted_datasets'].append(encryption_info)
                else:
                    encryption_assessment['unencrypted_datasets'].append(encryption_info)
            
            # Generate recommendations
            if encryption_assessment['unencrypted_datasets']:
                encryption_assessment['encryption_recommendations'].extend([
                    "Enable encryption at rest for all sensitive datasets",
                    "Implement encryption in transit for data movement",
                    "Use Azure Key Vault for key management",
                    "Consider column-level encryption for highly sensitive data"
                ])
            
            return encryption_assessment
            
        except Exception as e:
            self.logger.error(f"Error assessing encryption usage: {str(e)}")
            return {}
    
    def _check_encryption_indicators(self, properties: Dict[str, Any], dataset_type: str) -> bool:
        """Check for encryption indicators in dataset properties"""
        try:
            props_str = json.dumps(properties).lower()
            encryption_indicators = ['encrypted', 'encryption', 'ssl', 'tls', 'https']
            
            # Some dataset types have encryption by default
            encrypted_by_default = ['azuresqldatabase', 'azureblob', 'azuredatalakestore']
            
            return (
                any(indicator in props_str for indicator in encryption_indicators) or
                any(default_type in dataset_type.lower() for default_type in encrypted_by_default)
            )
            
        except Exception as e:
            self.logger.error(f"Error checking encryption indicators: {str(e)}")
            return False
    
    def _analyze_audit_trails(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze audit trail capabilities and gaps"""
        try:
            audit_analysis = {
                'monitoring_coverage': {},
                'audit_gaps': [],
                'recommendations': []
            }
            
            # Check monitoring data availability
            monitoring_data = analysis_results.get('monitoring', {})
            pipeline_runs = monitoring_data.get('pipeline_runs', [])
            trigger_runs = monitoring_data.get('trigger_runs', [])
            
            audit_analysis['monitoring_coverage'] = {
                'pipeline_runs_available': len(pipeline_runs) > 0,
                'trigger_runs_available': len(trigger_runs) > 0,
                'activity_runs_tracked': bool(monitoring_data.get('activity_runs')),
                'total_pipeline_runs': len(pipeline_runs),
                'total_trigger_runs': len(trigger_runs)
            }
            
            # Identify audit gaps
            if not pipeline_runs:
                audit_analysis['audit_gaps'].append("No pipeline execution logs available")
            
            if not trigger_runs:
                audit_analysis['audit_gaps'].append("No trigger execution logs available")
            
            # Generate recommendations
            audit_analysis['recommendations'].extend([
                "Enable comprehensive logging for all ADF activities",
                "Integrate with Azure Monitor for centralized logging",
                "Set up log retention policies",
                "Implement real-time monitoring and alerting",
                "Regular audit log reviews and analysis"
            ])
            
            return audit_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing audit trails: {str(e)}")
            return {}