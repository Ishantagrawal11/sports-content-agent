# 🏆 Sports AI Content Agent

An AI-powered sports content generation application that uses Large Language Models (LLMs), Web Search, and Retrieval-Augmented Generation (RAG) to create engaging and factually grounded sports content.

---

## 📌 Project Overview

Sports AI Content Agent is a web-based application that generates interactive sports content based on the user's selected:

- Sport
- Difficulty Level
- Content Type

The application combines:

- React for the frontend
- FastAPI for the backend
- Google Gemini as the LLM
- Tavily for web search
- ChromaDB for RAG-based knowledge retrieval

The retrieved sports information is provided to the LLM as contextual knowledge before generating the final content.

---

## ✨ Features

- 🏏 Multiple sports support
- 🎯 Easy, Medium and Hard difficulty levels
- 🤖 Gemini LLM integration
- 🌐 Tavily Web Search
- 🧠 ChromaDB-based Retrieval-Augmented Generation (RAG)
- 📝 Multiple sports content formats
- 🔄 Individual question regeneration
- 📚 Source display
- ✅ Structured output validation
- ⚡ FastAPI backend
- ⚛️ React frontend
- 🛡️ Error handling and fallback content
- 📊 Batch generation of 5 questions

---

## 📝 Supported Content Types

### 1. Multiple Choice Questions (MCQ)

Each MCQ contains:

- Question
- Exactly 4 options
- Correct answer
- Short explanation

The correct answer must match one of the available options.

---

### 2. True / False

Each question contains:

- Statement
- True or False answer
- Short explanation

The answer is restricted to:

