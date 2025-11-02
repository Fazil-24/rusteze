# setup_dynamodb.py
"""
DynamoDB Tables Setup for Compliance Agent
Creates tables and populates with initial compliance control data
"""

import boto3
import json
from datetime import datetime
import sys

# AWS clients
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
dynamodb_client = boto3.client('dynamodb', region_name='us-east-1')

def print_step(message):
    """Print formatted step message"""
    print(f"\n{'='*60}")
    print(f"  {message}")
    print(f"{'='*60}\n")

def create_incidents_table():
    """Create ComplianceIncidents table"""
    
    print_step("Creating ComplianceIncidents Table")
    
    try:
        table = dynamodb.create_table(
            TableName='ComplianceIncidents',
            KeySchema=[
                {'AttributeName': 'incident_id', 'KeyType': 'HASH'}  # Partition key
            ],
            AttributeDefinitions=[
                {'AttributeName': 'incident_id', 'AttributeType': 'S'},
                {'AttributeName': 'timestamp', 'AttributeType': 'S'},
                {'AttributeName': 'status', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'StatusIndex',
                    'KeySchema': [
                        {'AttributeName': 'status', 'KeyType': 'HASH'},
                        {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                }
            ],
            BillingMode='PAY_PER_REQUEST',
            Tags=[
                {'Key': 'Project', 'Value': 'ComplianceOrchestrator'},
                {'Key': 'Environment', 'Value': 'Demo'}
            ]
        )
        
        print("⏳ Waiting for table to be created...")
        table.wait_until_exists()
        
        print(f"✅ Table created successfully")
        print(f"   Table Name: ComplianceIncidents")
        print(f"   Primary Key: incident_id (String)")
        print(f"   GSI: StatusIndex (status, timestamp)")
        print(f"   Billing: PAY_PER_REQUEST")
        
        return True
        
    except dynamodb_client.exceptions.ResourceInUseException:
        print(f"⚠️  Table ComplianceIncidents already exists")
        return True
    except Exception as e:
        print(f"❌ Error creating table: {e}")
        return False

def create_controls_table():
    """Create ComplianceControls table"""
    
    print_step("Creating ComplianceControls Table")
    
    try:
        table = dynamodb.create_table(
            TableName='ComplianceControls',
            KeySchema=[
                {'AttributeName': 'control_id', 'KeyType': 'HASH'}  # Partition key
            ],
            AttributeDefinitions=[
                {'AttributeName': 'control_id', 'AttributeType': 'S'},
                {'AttributeName': 'violation_type', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'ViolationTypeIndex',
                    'KeySchema': [
                        {'AttributeName': 'violation_type', 'KeyType': 'HASH'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                }
            ],
            BillingMode='PAY_PER_REQUEST',
            Tags=[
                {'Key': 'Project', 'Value': 'ComplianceOrchestrator'},
                {'Key': 'Environment', 'Value': 'Demo'}
            ]
        )
        
        print("⏳ Waiting for table to be created...")
        table.wait_until_exists()
        
        print(f"✅ Table created successfully")
        print(f"   Table Name: ComplianceControls")
        print(f"   Primary Key: control_id (String)")
        print(f"   GSI: ViolationTypeIndex (violation_type)")
        print(f"   Billing: PAY_PER_REQUEST")
        
        return True
        
    except dynamodb_client.exceptions.ResourceInUseException:
        print(f"⚠️  Table ComplianceControls already exists")
        return True
    except Exception as e:
        print(f"❌ Error creating table: {e}")
        return False

def populate_control_mappings():
    """Populate ComplianceControls with framework mappings"""
    
    print_step("Populating Compliance Control Mappings")
    
    table = dynamodb.Table('ComplianceControls')
    
    controls = [
        {
            'control_id': 'SEC_GROUP_001',
            'violation_type': 'security_group_misconfiguration',
            'title': 'Exposed Database Ports to Internet',
            'frameworks': [
                'PCI-DSS 1.3 - Prohibit direct public access',
                'ISO-27001 A.13.1.3 - Segregation in networks',
                'GDPR Article 32(1)(b) - Security of processing',
                'HIPAA 164.312(e)(1) - Transmission security'
            ],
            'description': 'Database ports (3306, 1433, 5432, 27017) must not be exposed to 0.0.0.0/0',
            'remediation': 'Remove public ingress rules, restrict to application tier subnets only',
            'severity': 'critical',
            'cvss_score': 9.8,
            'regulatory_penalties': 'PCI-DSS: $5k-$100k/month, GDPR: Up to €20M or 4% revenue',
            'audit_evidence': [
                'Security group configuration screenshots',
                'Network architecture diagrams',
                'Firewall rule documentation'
            ],
            'aws_config_rule': 'restricted-ssh',
            'detection_method': 'AWS Config + Custom Lambda',
            'remediation_steps': [
                'Backup current security group configuration',
                'Remove 0.0.0.0/0 ingress rules for sensitive ports',
                'Add restricted rules (e.g., 10.0.0.0/8 for internal)',
                'Verify application connectivity',
                'Update network documentation'
            ]
        },
        {
            'control_id': 'PATCH_001',
            'violation_type': 'unpatched_vulnerability',
            'title': 'Missing Critical Security Patches',
            'frameworks': [
                'PCI-DSS 6.2 - Ensure systems are protected against known vulnerabilities',
                'ISO-27001 A.12.6.1 - Management of technical vulnerabilities',
                'HIPAA 164.308(a)(5)(ii)(B) - Protection from malicious software',
                'SOC 2 CC7.1 - Manage security patches'
            ],
            'description': 'Systems must have all critical and high-severity patches applied within 30 days',
            'remediation': 'Apply security patches via AWS Systems Manager Patch Manager',
            'severity': 'high',
            'cvss_score': 7.5,
            'regulatory_penalties': 'PCI-DSS: Potential decertification, ISO: Audit failure',
            'audit_evidence': [
                'Patch compliance reports',
                'Systems Manager inventory',
                'Patch deployment logs'
            ],
            'aws_service': 'AWS Systems Manager',
            'detection_method': 'SSM Patch Manager compliance scan',
            'remediation_steps': [
                'Run patch compliance scan',
                'Prioritize critical and high patches',
                'Schedule maintenance window',
                'Deploy patches via SSM Run Command',
                'Verify patch installation',
                'Reboot if required',
                'Re-scan for compliance'
            ]
        },
        {
            'control_id': 'MFA_001',
            'violation_type': 'mfa_disabled',
            'title': 'Multi-Factor Authentication Not Enabled',
            'frameworks': [
                'ISO-27001 A.9.4.3 - Password management system',
                'HIPAA 164.312(a)(2)(i) - Unique user identification',
                'PCI-DSS 8.3 - Multi-factor authentication',
                'SOC 2 CC6.1 - Logical access controls'
            ],
            'description': 'All privileged accounts must have MFA enabled',
            'remediation': 'Enable MFA for all IAM users with console access and privileged permissions',
            'severity': 'medium',
            'cvss_score': 6.5,
            'regulatory_penalties': 'HIPAA: $100-$50k per violation, ISO: Non-conformance',
            'audit_evidence': [
                'IAM credential report',
                'MFA device list',
                'Access policy documentation'
            ],
            'aws_config_rule': 'iam-user-mfa-enabled',
            'detection_method': 'AWS IAM Credential Report',
            'remediation_steps': [
                'Identify users without MFA',
                'Send notification to enable MFA',
                'Provide MFA setup instructions',
                'Set deadline for compliance',
                'Enforce with IAM policy after deadline',
                'Verify MFA enrollment'
            ]
        },
        {
            'control_id': 'ENCRYPT_001',
            'violation_type': 'unencrypted_storage',
            'title': 'Unencrypted Data at Rest',
            'frameworks': [
                'GDPR Article 32(1)(a) - Pseudonymisation and encryption',
                'HIPAA 164.312(a)(2)(iv) - Encryption',
                'PCI-DSS 3.4 - Render PAN unreadable',
                'ISO-27001 A.10.1.1 - Cryptographic controls'
            ],
            'description': 'All storage containing sensitive data must be encrypted at rest',
            'remediation': 'Enable encryption for S3 buckets, EBS volumes, RDS databases',
            'severity': 'high',
            'cvss_score': 8.2,
            'regulatory_penalties': 'GDPR: Up to €20M, HIPAA: $50k per violation',
            'audit_evidence': [
                'S3 bucket encryption status',
                'EBS volume encryption report',
                'RDS encryption settings',
                'KMS key usage logs'
            ],
            'aws_config_rules': [
                's3-bucket-server-side-encryption-enabled',
                'encrypted-volumes',
                'rds-storage-encrypted'
            ],
            'detection_method': 'AWS Config Rules',
            'remediation_steps': [
                'Identify unencrypted resources',
                'For S3: Enable default encryption with SSE-KMS',
                'For EBS: Create encrypted snapshot, restore as encrypted volume',
                'For RDS: Create encrypted read replica, promote to primary',
                'Update application configs if needed',
                'Verify encryption enabled'
            ]
        },
        {
            'control_id': 'LOG_001',
            'violation_type': 'logging_disabled',
            'title': 'CloudTrail or VPC Flow Logs Disabled',
            'frameworks': [
                'PCI-DSS 10.1 - Implement audit trails',
                'ISO-27001 A.12.4.1 - Event logging',
                'HIPAA 164.312(b) - Audit controls',
                'SOC 2 CC7.2 - System monitoring'
            ],
            'description': 'All AWS accounts must have CloudTrail and VPC Flow Logs enabled',
            'remediation': 'Enable CloudTrail for all regions and VPC Flow Logs for all VPCs',
            'severity': 'high',
            'cvss_score': 7.0,
            'regulatory_penalties': 'PCI-DSS: Audit failure, HIPAA: $50k per violation',
            'audit_evidence': [
                'CloudTrail configuration',
                'VPC Flow Logs settings',
                'Log retention policies',
                'S3 bucket for log storage'
            ],
            'aws_config_rule': 'cloud-trail-enabled',
            'detection_method': 'AWS Config + CloudWatch',
            'remediation_steps': [
                'Create S3 bucket for logs',
                'Enable CloudTrail for all regions',
                'Enable VPC Flow Logs for each VPC',
                'Set log retention to 7 years (compliance requirement)',
                'Enable log file validation',
                'Configure CloudWatch Logs integration',
                'Set up alerts for critical events'
            ]
        },
        {
            'control_id': 'ACCESS_001',
            'violation_type': 'excessive_permissions',
            'title': 'Overly Permissive IAM Policies',
            'frameworks': [
                'ISO-27001 A.9.2.3 - Management of privileged access rights',
                'PCI-DSS 7.1 - Limit access to system components',
                'HIPAA 164.308(a)(4) - Access authorization',
                'SOC 2 CC6.3 - Least privilege'
            ],
            'description': 'IAM policies must follow principle of least privilege',
            'remediation': 'Review and restrict overly broad IAM policies (e.g., "*" actions)',
            'severity': 'medium',
            'cvss_score': 6.0,
            'regulatory_penalties': 'All frameworks: Non-compliance, potential data breach',
            'audit_evidence': [
                'IAM policy review report',
                'Access Analyzer findings',
                'Unused permissions list'
            ],
            'aws_service': 'IAM Access Analyzer',
            'detection_method': 'IAM Access Analyzer + Lambda',
            'remediation_steps': [
                'Run IAM Access Analyzer',
                'Identify policies with "*" permissions',
                'Review last accessed information',
                'Create scoped-down policies',
                'Test new policies in dev environment',
                'Apply least privilege policies',
                'Remove unused permissions'
            ]
        }
    ]
    
    # Insert controls
    for control in controls:
        try:
            table.put_item(Item=control)
            print(f"✅ Added: {control['control_id']} - {control['title']}")
        except Exception as e:
            print(f"❌ Error adding {control['control_id']}: {e}")
    
    print(f"\n✅ Successfully populated {len(controls)} compliance controls")

def create_sample_incidents():
    """Create sample incidents for demo"""
    
    print_step("Creating Sample Incidents (for demo)")
    
    table = dynamodb.Table('ComplianceIncidents')
    
    sample_incidents = [
        {
            'incident_id': 'DEMO_001',
            'type': 'security_group_misconfiguration',
            'severity': 'critical',
            'description': 'MySQL port 3306 exposed to internet (0.0.0.0/0)',
            'resource': 'sg-demo-prod-db',
            'resource_name': 'Production Database Security Group',
            'details': {
                'port': 3306,
                'cidr': '0.0.0.0/0',
                'protocol': 'tcp',
                'vpc_id': 'vpc-demo123'
            },
            'timestamp': datetime.now().isoformat(),
            'status': 'detected',
            'detected_by': 'AWS Config Rule'
        },
        {
            'incident_id': 'DEMO_002',
            'type': 'unpatched_vulnerability',
            'severity': 'high',
            'description': '15 critical security patches missing on web servers',
            'resource': 'i-demo-web-01',
            'resource_name': 'Web Server 01',
            'details': {
                'missing_patches': 15,
                'cve_list': ['CVE-2024-50784', 'CVE-2024-49123'],
                'os': 'Amazon Linux 2023'
            },
            'timestamp': datetime.now().isoformat(),
            'status': 'detected',
            'detected_by': 'AWS Systems Manager'
        }
    ]
    
    for incident in sample_incidents:
        try:
            table.put_item(Item=incident)
            print(f"✅ Created sample incident: {incident['incident_id']}")
        except Exception as e:
            print(f"❌ Error creating incident: {e}")

def verify_tables():
    """Verify tables were created successfully"""
    
    print_step("Verifying Tables")
    
    try:
        # List all tables
        tables = dynamodb_client.list_tables()['TableNames']
        
        required_tables = ['ComplianceIncidents', 'ComplianceControls']
        
        for table_name in required_tables:
            if table_name in tables:
                # Get item count
                table = dynamodb.Table(table_name)
                response = table.scan(Select='COUNT')
                count = response['Count']
                
                print(f"✅ {table_name}: {count} items")
            else:
                print(f"❌ {table_name}: Not found")
        
        return True
        
    except Exception as e:
        print(f"❌ Error verifying tables: {e}")
        return False

def main():
    """Main execution flow"""
    
    print("\n" + "="*60)
    print("  🗄️  DynamoDB Setup for Compliance Agent")
    print("="*60)
    
    try:
        # Create tables
        if not create_incidents_table():
            sys.exit(1)
        
        if not create_controls_table():
            sys.exit(1)
        
        # Populate data
        populate_control_mappings()
        create_sample_incidents()
        
        # Verify
        verify_tables()
        
        print_step("✅ DYNAMODB SETUP COMPLETE!")
        
        print("\n📋 Tables Created:")
        print("  • ComplianceIncidents - Stores detected violations")
        print("  • ComplianceControls - Compliance framework mappings")
        
        print("\n📊 Data Populated:")
        print("  • 6 compliance control mappings")
        print("  • 2 sample incidents for demo")
        
        print("\n🎯 Next Steps:")
        print("  1. Run: python create_bedrock_agents.py")
        print("  2. Deploy Lambda functions: sam build && sam deploy")
        print("  3. Start UI: streamlit run app.py\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
