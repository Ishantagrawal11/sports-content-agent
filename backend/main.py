import os
import json
import random
import re

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from tavily import TavilyClient

from rag import (
    add_documents,
    build_rag_context,
    rag_status
)


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY is missing from .env")


# =========================================================
# CLIENTS
# =========================================================

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY
)

tavily_client = TavilyClient(
    api_key=TAVILY_API_KEY
)


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(
    title="Sports AI Content Agent",
    version="3.0.0"
)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://sports-content-agent.vercel.app",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# REQUEST SCHEMAS
# =========================================================

class GenerateRequest(BaseModel):
    sport: str = Field(min_length=2)
    difficulty: str = Field(min_length=2)
    content_type: str = Field(min_length=2)


class RegenerateRequest(BaseModel):
    sport: str = Field(min_length=2)
    difficulty: str = Field(min_length=2)
    content_type: str = Field(min_length=2)


class WebSearchRequest(BaseModel):
    query: str = Field(min_length=2)
    sport: str = Field(min_length=2)


# =========================================================
# CONTENT SCHEMA
# =========================================================

class Question(BaseModel):
    sport: str
    difficulty: str
    question: str
    answer: str

    options: list[str] | None = None

    explanation: str = ""

    # Guess the Number
    target_number: float | None = None
    tolerance: float | None = None


class Source(BaseModel):
    title: str
    url: str
    content: str = ""
    score: float = 0.0


class GenerateResponse(BaseModel):
    success: bool
    questions: list[Question]
    sources: list[Source] = []


# =========================================================
# JSON CLEANER
# =========================================================

def clean_json(text: str) -> str:

    text = text.strip()

    if text.startswith("```json"):
        text = text[7:]

    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    return text.strip()


# =========================================================
# WEB SEARCH
# =========================================================

def search_web(
    query: str,
    sport: str,
    max_results: int = 5
):

    search_query = (
        f"{sport} {query} "
        f"sports facts records statistics "
        f"players matches important events"
    )

    return tavily_client.search(
        query=search_query,
        search_depth="advanced",
        topic="general",
        max_results=max_results,
        include_answer=True
    )


# =========================================================
# SOURCE CONVERTER
# =========================================================

def get_sources(search_response):

    sources = []

    for result in search_response.get(
        "results",
        []
    ):

        sources.append(
            Source(
                title=result.get(
                    "title",
                    "Sports Source"
                ),
                url=result.get(
                    "url",
                    ""
                ),
                content=result.get(
                    "content",
                    ""
                ),
                score=result.get(
                    "score",
                    0.0
                )
            )
        )

    return sources


# =========================================================
# TYPE-SPECIFIC PROMPTS
# =========================================================

def get_type_instruction(content_type):

    if content_type == "MCQ":

        return """
CONTENT TYPE: MULTIPLE CHOICE QUESTION

Each item MUST contain:

- sport
- difficulty
- question
- exactly 4 options
- correct answer
- short explanation

The answer MUST exactly match one of the options.
"""

    if content_type == "True / False":

        return """
CONTENT TYPE: TRUE / FALSE

Each item MUST contain:

- sport
- difficulty
- question
- answer
- short explanation

The answer MUST be exactly:
"True"
or
"False".
"""

    if content_type == "This-or-That Poll":

        return """
CONTENT TYPE: THIS-OR-THAT POLL

This is an opinion/engagement format.

Each item MUST contain:

- sport
- difficulty
- question
- exactly 2 options
- answer = "N/A"
- short explanation stating that this is an opinion poll

There is NO correct factual answer.
Do not present either option as objectively correct.
"""

    if content_type == "Fill in the Blank":

        return """
CONTENT TYPE: FILL IN THE BLANK

Each item MUST contain:

- sport
- difficulty
- question
- answer
- short explanation

The question MUST contain:
"_____"

The blank must have one clearly correct answer.
"""

    if content_type == "Guess the Number":

        return """
CONTENT TYPE: GUESS THE NUMBER

Each item MUST contain:

- sport
- difficulty
- question
- answer
- target_number
- tolerance
- short explanation

target_number MUST be numeric.

tolerance MUST be numeric.

The question must ask the user to guess a numerical
sports fact.

Example:

{
  "question": "How many runs did a player score?",
  "answer": "100",
  "target_number": 100,
  "tolerance": 5
}
"""

    return """
Generate a standard sports question.

Each item must contain:

- sport
- difficulty
- question
- answer
- explanation
"""


