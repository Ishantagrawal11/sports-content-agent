import { useState } from "react";
import "./App.css";

const API_URL = "https://sports-content-agent.onrender.com";

function App() {
  const [sport, setSport] = useState("Cricket");
  const [difficulty, setDifficulty] = useState("Medium");
  const [contentType, setContentType] = useState("MCQ");

  const [questions, setQuestions] = useState([]);
  const [sources, setSources] = useState([]);

  const [loading, setLoading] = useState(false);
  const [regenerating, setRegenerating] = useState(null);
  const [error, setError] = useState("");

  // =====================================================
  // GENERATE 5 QUESTIONS
  // =====================================================

  const generateQuestions = async () => {
    setLoading(true);
    setError("");
    setQuestions([]);
    setSources([]);

    try {
      const response = await fetch(`${API_URL}/generate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          sport,
          difficulty,
          content_type: contentType,
        }),
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(
          data.error || "Failed to generate questions."
        );
      }

      setQuestions(data.questions || []);
      setSources(data.sources || []);
    } catch (err) {
      console.error(err);

      setError(
        err.message ||
          "Something went wrong while generating content."
      );
    } finally {
      setLoading(false);
    }
  };

  // =====================================================
  // REGENERATE ONE QUESTION
  // =====================================================

  const regenerateQuestion = async (index) => {
    setRegenerating(index);
    setError("");

    try {
      const response = await fetch(`${API_URL}/regenerate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          sport,
          difficulty,
          content_type: contentType,
        }),
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(
          data.error || "Failed to regenerate question."
        );
      }

      const newQuestion = data.question;

      setQuestions((currentQuestions) =>
        currentQuestions.map((question, questionIndex) =>
          questionIndex === index
            ? newQuestion
            : question
        )
      );

      if (data.sources && data.sources.length > 0) {
        setSources(data.sources);
      }
    } catch (err) {
      console.error(err);

      setError(
        err.message ||
          "Something went wrong while regenerating."
      );
    } finally {
      setRegenerating(null);
    }
  };

  // =====================================================
  // RENDER OPTIONS
  // =====================================================

  const renderOptions = (question) => {
    if (
      !question.options ||
      question.options.length === 0
    ) {
      return null;
    }

    return (
      <div className="options">
        {question.options.map((option, index) => (
          <div
            className="option"
            key={`${option}-${index}`}
          >
            <span className="option-letter">
              {String.fromCharCode(65 + index)}
            </span>

            <span>{option}</span>
          </div>
        ))}
      </div>
    );
  };

  // =====================================================
  // MAIN UI
  // =====================================================

  return (
    <div className="app">

      {/* =================================================
          HEADER
      ================================================= */}

      <header className="hero">
        <div className="hero-badge">
          ✦ AI POWERED SPORTS CONTENT
        </div>

        <h1>
          Sports AI Content Agent
        </h1>

        <p>
          Generate engaging sports content using
          AI and real-time web research.
        </p>

        <div className="hero-line"></div>
      </header>

      {/* =================================================
          MAIN
      ================================================= */}

      <main className="dashboard">

        {/* =================================================
            GENERATE CARD
        ================================================= */}

        <section className="card generate-card">

          <div className="section-title">
            <span className="section-icon">
              ⚡
            </span>

            <div>
              <h2>Generate Content</h2>

              <p>
                Customize your AI-generated sports content
              </p>
            </div>
          </div>

          {/* SPORT */}

          <div className="field">
            <label>Sport</label>

            <select
              value={sport}
              onChange={(e) =>
                setSport(e.target.value)
              }
            >
              <option>Cricket</option>
              <option>Football</option>
              <option>Tennis</option>
              <option>Badminton</option>
              <option>Basketball</option>
            </select>
          </div>

          {/* DIFFICULTY */}

          <div className="field">
            <label>Difficulty</label>

            <select
              value={difficulty}
              onChange={(e) =>
                setDifficulty(e.target.value)
              }
            >
              <option>Easy</option>
              <option>Medium</option>
              <option>Hard</option>
            </select>
          </div>

          {/* CONTENT TYPE */}

          <div className="field">
            <label>Content Type</label>

            <select
              value={contentType}
              onChange={(e) =>
                setContentType(e.target.value)
              }
            >
              <option>MCQ</option>
              <option>True / False</option>
              <option>This-or-That Poll</option>
              <option>Fill in the Blank</option>
              <option>Guess the Number</option>
            </select>
          </div>

          {/* GENERATE BUTTON */}

          <button
            className="generate-button"
            onClick={generateQuestions}
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="spinner"></span>
                Searching Web & Generating...
              </>
            ) : (
              <>
                ✨ Generate 5 Questions
              </>
            )}
          </button>

          {/* LOADING */}

          {loading && (
            <div className="loading-box">
              <div className="loading-line"></div>

              <p>
                Searching latest sports information
                and creating questions with AI...
              </p>
            </div>
          )}

          {/* ERROR */}

          {error && (
            <div className="error-box">
              <span>⚠️</span>

              <div>
                <strong>Something went wrong</strong>
                <p>{error}</p>
              </div>
            </div>
          )}
        </section>

        {/* =================================================
            GENERATED CONTENT
        ================================================= */}

        <section className="card output">

          <div className="section-title">
            <span className="section-icon">
              ✦
            </span>

            <div>
              <h2>Generated Content</h2>

              <p>
                AI-generated {sport} content
              </p>
            </div>
          </div>

          {/* EMPTY STATE */}

          {!loading &&
            questions.length === 0 &&
            !error && (
              <div className="empty-state">
                <div className="empty-icon">
                  🏆
                </div>

                <h3>
                  Ready to generate?
                </h3>

                <p>
                  Select your preferences above and
                  generate 5 sports questions.
                </p>
              </div>
            )}

          {/* QUESTIONS */}

          {questions.length > 0 && (
            <div className="questions">

              {questions.map((item, index) => (
                <article
                  className="question-card"
                  key={index}
                >

                  {/* QUESTION HEADER */}

                  <div className="question-header">

                    <div className="question-number">
                      {index + 1}
                    </div>

                    <div className="question-label">
                      QUESTION {index + 1}
                    </div>

                  </div>

                  {/* QUESTION */}

                  <h3 className="question-text">
                    {item.question}
                  </h3>

                  {/* OPTIONS */}

                  {renderOptions(item)}

                  {/* ANSWER */}

                  <div className="answer-box">

                    <div className="answer-icon">
                      ✓
                    </div>

                    <div>
                      <span className="answer-label">
                        ANSWER
                      </span>

                      <strong>
                        {item.answer}
                      </strong>
                    </div>

                  </div>

                  {/* REGENERATE */}

                  <button
                    className="regenerate-button"
                    onClick={() =>
                      regenerateQuestion(index)
                    }
                    disabled={
                      regenerating === index
                    }
                  >
                    {regenerating === index ? (
                      <>
                        <span className="small-spinner"></span>
                        Regenerating...
                      </>
                    ) : (
                      <>
                        ↻ Regenerate Question
                      </>
                    )}
                  </button>

                </article>
              ))}

            </div>
          )}

          {/* =================================================
              SOURCES
          ================================================= */}

          {sources.length > 0 && (
            <div className="sources-section">

              <div className="sources-header">

                <div className="sources-icon">
                  🌐
                </div>

                <div>
                  <h2>
                    Sources Used
                  </h2>

                  <p>
                    Web research used by AI to
                    generate these questions
                  </p>
                </div>

              </div>

              <div className="sources-grid">

                {sources.map((source, index) => (
                  <a
                    className="source-card"
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    key={`${source.url}-${index}`}
                  >

                    <div className="source-top">

                      <span className="source-number">
                        {index + 1}
                      </span>

                      <span className="source-arrow">
                        ↗
                      </span>

                    </div>

                    <h3>
                      {source.title ||
                        "Web Source"}
                    </h3>

                    <p>
                      {source.url}
                    </p>

                  </a>
                ))}

              </div>

            </div>
          )}

        </section>

      </main>

      {/* =================================================
          FOOTER
      ================================================= */}

      <footer>
        <p>
          Powered by AI • Web Search • Sports Content Agent
        </p>
      </footer>

    </div>
  );
}

export default App;