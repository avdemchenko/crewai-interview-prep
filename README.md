# FastAPI Interview Preparation System with CrewAI

A comprehensive AI-powered interview preparation platform designed specifically for **Palantir Forward Deployed AI Engineer** positions. This system uses CrewAI to orchestrate realistic interview experiences with intelligent feedback.

## 🎯 Overview

This application simulates a realistic interview experience featuring:

- **Jackson Lamb**: Senior Hiring Manager at Palantir (Interviewer Agent)
- **AI Coach**: Expert interview coach providing detailed feedback
- **Multi-category Questions**: Technical, Problem-solving, Customer Interaction, Leadership, and Palantir-specific
- **Real-time Communication**: WebSocket support for interactive sessions
- **Comprehensive Analytics**: Track progress and identify improvement areas

## 🚀 Features

### Core Functionality
- ✅ **AI-Powered Interviews**: Realistic questions from experienced hiring manager persona
- ✅ **Intelligent Feedback**: Structured analysis with strengths, improvements, and next-level tips
- ✅ **Session Management**: Create, track, and manage interview sessions
- ✅ **Real-time Communication**: WebSocket support for interactive experiences
- ✅ **Progress Tracking**: Comprehensive analytics and performance metrics
- ✅ **Export Capabilities**: Generate detailed session reports

### Technical Features
- ✅ **FastAPI**: Modern, high-performance web framework
- ✅ **CrewAI Integration**: Multi-agent orchestration for complex interview flows
- ✅ **OpenAI Integration**: LLM-powered question generation and feedback
- ✅ **SQLite Database**: Persistent session and performance data
- ✅ **Async Operations**: Non-blocking database and API operations
- ✅ **Comprehensive Error Handling**: Robust error management and logging
- ✅ **API Documentation**: Auto-generated OpenAPI/Swagger documentation

## 📋 Prerequisites

- Python 3.8+
- OpenAI API key
- SQLite (included with Python)

## 🛠️ Installation

1. **Clone the repository** (or ensure you're in the project directory):
   ```bash
   cd interview_prep
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   Create a `.env` file in the project root:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   DATABASE_URL=sqlite:///./interview_sessions.db
   SECRET_KEY=your_secret_key_here
   DEBUG=True
   ```

5. **Initialize the database**:
   The database will be automatically initialized when you start the application.

## 🏃‍♂️ Running the Application

### Quick Start
```bash
# Activate virtual environment
source venv/bin/activate

# Start the server
python run.py
```

### Alternative Methods
```bash
# Development mode
python -m app.main

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Access Points
- **API**: http://localhost:8000
- **Interactive API Documentation**: http://localhost:8000/docs
- **Alternative API Documentation**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **App Info**: http://localhost:8000/info

## 💡 Usage Methods

### Method 1: Interactive Web Interface

Visit **http://localhost:8000/docs** for the Swagger UI where you can:
- Test all API endpoints interactively
- See request/response schemas
- Execute requests directly from the browser

### Method 2: Command Line (curl)

#### Create a Session
```bash
curl -X POST "http://localhost:8000/api/sessions/" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "your_user_id",
    "position": "Forward Deployed AI Engineer",
    "company": "Palantir"
  }'
```

#### Start Interview
```bash
curl -X POST "http://localhost:8000/api/interview/start" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "your_session_id"}'
```

#### Submit Answer
```bash
curl -X POST "http://localhost:8000/api/interview/answer" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your_session_id",
    "answer_text": "Your detailed answer here..."
  }'
```

### Method 3: Python Programming

```python
import requests

# Create session
response = requests.post("http://localhost:8000/api/sessions/", json={
    "user_id": "python_user",
    "position": "Forward Deployed AI Engineer"
})
session = response.json()

# Start interview
question_response = requests.post("http://localhost:8000/api/interview/start", 
    json={"session_id": session["id"]})
question = question_response.json()

print(f"Question: {question['question_text']}")
```

### Method 4: WebSocket Real-time

```python
import asyncio
import websockets
import json

async def interview_session():
    uri = "ws://localhost:8000/ws/interview/your_session_id"
    
    async with websockets.connect(uri) as websocket:
        # Get current question
        await websocket.send(json.dumps({
            "type": "get_current_question",
            "data": {}
        }))
        
        response = await websocket.recv()
        print(json.loads(response))

asyncio.run(interview_session())
```

## 🎯 Complete Interview Flow

### 1. Session Management
```bash
# Create session
SESSION=$(curl -s -X POST "http://localhost:8000/api/sessions/" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "demo_user"}' | jq -r '.id')

# Get session details
curl -s "http://localhost:8000/api/sessions/$SESSION" | jq

# List user sessions
curl -s "http://localhost:8000/api/sessions/?user_id=demo_user" | jq
```

### 2. Interview Process
```bash
# Start interview
curl -X POST "http://localhost:8000/api/interview/start" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\"}"