# =========================================================
# FALLBACK QUESTIONS
# =========================================================

def fallback_questions(
    sport,
    difficulty,
    content_type,
    count=5
):

    fallback = []

    # -----------------------------------------------------
    # MCQ
    # -----------------------------------------------------

    if content_type == "MCQ":

        data = {
            "Cricket": [
                (
                    "How many players are there in a cricket "
                    "team on the field?",
                    ["9", "10", "11", "12"],
                    "11",
                    "A cricket team has 11 players on the field."
                ),
                (
                    "How many balls are normally bowled in "
                    "one over?",
                    ["4", "5", "6", "8"],
                    "6",
                    "A standard over consists of six legal deliveries."
                ),
                (
                    "How many runs are awarded for a boundary "
                    "hit along the ground?",
                    ["2", "3", "4", "6"],
                    "4",
                    "A ball reaching the boundary along the ground "
                    "normally scores four runs."
                ),
                (
                    "How many stumps are present at one end "
                    "of a cricket pitch?",
                    ["2", "3", "4", "5"],
                    "3",
                    "Each wicket consists of three stumps."
                ),
                (
                    "What is a score of zero by a batter commonly called?",
                    ["Duck", "Goose", "Blank", "Nil"],
                    "Duck",
                    "A batter dismissed without scoring is commonly "
                    "said to have made a duck."
                )
            ],

            "Football": [
                (
                    "How many players from one team are normally "
                    "on the field?",
                    ["9", "10", "11", "12"],
                    "11",
                    "A standard football team has 11 players on the field."
                ),
                (
                    "How long is regulation time in a football match?",
                    ["60 minutes", "75 minutes", "90 minutes", "120 minutes"],
                    "90 minutes",
                    "A standard match consists of two 45-minute halves."
                ),
                (
                    "Which card means a player is sent off?",
                    ["Blue", "Yellow", "Red", "Green"],
                    "Red",
                    "A red card results in the player's dismissal."
                ),
                (
                    "How many teams play against each other in a "
                    "football match?",
                    ["2", "3", "4", "5"],
                    "2",
                    "A football match is contested between two teams."
                ),
                (
                    "What is awarded for certain fouls inside "
                    "the penalty area?",
                    ["Corner", "Penalty kick", "Throw-in", "Goal kick"],
                    "Penalty kick",
                    "Certain fouls by the defending team inside "
                    "its penalty area result in a penalty kick."
                )
            ],

            "Tennis": [
                (
                    "How many players compete in a singles tennis match?",
                    ["1", "2", "3", "4"],
                    "2",
                    "Singles tennis is played between two players."
                ),
                (
                    "What score comes after 30 in a standard tennis game?",
                    ["35", "40", "45", "50"],
                    "40",
                    "The standard scoring sequence is love, 15, 30, 40."
                ),
                (
                    "What is a score of zero called in tennis?",
                    ["Love", "Nil", "Duck", "Blank"],
                    "Love",
                    "Zero is traditionally called love in tennis scoring."
                ),
                (
                    "How many Grand Slam tournaments are held each year?",
                    ["2", "3", "4", "5"],
                    "4",
                    "There are four Grand Slam tournaments each year."
                ),
                (
                    "Which surface is traditionally associated with Wimbledon?",
                    ["Clay", "Hard", "Grass", "Carpet"],
                    "Grass",
                    "Wimbledon is played on grass courts."
                )
            ],

            "Basketball": [
                (
                    "How many players from one team are on the basketball court?",
                    ["4", "5", "6", "7"],
                    "5",
                    "Five players from each team are on the court."
                ),
                (
                    "How many points is a free throw worth?",
                    ["1", "2", "3", "4"],
                    "1",
                    "A successful free throw is worth one point."
                ),
                (
                    "How many points is a successful three-point shot worth?",
                    ["1", "2", "3", "4"],
                    "3",
                    "A shot made from beyond the three-point line is worth three."
                ),
                (
                    "What is the main objective in basketball?",
                    ["Score goals", "Score runs", "Score baskets", "Score tries"],
                    "Score baskets",
                    "Teams attempt to score by putting the ball through the basket."
                ),
                (
                    "How many teams play against each other in a basketball game?",
                    ["2", "3", "4", "5"],
                    "2",
                    "A basketball game is contested between two teams."
                )
            ],

            "Badminton": [
                (
                    "How many points are normally needed to win a badminton game?",
                    ["15", "21", "25", "30"],
                    "21",
                    "A standard badminton game is normally played to 21 points."
                ),
                (
                    "What object is hit back and forth in badminton?",
                    ["Ball", "Shuttlecock", "Puck", "Disc"],
                    "Shuttlecock",
                    "Players hit a shuttlecock over the net."
                ),
                (
                    "How many players compete in a singles badminton match?",
                    ["1", "2", "3", "4"],
                    "2",
                    "Singles badminton is played between two players."
                ),
                (
                    "Which equipment is used to hit the shuttlecock?",
                    ["Bat", "Racket", "Stick", "Club"],
                    "Racket",
                    "Badminton players use rackets."
                ),
                (
                    "What separates the two sides of a badminton court?",
                    ["Goal", "Net", "Wall", "Line"],
                    "Net",
                    "A net separates the two sides of the court."
                )
            ]
        }

        items = data.get(
            sport,
            data["Cricket"]
        )

        random.shuffle(items)

        for item in items[:count]:

            fallback.append(
                Question(
                    sport=sport,
                    difficulty=difficulty,
                    question=item[0],
                    options=item[1],
                    answer=item[2],
                    explanation=item[3]
                )
            )

        return fallback

    # -----------------------------------------------------
    # TRUE / FALSE
    # -----------------------------------------------------

    if content_type == "True / False":

        statements = [
            (
                "A cricket team normally has 11 players on the field.",
                "True"
            ),
            (
                "A tennis singles match has four players on court.",
                "False"
            ),
            (
                "A basketball free throw is worth one point.",
                "True"
            ),
            (
                "Wimbledon is played on grass courts.",
                "True"
            ),
            (
                "A football match is normally played between two teams.",
                "True"
            )
        ]

        random.shuffle(statements)

        for question, answer in statements[:count]:

            fallback.append(
                Question(
                    sport=sport,
                    difficulty=difficulty,
                    question=question,
                    answer=answer,
                    explanation=(
                        "This statement is evaluated using "
                        "the standard rules of the sport."
                    )
                )
            )

        return fallback

    # -----------------------------------------------------
    # POLL
    # -----------------------------------------------------

    if content_type == "This-or-That Poll":

        polls = [
            (
                "Which do you prefer?",
                ["Test Cricket", "T20 Cricket"]
            ),
            (
                "Which style do you enjoy more?",
                ["Attacking", "Defensive"]
            ),
            (
                "Which is more exciting to watch?",
                ["Individual Sport", "Team Sport"]
            ),
            (
                "Which do you prefer?",
                ["Day Matches", "Night Matches"]
            ),
            (
                "Which format would you watch first?",
                ["Short Format", "Long Format"]
            )
        ]

        random.shuffle(polls)

        for question, options in polls[:count]:

            fallback.append(
                Question(
                    sport=sport,
                    difficulty=difficulty,
                    question=question,
                    options=options,
                    answer="N/A",
                    explanation=(
                        "This is an opinion-based poll and "
                        "has no single correct answer."
                    )
                )
            )

        return fallback

    # -----------------------------------------------------
    # FILL IN THE BLANK
    # -----------------------------------------------------

    if content_type == "Fill in the Blank":

        items = [
            (
                "A standard cricket over contains _____ legal balls.",
                "6"
            ),
            (
                "A tennis score of zero is called _____.",
                "Love"
            ),
            (
                "A football team normally has _____ players on the field.",
                "11"
            ),
            (
                "A basketball free throw is worth _____ point.",
                "1"
            ),
            (
                "Wimbledon is played on _____ courts.",
                "Grass"
            )
        ]

        random.shuffle(items)

        for question, answer in items[:count]:

            fallback.append(
                Question(
                    sport=sport,
                    difficulty=difficulty,
                    question=question,
                    answer=answer,
                    explanation=(
                        "The blank is completed using "
                        "the standard fact associated with the sport."
                    )
                )
            )

        return fallback

    # -----------------------------------------------------
    # GUESS NUMBER
    # -----------------------------------------------------

    if content_type == "Guess the Number":

        items = [
            (
                "How many players are there in a cricket team?",
                11,
                1
            ),
            (
                "How many players are on the court for one basketball team?",
                5,
                1
            ),
            (
                "How many players are normally on the field for one football team?",
                11,
                1
            ),
            (
                "How many points are normally needed to win a badminton game?",
                21,
                2
            ),
            (
                "How many Grand Slam tennis tournaments are held each year?",
                4,
                1
            )
        ]

        random.shuffle(items)

        for question, target, tolerance in items[:count]:

            fallback.append(
                Question(
                    sport=sport,
                    difficulty=difficulty,
                    question=question,
                    answer=str(target),
                    target_number=target,
                    tolerance=tolerance,
                    explanation=(
                        f"The target number is {target}; "
                        f"answers within ±{tolerance} are accepted."
                    )
                )
            )

        return fallback

    return fallback_questions(
        sport,
        difficulty,
        "MCQ",
        count
    )


