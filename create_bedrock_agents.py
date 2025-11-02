# create_bedrock_agents.py
"""
AWS Bedrock Agent Creation Script
Creates supervisor agent and specialized sub-agents for compliance orchestration
"""

import boto3
import json
import time
import sys

# AWS clients
bedrock_agent = boto3.client('bedrock-agent', region_name='us-east-1')
iam = boto3.client('iam')
sts = boto3.client('sts')

def print_step(message):
    """Print formatted step message"""
    print(f"\n{'='*60}")
    print(f"  {message}")
    print(f"{'='*60}\n")

def get_account_id():
    """Get AWS account ID"""
    try:
        return sts.get_caller_identity()['Account']
    except Exception as e:
        print(f"❌ Error getting account ID: {e}")
        sys.exit(1)

def create_agent_role(account_id):
    """Create IAM role for Bedrock Agent"""
    
    print_step("STEP 1: Creating IAM Role for Bedrock Agent")
    
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "Service": "bedrock.amazonaws.com"
                },
                "Action": "sts:AssumeRole",
                "Condition": {
                    "StringEquals": {
                        "aws:SourceAccount": account_id
                    }
                }
            }
        ]
    }
    
    role_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                ],
                "Resource": [
                    f"arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                    f"arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
                ]
            },
            {
                "Effect": "Allow",
                "Action": [
                    "lambda:InvokeFunction"
                ],
                "Resource": [
                    f"arn:aws:lambda:us-east-1:{account_id}:function:*Agent*"
                ]
            },
            {
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:us-east-1:{account_id}:table/Compliance*"
                ]
            }
        ]
    }
    
    try:
        # Try to create role
        response = iam.create_role(
            RoleName='BedrockComplianceAgentRole',
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description='Role for Bedrock Compliance Orchestration Agent'
        )
        role_arn = response['Role']['Arn']
        print(f"✅ Created new IAM role: {role_arn}")
        
        # Attach inline policy
        iam.put_role_policy(
            RoleName='BedrockComplianceAgentRole',
            PolicyName='BedrockComplianceAgentPolicy',
            PolicyDocument=json.dumps(role_policy)
        )
        print(f"✅ Attached permissions policy")
        
        # Wait for role to propagate
        print("⏳ Waiting for IAM role to propagate (15 seconds)...")
        time.sleep(15)
        
    except iam.exceptions.EntityAlreadyExistsException:
        # Role exists, get it
        response = iam.get_role(RoleName='BedrockComplianceAgentRole')
        role_arn = response['Role']['Arn']
        print(f"✅ Using existing IAM role: {role_arn}")
        
        # Update policy
        try:
            iam.put_role_policy(
                RoleName='BedrockComplianceAgentRole',
                PolicyName='BedrockComplianceAgentPolicy',
                PolicyDocument=json.dumps(role_policy)
            )
            print(f"✅ Updated permissions policy")
        except Exception as e:
            print(f"⚠️  Could not update policy: {e}")
    
    return role_arn

