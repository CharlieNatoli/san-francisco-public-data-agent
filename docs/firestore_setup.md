# Firestore Setup for Production Tracking

## Setup Instructions

### 1. Enable Firestore in Google Cloud Console
- Go to https://console.cloud.google.com/firestore
- Select your project: `data-analysis-agent-472416`
- Choose "Native Mode" (not Datastore mode)
- Select region: `us-central1` (same as Cloud Run)

### 2. Set Environment Variables in Cloud Run
Add these to your Cloud Run service environment variables:
```bash
ENVIRONMENT=production
GOOGLE_CLOUD_PROJECT_ID=data-analysis-agent-472416
```

### 3. Data Structure
The system will automatically create these collections:

```
/conversations/{thread_id}
├── thread_id: string
├── client_ip: string
├── user_agent: string
├── started_at: timestamp
├── last_activity_at: timestamp
├── total_messages: number
├── total_tool_calls: number
├── environment: string
└── metadata: object

/conversations/{thread_id}/messages/{message_id}
├── thread_id: string
├── message_type: string (human|ai_thinking|ai_summary|tool_call|tool_result)
├── content: string
├── tool_name: string
├── tool_args: object
├── has_error: boolean
├── error_message: string
├── created_at: timestamp
└── metadata: object
```

## Cost Estimation

**Firestore Pricing (Pay-per-use):**
- Reads: $0.06 per 100K operations
- Writes: $0.18 per 100K operations
- Storage: $0.18/GB/month

**For 100 conversations/month with 10 messages each:**
- 100 conversation writes + 1000 message writes = 1100 writes
- Cost: ~$0.002/month (essentially free)

**For 1000 conversations/month:**
- Cost: ~$0.02/month

## Verification

**Local/Development:** Tracking is disabled (ENVIRONMENT != 'production')
**Evaluations:** Tracking is disabled (runs in development mode)  
**Production Only:** Tracking enabled when ENVIRONMENT=production

## Analytics Queries

To query usage data, you can use the Firebase Console or write queries:

```python
# Get recent conversations
conversations = tracking_db.get_recent_conversations(limit=50)

# Get conversation stats
stats = tracking_db.get_conversation_stats("some-thread-id")
```