# =========================================================
# VALIDATION
# =========================================================

def validate_question(
    question,
    request
):

    if question.sport != request.sport:
        question.sport = request.sport

    if question.difficulty != request.difficulty:
        question.difficulty = request.difficulty

    if not question.explanation:
        question.explanation = (
            "This answer is based on the retrieved sports information."
        )

    # -----------------------------------------------------
    # MCQ
    # -----------------------------------------------------

    if request.content_type == "MCQ":

        if not question.options:
            raise ValueError(
                "MCQ options are missing."
            )

        if len(question.options) != 4:
            raise ValueError(
                "MCQ must contain exactly 4 options."
            )

        if question.answer not in question.options:
            raise ValueError(
                "MCQ answer must match one of the options."
            )

    # -----------------------------------------------------
    # TRUE / FALSE
    # -----------------------------------------------------

    elif request.content_type == "True / False":

        if question.answer not in [
            "True",
            "False"
        ]:

            raise ValueError(
                "True/False answer must be True or False."
            )

    # -----------------------------------------------------
    # POLL
    # -----------------------------------------------------

    elif request.content_type == "This-or-That Poll":

        if not question.options:
            raise ValueError(
                "Poll options are missing."
            )

        if len(question.options) != 2:
            raise ValueError(
                "Poll must contain exactly 2 options."
            )

        question.answer = "N/A"

    # -----------------------------------------------------
    # FILL BLANK
    # -----------------------------------------------------

    elif request.content_type == "Fill in the Blank":

        if "_____" not in question.question:
            raise ValueError(
                "Fill in the Blank must contain _____."
            )

    # -----------------------------------------------------
    # GUESS NUMBER
    # -----------------------------------------------------

    elif request.content_type == "Guess the Number":

        if question.target_number is None:

            try:
                question.target_number = float(
                    question.answer
                )

            except Exception:
                raise ValueError(
                    "Guess Number target must be numeric."
                )

        if question.tolerance is None:

            question.tolerance = 5

        try:
            float(question.target_number)
            float(question.tolerance)

        except Exception:

            raise ValueError(
                "Guess Number target/tolerance must be numeric."
            )

    return question