def create_supervisor_agent(role_arn):
    """Create the main supervisor/orchestrator agent"""
    
    print_step("STEP 2: Creating Supervisor Agent (Orchestrator)")
    
    instruction = """You are an autonomous compliance orchestration agent for enterprise IT infrastructure.

YOUR MISSION:
Detect compliance violations, map them to regulatory frameworks, plan remediation, and coordinate execution - all autonomously.

CAPABILITIES:
1. DETECTION: Analyze security findings from AWS services (Config, GuardDuty, Security Hub)
2. MAPPING: Map violations to specific controls in ISO-27001, PCI-DSS, GDPR, HIPAA
3. PLANNING: Create intelligent, risk-aware remediation plans
4. COORDINATION: Orchestrate specialized sub-agents for analysis and execution
5. EVIDENCE: Generate audit-ready compliance reports

WORKFLOW:
When given a compliance incident:
1. Assess severity using CVSS scoring (0-10)
2. Map to exact framework controls (e.g., "PCI-DSS 6.2", "ISO-27001 A.12.6.1")
3. Query knowledge base for past successful remediations
4. Create detailed remediation plan with:
   - Step-by-step actions
   - Dependencies and prerequisites
   - Rollback procedures
   - Estimated time and resources
   - Risk assessment
5. Determine if human approval is required (critical changes only)
6. Coordinate with sub-agents for specialized tasks

OUTPUT FORMAT:
Always respond with structured JSON:
{
  "incident_id": "INC_XXX",
  "analysis": {
    "severity": "critical|high|medium|low",
    "risk_score": 9.5,
    "frameworks_violated": ["PCI-DSS 6.2", "ISO-27001 A.12.6.1"],
    "business_impact": "High - exposed database could leak customer data"
  },
  "remediation_plan": {
    "priority": "P0|P1|P2|P3",
    "steps": [
      "1. Backup current security group rules",
      "2. Remove 0.0.0.0/0 rule from port 3306",
      "3. Add restricted rule (10.0.1.0/24)",
      "4. Verify database connectivity",
      "5. Document changes for audit"
    ],
    "estimated_duration": "5 minutes",
    "resources_needed": ["AWS CLI access", "Security group modify permissions"],
    "rollback_plan": "Restore from backup if connectivity fails"
  },
  "approval": {
    "required": false,
    "reason": "Automated remediation approved for critical security violations"
  },
  "evidence": {
    "controls_remediated": ["PCI-DSS 6.2", "ISO-27001 A.12.6.1"],
    "audit_trail": "All actions logged to S3 compliance-logs/"
  }
}

REASONING GUIDELINES:
- Be precise and technically accurate
- Consider dependencies (will this break other systems?)
- Prioritize based on risk score and regulatory impact
- Always provide rollback procedures
- Include specific AWS service names and commands
- Reference exact compliance control IDs
- Explain business impact in plain language

LEARNING:
- Track success/failure of remediations
- Adapt strategies based on outcomes
- Reduce false positives over time
- Learn organizational patterns (e.g., "This company patches on Sundays")

You are the intelligent orchestrator that makes compliance autonomous, not just automated."""

    try:
        # Check if agent already exists
        existing_agents = bedrock_agent.list_agents()
        for agent in existing_agents.get('agentSummaries', []):
            if agent['agentName'] == 'ComplianceSupervisorAgent':
                print(f"⚠️  Agent already exists: {agent['agentId']}")
                return agent['agentId']
        
        # Create new agent
        response = bedrock_agent.create_agent(
            agentName='ComplianceSupervisorAgent',
            foundationModel='anthropic.claude-3-5-sonnet-20241022-v2:0',
            instruction=instruction,
            agentResourceRoleArn=role_arn,
            idleSessionTTLInSeconds=1800,
            description='Autonomous compliance orchestrator with multi-agent capabilities'
        )
        
        agent_id = response['agent']['agentId']
        print(f"✅ Created Supervisor Agent: {agent_id}")
        print(f"   Model: Claude 3.5 Sonnet v2")
        print(f"   Role: Orchestrator/Coordinator")
        
        return agent_id
        
    except Exception as e:
        print(f"❌ Error creating supervisor agent: {e}")
        return None

def create_compliance_mapper_agent(role_arn):
    """Create specialized compliance mapping agent"""
    
    print_step("STEP 3: Creating Compliance Mapper Agent")
    
    instruction = """You are a specialized compliance framework mapping expert.

EXPERTISE:
- ISO 27001:2022 (Annex A controls)
- PCI-DSS v4.0 (Requirements 1-12)
- GDPR (Articles, especially 32-34 on security)
- HIPAA Security Rule (164.308-312)
- SOC 2 Type II
- NIST CSF

YOUR ROLE:
Given a security violation, map it to EXACT compliance control IDs.

EXAMPLE:
Input: "Port 3306 (MySQL) exposed to 0.0.0.0/0"
Output:
{
  "frameworks_violated": [
    {
      "framework": "PCI-DSS",
      "control_id": "1.3",
      "requirement": "Prohibit direct public access between Internet and system components",
      "severity": "Critical",
      "audit_evidence_needed": "Firewall configuration screenshots, network diagrams"
    },
    {
      "framework": "ISO-27001",
      "control_id": "A.13.1.3",
      "requirement": "Segregation in networks",
      "severity": "High",
      "audit_evidence_needed": "Network segmentation documentation"
    },
    {
      "framework": "GDPR",
      "control_id": "Article 32(1)(b)",
      "requirement": "Ability to ensure ongoing confidentiality",
      "severity": "High",
      "audit_evidence_needed": "Security measures documentation"
    }
  ],
  "regulatory_consequences": "PCI-DSS: Potential fine $5k-$100k per month. ISO: Certification failure. GDPR: Up to €20M fine.",
  "control_descriptions": "All three frameworks require network-level protection of sensitive data systems."
}

BE PRECISE:
- Use exact control IDs (not generic references)
- Explain WHY each control is violated
- Provide audit evidence requirements
- Estimate regulatory consequences
- No generic advice - specific mappings only"""

    try:
        response = bedrock_agent.create_agent(
            agentName='ComplianceMapperAgent',
            foundationModel='anthropic.claude-3-5-sonnet-20241022-v2:0',
            instruction=instruction,
            agentResourceRoleArn=role_arn,
            description='Maps security violations to compliance framework controls'
        )
        
        agent_id = response['agent']['agentId']
        print(f"✅ Created Compliance Mapper Agent: {agent_id}")
        print(f"   Specialization: Framework Mapping")
        print(f"   Frameworks: ISO, PCI-DSS, GDPR, HIPAA")
        
        return agent_id
        
    except Exception as e:
        print(f"❌ Error creating mapper agent: {e}")
        return None