# Submit answer
curl -X POST "http://localhost:8000/api/interview/answer" \
  -H "Content-Type: application/json" \
  -d "{
    \"session_id\": \"$SESSION\",
    \"answer_text\": \"Your answer here\"
  }"

# Get next question
curl -X POST "http://localhost:8000/api/interview/next" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"$SESSION\"}"
```

### 3. Progress Tracking
```bash
# Check progress
curl -s "http://localhost:8000/api/interview/progress/$SESSION" | jq

# Get session feedback
curl -s "http://localhost:8000/api/feedback/$SESSION" | jq

# Get user analytics
curl -s "http://localhost:8000/api/analytics/progress?user_id=demo_user" | jq
```

### 4. Export Reports
```bash
# Export session report
curl -X POST "http://localhost:8000/api/feedback/export" \
  -H "Content-Type: application/json" \
  -d "{
    \"session_id\": \"$SESSION\",
    \"include_feedback\": true,
    \"format\": \"json\"
  }" -o report.json
```

## 📚 API Documentation

### Session Management Endpoints
- `POST /api/sessions/` - Create new interview session
- `GET /api/sessions/{session_id}` - Get session details
- `GET /api/sessions/` - List user sessions
- `DELETE /api/sessions/{session_id}` - Delete session

### Interview Flow Endpoints
- `POST /api/interview/start` - Start interview session
- `POST /api/interview/answer` - Submit answer to current question
- `GET /api/interview/question` - Get current question
- `POST /api/interview/next` - Move to next question

### Feedback & Analytics Endpoints
- `GET /api/feedback/{session_id}` - Get session feedback
- `GET /api/analytics/progress` - User progress analytics
- `POST /api/feedback/export` - Export session report

### WebSocket Endpoints
- `/ws/interview/{session_id}` - Real-time interview interaction

## 🎭 Character Profiles

### Jackson Lamb - Interviewer Agent
**Role**: Senior Hiring Manager at Palantir
**Background**: 
- 8+ years experience in AI/ML engineering roles
- Former startup CTO with Gen AI focus
- Expert in production ML systems at scale
- Deep experience with LLM implementations
- Strong background in customer-facing technical roles

**Interview Style**: 
- Practical, results-oriented questions
- Focus on real-world implementation challenges
- Emphasis on customer interaction and business impact
- Technical depth in Gen AI and ML fundamentals

### AI Coach Agent
**Role**: Senior Interview Coach specializing in AI/ML positions
**Expertise**: Providing structured feedback on technical and behavioral responses
**Feedback Format**: Organized analysis with improvement suggestions

## 📊 Question Categories

The system generates questions across 5 categories:

1. **Technical** (25%) - LLM implementation, ML systems, data pipelines
2. **Problem Solving** (25%) - System design, debugging, optimization  
3. **Customer Interaction** (20%) - Stakeholder management, communication
4. **Leadership** (15%) - Team collaboration, mentoring, decision-making
5. **Palantir Specific** (15%) - Forward deployment, client-facing roles

## 🔍 Sample Questions by Category

### Technical
- "Describe your experience implementing LLM workflows at production scale"
- "How would you evaluate the performance of a Gen AI solution?"
- "Walk me through building data processing pipelines for ML applications"

### Problem Solving  
- "A client's LLM system is producing inconsistent results. How would you fix this?"
- "How would you build an AI strategy for a regulated industry?"
- "Design a system to process millions of documents daily"

### Customer Interaction
- "A client is skeptical about AI ROI. How would you address their concerns?"
- "Describe translating technical concepts to non-technical stakeholders"
- "How do you handle conflicting requirements from different stakeholders?"

### Leadership
- "Describe leading a cross-functional team on an AI project"
- "How do you approach mentoring junior engineers?"
- "Tell me about a difficult technical decision affecting multiple teams"

### Palantir Specific
- "What interests you about forward deployment roles?"
- "How would you work with government clients with strict security requirements?"
- "Describe your experience working on-site with clients"

## 📈 Scoring System

- **Score Range**: 0-10 points per answer
- **Evaluation Criteria**:
  - Technical accuracy and depth
  - Use of specific examples
  - Problem-solving approach
  - Communication clarity
  - Business impact focus

## 🛠️ Advanced Features

### WebSocket Messages
```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/interview/session_id');

// Send messages
ws.send(JSON.stringify({
  "type": "submit_answer",
  "data": {"answer_text": "Your answer"}
}));

// Message types:
// - get_current_question
// - submit_answer  
// - request_next_question
// - get_progress
// - ping
```

### Batch Operations
```python
# Create multiple sessions
sessions = []
for i in range(5):
    response = requests.post("http://localhost:8000/api/sessions/", 
        json={"user_id": f"batch_user_{i}"})
    sessions.append(response.json())