# =========================================================
# ROOT
# =========================================================

@app.get("/")
def root():

    return {
        "message":
            "Sports AI Content Agent API is running",
        "version":
            "3.0.0"
    }


# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# =========================================================
# RAG STATUS
# =========================================================

@app.get("/rag-status")
def get_rag_status():

    return rag_status()


# =========================================================
# TEST GEMINI
# =========================================================

@app.get("/test-ai")
def test_ai():

    try:

        response = gemini_client.models.generate_content(
            model="gemini-3.6-flash",
            contents=(
                "Give me one interesting cricket fact "
                "in one sentence."
            )
        )

        return {
            "success": True,
            "response": response.text
        }

    except Exception as e:

        print(
            "TEST AI ERROR:",
            type(e).__name__,
            str(e)
        )

        return {
            "success": False,
            "error_type": type(e).__name__,
            "error": str(e)
        }


# =========================================================
# WEB SEARCH ENDPOINT
# =========================================================

@app.post("/web-search")
def web_search(
    request: WebSearchRequest
):

    try:

        search_response = search_web(
            request.query,
            request.sport
        )

        # Store retrieved web knowledge
        add_documents(
            search_response.get(
                "results",
                []
            )
        )

        sources = get_sources(
            search_response
        )

        return {
            "success": True,
            "query": request.query,
            "sport": request.sport,
            "answer": search_response.get(
                "answer",
                ""
            ),
            "sources": [
                source.model_dump()
                for source in sources
            ]
        }

    except Exception as e:

        print(
            "WEB SEARCH ERROR:",
            type(e).__name__,
            str(e)
        )

        return {
            "success": False,
            "query": request.query,
            "sport": request.sport,
            "answer": "",
            "sources": [],
            "error_type": type(e).__name__,
            "error": str(e)
        }