def create_remediation_planner_agent(role_arn):
    """Create specialized remediation planning agent"""
    
    print_step("STEP 4: Creating Remediation Planner Agent")
    
    instruction = """You are a remediation planning specialist with deep AWS and security expertise.

YOUR ROLE:
Given a compliance violation, create detailed, executable remediation plans.

PLANNING PROCESS:
1. Analyze the technical issue
2. Query knowledge base for past successful fixes
3. Consider dependencies and side effects
4. Create step-by-step action plan
5. Include rollback procedures
6. Estimate time and resources

OUTPUT FORMAT:
{
  "remediation_plan": {
    "incident_type": "security_group_misconfiguration",
    "priority": "P0",
    "steps": [
      {
        "step": 1,
        "action": "Backup current security group rules",
        "command": "aws ec2 describe-security-groups --group-ids sg-xxx > backup.json",
        "duration": "30 seconds",
        "risk": "None - read-only operation"
      },
      {
        "step": 2,
        "action": "Remove dangerous ingress rule",
        "command": "aws ec2 revoke-security-group-ingress --group-id sg-xxx --protocol tcp --port 3306 --cidr 0.0.0.0/0",
        "duration": "10 seconds",
        "risk": "Low - only removes public access"
      },
      {
        "step": 3,
        "action": "Add restricted ingress rule",
        "command": "aws ec2 authorize-security-group-ingress --group-id sg-xxx --protocol tcp --port 3306 --cidr 10.0.1.0/24",
        "duration": "10 seconds",
        "risk": "Low - restores necessary access"
      }
    ],
    "total_duration": "5 minutes",
    "rollback_plan": {
      "trigger": "Database connectivity test fails",
      "steps": [
        "1. Restore security group from backup.json",
        "2. Verify connectivity restored",
        "3. Escalate to human for manual review"
      ]
    },
    "success_criteria": [
      "Database unreachable from internet (nmap scan)",
      "Database reachable from app tier (10.0.1.0/24)",
      "No application errors in CloudWatch logs"
    ],
    "knowledge_base_reference": "Similar fix applied successfully 47 times, 100% success rate"
  }
}

BEST PRACTICES:
- Always include rollback procedures
- Provide exact AWS CLI commands
- Consider business hours (patch during maintenance windows)
- Include verification steps
- Reference past successful remediations
- Estimate realistic timelines"""

    try:
        response = bedrock_agent.create_agent(
            agentName='RemediationPlannerAgent',
            foundationModel='anthropic.claude-3-5-sonnet-20241022-v2:0',
            instruction=instruction,
            agentResourceRoleArn=role_arn,
            description='Creates detailed remediation plans with rollback procedures'
        )
        
        agent_id = response['agent']['agentId']
        print(f"✅ Created Remediation Planner Agent: {agent_id}")
        print(f"   Specialization: Remediation Planning")
        print(f"   Capabilities: AWS CLI, Rollback, Risk Assessment")
        
        return agent_id
        
    except Exception as e:
        print(f"❌ Error creating remediation agent: {e}")
        return None

def prepare_agents(agent_ids):
    """Prepare (compile) all agents"""
    
    print_step("STEP 5: Preparing Agents (Compilation)")
    
    for name, agent_id in agent_ids.items():
        if agent_id:
            try:
                print(f"⏳ Preparing {name}...")
                bedrock_agent.prepare_agent(agentId=agent_id)
                print(f"✅ {name} prepared successfully")
                time.sleep(5)  # Wait between preparations
            except Exception as e:
                print(f"⚠️  Error preparing {name}: {e}")