```text
True
False

3. This-or-That Poll

Each poll contains:

Question
Exactly 2 options
No objectively correct answer

Polls are designed for engagement and opinion-based interaction.

4. Fill in the Blank

Each question contains:

A sentence with a blank
Correct answer
Short explanation

The blank is represented using:

_____
5. Guess the Number

Each question contains:

Numerical question
Target number
Accepted tolerance
Short explanation

For example:

Target: 100
Tolerance: ±5
🧠 Retrieval-Augmented Generation (RAG)

The application uses Retrieval-Augmented Generation to improve the factual relevance of generated sports content.

The RAG pipeline works as follows:

User Request
     ↓
Sport + Difficulty + Content Type
     ↓
Tavily Web Search
     ↓
Sports Information
     ↓
ChromaDB
     ↓
Relevant Knowledge Retrieval
     ↓
Gemini LLM
     ↓
Structured Content
     ↓
Pydantic Validation
     ↓
React Frontend
🔍 Web Search

Tavily is used to retrieve sports information from the web.

The application searches for relevant:

Facts
Statistics
Records
Players
Matches
Important events

The retrieved results are stored in ChromaDB and can later be retrieved as contextual information.

🧠 ChromaDB

ChromaDB is used as the application's vector knowledge store.

The retrieved sports information is stored in a persistent collection:

sports_knowledge

Relevant information is retrieved from ChromaDB based on the user's selected sport, difficulty and content type.

RAG status can be checked using:

GET /rag-status

Example:

{
  "collection": "sports_knowledge",
  "documents": 10
}
🤖 Large Language Model

Google Gemini is used as the Large Language Model.

Gemini receives:

Sport
Difficulty
Content Type
Retrieved web information
Retrieved ChromaDB context

The LLM then generates structured JSON content.

The generated response is validated before being returned to the frontend.

🏗️ System Architecture
                         ┌─────────────────────┐
                         │    React Frontend   │
                         │                     │
                         │ Sport               │
                         │ Difficulty          │
                         │ Content Type        │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │    FastAPI Backend  │
                         └──────────┬──────────┘
                                    │
                         ┌──────────┴──────────┐
                         │                     │
                         ▼                     ▼
                ┌────────────────┐    ┌────────────────┐
                │ Tavily Search  │    │   ChromaDB     │
                │                │    │                │
                │ Web Knowledge  │    │ RAG Retrieval  │
                └───────┬────────┘    └───────┬────────┘
                        │                     │
                        └──────────┬──────────┘
                                   ▼
                         ┌─────────────────────┐
                         │     Gemini LLM      │
                         │                     │
                         │ Content Generation  │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │ Schema Validation   │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │    React Frontend   │
                         │ Generated Content   │
                         │ + Sources           │
                         └─────────────────────┘
🛠️ Technology Stack
Frontend
React
JavaScript
CSS
Vite
Backend
Python
FastAPI
Pydantic
Uvicorn
AI / LLM
Google Gemini
Web Search
Tavily
RAG / Vector Database
ChromaDB
📂 Project Structure
sports-content-agent/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── backend/
│   ├── main.py
│   ├── rag.py
│   ├── .env
│   └── chroma_db/
│
└── README.md
⚙️ Installation and Setup
1. Open the project

Open the project folder in VS Code.

2. Backend Setup

Open a terminal and navigate to the backend:

cd backend

Create a virtual environment:

python -m venv venv

Activate it on Windows:

venv\Scripts\activate

Install the required packages:

pip install fastapi uvicorn python-dotenv google-genai tavily-python chromadb
🔑 Environment Variables

Create a .env file inside the backend folder.

Add:

GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
Security

Never upload real API keys to GitHub or share them publicly.

The .env file should be added to .gitignore.

▶️ Running the Backend

Inside the backend directory:

uvicorn main:app --reload

The backend will normally run at:

http://127.0.0.1:8000
▶️ Running the Frontend

Open another terminal.

Navigate to the frontend:

cd frontend

Install dependencies:

npm install

Start the development server:

npm run dev

The frontend will normally run at:

http://localhost:5173
🔌 API Endpoints
Root
GET /

Checks whether the API is running.

Health Check
GET /health

Returns the backend health status.

Test Gemini
GET /test-ai

Tests the Gemini API connection.

RAG Status
GET /rag-status

Shows the ChromaDB collection and number of stored documents.

Web Search
POST /web-search

Performs sports web search using Tavily and stores retrieved information in ChromaDB.

Generate Content
POST /generate

Generates five sports content items using:

Web Search
ChromaDB retrieval
Gemini
Schema validation
Regenerate Question
POST /regenerate

Generates a new individual question.

🔄 Application Workflow
User selects Sport
        ↓
User selects Difficulty
        ↓
User selects Content Type
        ↓
Generate 5 Questions
        ↓
Tavily Web Search
        ↓
Store Results in ChromaDB
        ↓
Retrieve Relevant RAG Context
        ↓
Send Context to Gemini
        ↓
Generate Structured JSON
        ↓
Validate Generated Content
        ↓
Display Questions
        ↓
Display Sources
✅ Content Validation

The backend validates generated content according to the selected content type.

MCQ
Exactly 4 options
Answer must match an option
True / False
Answer must be True or False
This-or-That Poll
Exactly 2 options
No correct answer
Answer is represented as N/A
Fill in the Blank
Question must contain _____
Guess the Number
Numerical target
Numerical tolerance
🔄 Regeneration

Users can regenerate an individual question without regenerating the entire batch.

The regeneration process also uses:

Web Search
    ↓
ChromaDB
    ↓
RAG Retrieval
    ↓
Gemini
    ↓
Validation
    ↓
New Question
📚 Sources

The application displays sources obtained from web search.

Each source can contain:

Source title
Source URL
Retrieved content
Search relevance score

This provides transparency about the information used during content generation.

🛡️ Error Handling

The backend handles:

Invalid AI responses
Invalid JSON
Missing MCQ options
Incorrect option count
Invalid True/False values
Invalid poll options
Invalid Fill in the Blank format
Invalid numerical answers
Web search errors
Gemini API errors
API quota errors

A fallback content mechanism is also included so the application remains usable during temporary AI API availability or quota issues.

📊 Example Use Case

A user selects:

Sport:
Cricket

Difficulty:
Medium

Content Type:
MCQ

The application then:

Searches for relevant cricket information.
Stores search results in ChromaDB.
Retrieves relevant knowledge.
Sends the retrieved context to Gemini.
Generates five questions.
Validates the response.
Displays the questions and sources.
🔮 Future Scope

Future improvements could include:

User authentication
More sports
Larger persistent sports knowledge base
Advanced embedding models
Better per-question source citation
Mixed content-type batch generation
Content export to PDF/CSV
User performance tracking
Analytics dashboard
Question difficulty evaluation
Admin dashboard
Improved vector retrieval
Cloud deployment