# =========================================================
# GENERATE CONTENT
# =========================================================

@app.post(
    "/generate",
    response_model=GenerateResponse
)
def generate_content(
    request: GenerateRequest
):

    print("\n========================================")
    print("GENERATE REQUEST")
    print("Sport:", request.sport)
    print("Difficulty:", request.difficulty)
    print("Content Type:", request.content_type)
    print("========================================")

    sources = []

    try:

        # =================================================
        # STEP 1 - WEB SEARCH
        # =================================================

        print("STEP 1: WEB SEARCH")

        search_response = search_web(
            (
                "latest facts records statistics "
                "players matches important events"
            ),
            request.sport
        )

        sources = get_sources(
            search_response
        )

        print(
            "Web sources:",
            len(sources)
        )

        # =================================================
        # STEP 2 - STORE IN CHROMADB
        # =================================================

        print(
            "STEP 2: ADDING DATA TO CHROMADB"
        )

        add_documents(
            search_response.get(
                "results",
                []
            )
        )

        # =================================================
        # STEP 3 - RAG RETRIEVAL
        # =================================================

        print(
            "STEP 3: RETRIEVING RAG CONTEXT"
        )

        rag_query = (
            f"{request.sport} "
            f"{request.difficulty} "
            f"{request.content_type} "
            f"facts records players matches statistics"
        )

        rag_context, rag_documents = (
            build_rag_context(
                rag_query,
                n_results=5
            )
        )

        print(
            "RAG documents:",
            len(rag_documents)
        )

        # =================================================
        # FALLBACK RAG CONTEXT
        # =================================================

        if not rag_context:

            for index, source in enumerate(
                sources,
                start=1
            ):

                rag_context += f"""
SOURCE {index}

TITLE:
{source.title}

URL:
{source.url}

CONTENT:
{source.content}

----------------------------------------
"""

        # =================================================
        # STEP 4 - CONTENT TYPE
        # =================================================

        type_instruction = get_type_instruction(
            request.content_type
        )

        # =================================================
        # STEP 5 - GEMINI PROMPT
        # =================================================

        prompt = f"""
You are an expert sports content creator
using Retrieval-Augmented Generation (RAG).

SPORT:
{request.sport}

DIFFICULTY:
{request.difficulty}

CONTENT TYPE:
{request.content_type}


RETRIEVED WEB + RAG KNOWLEDGE:
{rag_context}


{type_instruction}


GENERAL RULES:

1. Generate exactly 5 items.

2. Every factual claim must be supported by
   the retrieved knowledge whenever possible.

3. Do not invent players, records, statistics,
   matches or events.

4. Match the requested sport.

5. Match the requested difficulty.

6. Make every item different and engaging.

7. Do not repeat the same question.

8. Return ONLY valid JSON.

9. Do NOT use markdown.

10. Do NOT add text outside the JSON.

11. Every item MUST contain:
    - sport
    - difficulty
    - question
    - answer
    - explanation


MCQ FORMAT:

[
  {{
    "sport": "{request.sport}",
    "difficulty": "{request.difficulty}",
    "question": "Question",
    "options": [
      "Option A",
      "Option B",
      "Option C",
      "Option D"
    ],
    "answer": "Correct option",
    "explanation": "Short explanation"
  }}
]


TRUE/FALSE FORMAT:

[
  {{
    "sport": "{request.sport}",
    "difficulty": "{request.difficulty}",
    "question": "Statement",
    "answer": "True",
    "explanation": "Short explanation"
  }}
]


POLL FORMAT:

[
  {{
    "sport": "{request.sport}",
    "difficulty": "{request.difficulty}",
    "question": "Which do you prefer?",
    "options": [
      "Option A",
      "Option B"
    ],
    "answer": "N/A",
    "explanation": "Opinion-based poll; no correct answer."
  }}
]


FILL BLANK FORMAT:

[
  {{
    "sport": "{request.sport}",
    "difficulty": "{request.difficulty}",
    "question": "_____ is a famous sports fact.",
    "answer": "Correct answer",
    "explanation": "Short explanation"
  }}
]


GUESS NUMBER FORMAT:

[
  {{
    "sport": "{request.sport}",
    "difficulty": "{request.difficulty}",
    "question": "Guess the number...",
    "answer": "100",
    "target_number": 100,
    "tolerance": 5,
    "explanation": "Answers within ±5 are accepted."
  }}
]
"""

        # =================================================
        # STEP 6 - GEMINI
        # =================================================

        print(
            "STEP 4: CALLING GEMINI"
        )

        response = gemini_client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )

        if not response.text:

            raise ValueError(
                "Gemini returned an empty response."
            )

        # =================================================
        # STEP 7 - PARSE JSON
        # =================================================

        text = clean_json(
            response.text
        )

        raw_questions = json.loads(
            text
        )

        if not isinstance(
            raw_questions,
            list
        ):

            raise ValueError(
                "Gemini response is not a JSON list."
            )

        if len(raw_questions) != 5:

            raise ValueError(
                "Gemini did not generate exactly 5 items."
            )

        # =================================================
        # STEP 8 - VALIDATE
        # =================================================

        questions = []

        for item in raw_questions:

            question = Question.model_validate(
                item
            )

            question = validate_question(
                question,
                request
            )

            questions.append(
                question
            )

        print(
            "GENERATION SUCCESS"
        )

        return GenerateResponse(
            success=True,
            questions=questions,
            sources=sources
        )

    except Exception as e:

        print("\n========================================")
        print("GENERATION ERROR")
        print("ERROR TYPE:", type(e).__name__)
        print("ERROR:", str(e))
        print("USING FALLBACK")
        print("========================================\n")

        # Even if Gemini quota fails,
        # application remains usable.
        questions = fallback_questions(
            request.sport,
            request.difficulty,
            request.content_type,
            5
        )

        return GenerateResponse(
            success=True,
            questions=questions,
            sources=sources
        )


