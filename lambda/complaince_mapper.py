# lambda/mapper/compliance_mapper_bedrock.py
import json
import boto3
import os

bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')

def invoke_bedrock_model(prompt):
    """Direct Bedrock model invocation for compliance mapping"""
    
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 2000,
        "messages": [{
            "role": "user",
            "content": prompt
        }],
        "temperature": 0.1,  # Low temperature for precise compliance mapping
        "top_p": 0.9
    })
    
    try:
        response = bedrock_runtime.invoke_model(
            modelId='anthropic.claude-3-5-sonnet-20241022-v2:0',
            body=body
        )
        
        response_body = json.loads(response['body'].read())
        return response_body['content'][0]['text']
        
    except Exception as e:
        print(f"Error invoking Bedrock: {e}")
        return None

def lambda_handler(event, context):
    """Enhanced mapper using Bedrock AI"""
    
    incidents = event.get('incidents', [])
    
    mapped_results = []
    
    for incident in incidents:
        prompt = f"""You are a compliance expert. Map this security incident to specific compliance framework controls.

Incident: {incident['description']}
Type: {incident['type']}
Severity: {incident['severity']}
Resource: {incident.get('resource', 'Unknown')}

Provide exact control IDs from:
- ISO 27001 (Annex A controls like A.12.6.1)
- PCI-DSS (Requirements like 6.2, 1.3)
- GDPR (Articles like Article 32)
- HIPAA (Sections like 164.312(a)(2)(i))

Also provide:
- Risk score (0-10)
- Recommended remediation actions
- Regulatory consequences if not fixed

Respond in JSON format:
{{
  "frameworks_violated": ["PCI-DSS 6.2", "ISO-27001 A.12.6.1"],
  "risk_score": 9.5,
  "remediation": "Apply security patches within 24 hours",
  "regulatory_impact": "Potential PCI-DSS non-compliance"
}}"""

        bedrock_response = invoke_bedrock_model(prompt)
        
        if bedrock_response:
            try:
                # Parse JSON from Bedrock response
                analysis = json.loads(bedrock_response)
                
                mapped_results.append({
                    'incident_id': incident['incident_id'],
                    'frameworks_violated': analysis.get('frameworks_violated', []),
                    'risk_score': analysis.get('risk_score', 5),
                    'recommended_remediation': analysis.get('remediation', ''),
                    'regulatory_impact': analysis.get('regulatory_impact', ''),
                    'ai_powered': True
                })
                
            except json.JSONDecodeError:
                # Fallback to text response
                mapped_results.append({
                    'incident_id': incident['incident_id'],
                    'bedrock_analysis': bedrock_response,
                    'ai_powered': True
                })
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'mapped_incidents': len(mapped_results),
            'results': mapped_results
        })
    }
