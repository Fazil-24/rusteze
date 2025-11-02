# lambda/supervisor/bedrock_supervisor.py
import json
import boto3
import os

bedrock_runtime = boto3.client('bedrock-agent-runtime', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb')

# Get agent ID from environment variable (set during deployment)
SUPERVISOR_AGENT_ID = os.environ.get('SUPERVISOR_AGENT_ID')
AGENT_ALIAS_ID = 'TSTALIASID'  # Test alias

def invoke_bedrock_agent(prompt, session_id='demo-session'):
    """Invoke Bedrock Supervisor Agent"""
    
    try:
        response = bedrock_runtime.invoke_agent(
            agentId=SUPERVISOR_AGENT_ID,
            agentAliasId=AGENT_ALIAS_ID,
            sessionId=session_id,
            inputText=prompt
        )
        
        # Process streaming response
        full_response = ""
        for event in response.get('completion', []):
            if 'chunk' in event:
                chunk = event['chunk']
                if 'bytes' in chunk:
                    full_response += chunk['bytes'].decode('utf-8')
        
        return full_response
        
    except Exception as e:
        print(f"Error invoking Bedrock agent: {e}")
        return None

def lambda_handler(event, context):
    """Main Lambda handler that orchestrates with Bedrock"""
    
    print("Starting Bedrock-powered compliance orchestration...")
    
    # Get incidents from DynamoDB
    table = dynamodb.Table('ComplianceIncidents')
    response = table.scan(
        FilterExpression='#status = :status',
        ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={':status': 'detected'}
    )
    
    incidents = response.get('Items', [])
    
    if not incidents:
        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'No incidents to process'})
        }
    
    results = []
    
    for incident in incidents:
        # Create prompt for Bedrock agent
        prompt = f"""Analyze this compliance incident and provide remediation guidance:

Incident ID: {incident['incident_id']}
Type: {incident['type']}
Severity: {incident['severity']}
Description: {incident['description']}
Resource: {incident['resource']}
Details: {json.dumps(incident.get('details', {}))}

Please provide:
1. Which compliance frameworks are violated (ISO-27001, PCI-DSS, GDPR, HIPAA)
2. Specific control IDs violated
3. Step-by-step remediation plan
4. Risk score (0-10)
5. Estimated time to remediate
6. Whether human approval is required

Respond in JSON format."""

        # Invoke Bedrock agent
        print(f"Invoking Bedrock for incident: {incident['incident_id']}")
        agent_response = invoke_bedrock_agent(prompt)
        
        if agent_response:
            results.append({
                'incident_id': incident['incident_id'],
                'bedrock_analysis': agent_response
            })
            
            # Update incident status
            table.update_item(
                Key={'incident_id': incident['incident_id']},
                UpdateExpression='SET #status = :status, bedrock_analysis = :analysis',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={
                    ':status': 'analyzed',
                    ':analysis': agent_response
                }
            )
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'incidents_analyzed': len(results),
            'results': results
        })
    }