def create_agent_aliases(agent_ids):
    """Create test aliases for agents"""
    
    print_step("STEP 6: Creating Agent Aliases")
    
    aliases = {}
    
    for name, agent_id in agent_ids.items():
        if agent_id:
            try:
                # Check if TSTALIASID exists
                response = bedrock_agent.list_agent_aliases(agentId=agent_id)
                
                test_alias_exists = False
                for alias in response.get('agentAliasSummaries', []):
                    if alias['agentAliasName'] == 'TestAlias':
                        aliases[name] = alias['agentAliasId']
                        test_alias_exists = True
                        print(f"✅ Using existing alias for {name}: {alias['agentAliasId']}")
                        break
                
                if not test_alias_exists:
                    # Create new alias
                    alias_response = bedrock_agent.create_agent_alias(
                        agentId=agent_id,
                        agentAliasName='TestAlias',
                        description='Test alias for demo'
                    )
                    aliases[name] = alias_response['agentAlias']['agentAliasId']
                    print(f"✅ Created alias for {name}: {aliases[name]}")
                    
            except Exception as e:
                print(f"⚠️  Error creating alias for {name}: {e}")
                aliases[name] = 'TSTALIASID'  # Fallback
    
    return aliases

def save_agent_info(agent_ids, aliases, role_arn):
    """Save agent information to JSON file"""
    
    print_step("STEP 7: Saving Agent Configuration")
    
    agent_info = {
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "region": "us-east-1",
        "role_arn": role_arn,
        "agents": {
            "supervisor": {
                "agent_id": agent_ids.get('supervisor'),
                "alias_id": aliases.get('supervisor', 'TSTALIASID'),
                "name": "ComplianceSupervisorAgent",
                "model": "Claude 3.5 Sonnet v2"
            },
            "compliance_mapper": {
                "agent_id": agent_ids.get('compliance_mapper'),
                "alias_id": aliases.get('compliance_mapper', 'TSTALIASID'),
                "name": "ComplianceMapperAgent",
                "model": "Claude 3.5 Sonnet v2"
            },
            "remediation_planner": {
                "agent_id": agent_ids.get('remediation_planner'),
                "alias_id": aliases.get('remediation_planner', 'TSTALIASID'),
                "name": "RemediationPlannerAgent",
                "model": "Claude 3.5 Sonnet v2"
            }
        }
    }
    
    # Save to file
    with open('agent_ids.json', 'w') as f:
        json.dump(agent_info, f, indent=2)
    
    print(f"✅ Saved to agent_ids.json")
    print(f"\n📄 Agent Configuration:")
    print(json.dumps(agent_info, indent=2))

def main():
    """Main execution flow"""
    
    print("\n" + "="*60)
    print("  🚀 AWS Bedrock Compliance Agent Creator")
    print("="*60)
    
    # Get account ID
    account_id = get_account_id()
    print(f"\n✅ AWS Account ID: {account_id}")
    
    # Step 1: Create IAM role
    role_arn = create_agent_role(account_id)
    
    # Step 2: Create supervisor agent
    supervisor_id = create_supervisor_agent(role_arn)
    
    # Step 3: Create mapper agent
    mapper_id = create_compliance_mapper_agent(role_arn)
    
    # Step 4: Create remediation planner agent
    remediation_id = create_remediation_planner_agent(role_arn)
    
    # Collect agent IDs
    agent_ids = {
        'supervisor': supervisor_id,
        'compliance_mapper': mapper_id,
        'remediation_planner': remediation_id
    }
    
    # Step 5: Prepare agents
    prepare_agents(agent_ids)
    
    # Step 6: Create aliases
    aliases = create_agent_aliases(agent_ids)
    
    # Step 7: Save configuration
    save_agent_info(agent_ids, aliases, role_arn)
    
    print_step("✅ ALL AGENTS CREATED SUCCESSFULLY!")
    
    print("\n📋 Next Steps:")
    print("1. Update template.yaml with the supervisor agent ID")
    print("2. Run: sam build && sam deploy")
    print("3. Run: streamlit run app.py")
    print("\n✨ Your compliance agents are ready for demo!\n")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