```

### Error Handling
```python
try:
    response = requests.post(url, json=data)
    response.raise_for_status()
    return response.json()
except requests.exceptions.HTTPError as e:
    print(f"HTTP Error: {e}")
except requests.exceptions.RequestException as e:
    print(f"Request Error: {e}")
```

## 🔧 Configuration

### Environment Variables
```bash
# Required
OPENAI_API_KEY=your_api_key_here

# Optional
DATABASE_URL=sqlite:///./interview_sessions.db
SECRET_KEY=your_secret_key
DEBUG=True
SESSION_TIMEOUT_MINUTES=60
MAX_QUESTIONS_PER_SESSION=20
```

### Rate Limiting
- Default: 100 requests per hour per IP
- Configurable via `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_PERIOD`

## 🗂️ Project Structure

```
interview_prep/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py              # Configuration settings
│   ├── websocket.py           # WebSocket handlers
│   ├── models/                # Data models and database
│   │   ├── __init__.py
│   │   ├── database.py        # SQLAlchemy models
│   │   └── schemas.py         # Pydantic schemas
│   ├── agents/                # CrewAI agents
│   │   ├── __init__.py
│   │   ├── interviewer.py     # Jackson Lamb interviewer
│   │   └── coach.py           # AI coach agent
│   ├── api/                   # API endpoints
│   │   ├── __init__.py
│   │   ├── interview.py       # Interview flow endpoints
│   │   └── feedback.py        # Feedback and analytics
│   └── services/              # Business logic layer
│       ├── __init__.py
│       ├── crew_service.py    # CrewAI orchestration
│       └── session_service.py # Session management
├── examples/                  # Usage examples
│   ├── basic_interview_example.py
│   └── websocket_example.py
├── .env                       # Environment variables
├── requirements.txt           # Python dependencies
├── run.py                     # Simple startup script
└── README.md                 # This file
```

## 🚨 Troubleshooting

### Common Issues

1. **Connection Refused**
   ```bash
   # Check if server is running
   curl http://localhost:8000/health
   ```

2. **Session Not Found**
   ```bash
   # Verify session ID
   curl -s "http://localhost:8000/api/sessions/your_session_id"
   ```

3. **WebSocket Connection Failed**
   ```bash
   # Check WebSocket endpoint
   wscat -c ws://localhost:8000/ws/interview/session_id
   ```

4. **Database Errors**
   ```bash
   # Check database file permissions
   ls -la interview_sessions.db
   ```

### Debug Mode
```bash
# Enable debug logging
export DEBUG=True
python run.py
```

## 🧪 Testing

The application includes comprehensive error handling and logging. For testing:

1. **Manual Testing**: Use the interactive API documentation at `/docs`
2. **WebSocket Testing**: Use browser developer tools or WebSocket clients
3. **Health Checks**: Visit `/health` for application status

## 🔒 Security Considerations

- ✅ **Environment Variables**: Sensitive data stored in `.env` file
- ✅ **Input Validation**: Pydantic models validate all inputs
- ✅ **Error Handling**: Secure error messages without sensitive data exposure
- ✅ **CORS Configuration**: Configurable allowed origins
- ✅ **Rate Limiting**: Built-in FastAPI rate limiting support

## 🚀 Deployment

### Docker Deployment (Recommended)

Create a `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables for Production
```env
DEBUG=False
DATABASE_URL=postgresql://user:password@host:port/dbname  # For production
SECRET_KEY=your-production-secret-key
OPENAI_API_KEY=your-production-api-key
```

## 📞 Support

For issues or questions:
1. Check the logs in the terminal
2. Visit http://localhost:8000/docs for API documentation
3. Review the error messages in responses
4. Check the database file exists and is writable

## 🎯 Best Practices

1. **Always check session status** before submitting answers
2. **Use meaningful user IDs** for tracking
3. **Handle API errors gracefully** in your code
4. **Export session reports** for detailed analysis
5. **Monitor progress** to track improvement over time

## 📈 Performance Considerations

- **Async Operations**: All database and API operations are asynchronous
- **Connection Pooling**: SQLAlchemy handles database connection pooling
- **WebSocket Management**: Efficient connection management with cleanup
- **Memory Management**: Proper resource cleanup for long-running sessions
- **Logging**: Configurable logging levels for production optimization

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔄 Updates and Roadmap

### Current Version: 1.0.0
- ✅ Core interview functionality
- ✅ AI-powered feedback system
- ✅ WebSocket real-time communication
- ✅ Session management and analytics

### Planned Features:
- 📋 PDF export functionality
- 📋 Advanced analytics dashboard  
- 📋 Custom question templates
- 📋 Multi-language support
- 📋 Integration with calendar systems
- 📋 Voice interview capabilities

---

**Ready to ace your Palantir Forward Deployed AI Engineer interview? Start practicing now!** 🎯