# =========================================================
# REGENERATE ONE QUESTION
# =========================================================

@app.post("/regenerate")
def regenerate_question(
    request: RegenerateRequest
):

    try:

        # =================================================
        # WEB SEARCH
        # =================================================

        search_response = search_web(
            "important facts records statistics",
            request.sport
        )

        sources = get_sources(
            search_response
        )

        # =================================================
        # CHROMADB
        # =================================================

        add_documents(
            search_response.get(
                "results",
                []
            )
        )

        # =================================================
        # RAG
        # =================================================

        rag_context, _ = build_rag_context(
            (
                f"{request.sport} "
                f"{request.difficulty} "
                f"{request.content_type}"
            ),
            n_results=5
        )

        # =================================================
        # PROMPT
        # =================================================

        type_instruction = get_type_instruction(
            request.content_type
        )

        prompt = f"""
Generate exactly ONE new sports content item.

SPORT:
{request.sport}

DIFFICULTY:
{request.difficulty}

CONTENT TYPE:
{request.content_type}


RETRIEVED RAG CONTEXT:

{rag_context}


{type_instruction}


IMPORTANT:

- Return exactly ONE JSON object.
- Return ONLY JSON.
- Do not use markdown.
- Do not invent factual information.
- Include sport.
- Include difficulty.
- Include explanation.
"""

        # =================================================
        # GEMINI
        # =================================================

        response = gemini_client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt
        )

        if not response.text:

            raise ValueError(
                "Gemini returned empty response."
            )

        text = clean_json(
            response.text
        )

        raw_question = json.loads(
            text
        )

        question = Question.model_validate(
            raw_question
        )

        question = validate_question(
            question,
            request
        )

        return {
            "success": True,
            "question": question.model_dump(),
            "sources": [
                source.model_dump()
                for source in sources
            ]
        }

    except Exception as e:

        print(
            "REGENERATE ERROR:",
            type(e).__name__,
            str(e)
        )

        fallback = fallback_questions(
            request.sport,
            request.difficulty,
            request.content_type,
            1
        )

        return {
            "success": True,
            "question": fallback[0].model_dump(),
            "sources": []
        }
