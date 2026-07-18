NorthStarOS

Video Demo: https://www.youtube.com/watch?v=rWAGwmli2TQ

Description:

NorthStarOS is a multi-user Flask web application that turns an unstructured weekly brain dump into a clear, ordered execution plan. I built it to address analysis paralysis: when tasks, habits, projects, goals, decisions, and ideas are all competing for attention, choosing what to do first can become harder than doing the work. NorthStarOS gives the user one place to unload those concerns and converts them into concrete next actions.

After registering or logging in, a user enters everything on their mind into a single text area. The input does not need special formatting or organization. NorthStarOS sends the text to the GLM-5.2 model through NVIDIA's API and requests a structured JSON response. The response separates the dump into individual concerns, classifies each one as a task, habit, project, goal, decision, or idea, and distinguishes one-time work from recurring routines. Every actionable item receives a next action that can be started in less than fifteen minutes, a suggested time, a short explanation, and estimates for impact, urgency, and effort.

The generated plan contains a short weekly summary, three starting priorities, an ordered list of one-time tasks, a separate recurring section, and a someday/maybe section for ideas that are not currently actionable. Users can mark one-time items as done or drop them. When creating a later plan, they can choose whether to include unfinished one-time items from their most recent dump. Completed plans remain available on the History page. All dumps, items, and plans belong to a specific user account, and route and database checks prevent one user from opening another user's plan.

How prioritization works

The language model interprets the user's natural-language input and estimates impact, urgency, and effort on a scale from one to five. It does not determine the final order. `engine/pipeline.py` calculates a score in Python using this formula:

```text
priority = (impact × 2) + (urgency × 1.5) − (effort × 0.5)
```

The pipeline sorts actionable items by that score from highest to lowest. This hybrid approach uses the model for the part that requires language understanding while keeping the final ranking explicit and repeatable. Items with no concrete next action are retained in the someday/maybe section instead of being discarded. Recurring activities are also kept outside the numbered one-time list because a habit is maintained repeatedly rather than completed once.

The application makes one model request per submitted dump. The prompt asks for all concerns at once and requires a specific JSON structure. If the response contains Markdown fences or surrounding prose, the JSON extraction function locates and parses the first complete object. If parsing fails, the client makes one retry with an instruction to return only valid JSON. While the request is running, the form disables its submit button and displays a loading indicator so that the user does not accidentally create duplicate requests.

Authentication and data storage

Passwords are never saved as plain text. Werkzeug hashes a password during registration and verifies the stored hash during login. Flask's signed session cookie stores the authenticated user's ID and username, and a `login_required` decorator protects the application pages. Queries that retrieve plans or individual items include the current user's ID, providing an ownership check before private data is shown or changed.

NorthStarOS uses SQLite so it can run locally without a separate database server. The database has four related tables: `users` stores account information, `dumps` stores each user's original text, `items` stores the extracted concerns and their scores and status, and `plans` stores the full structured plan as JSON. Keeping both normalized item rows and the rendered plan JSON makes status changes easy while preserving the exact structure of each historical plan.

Project files

- `app.py` creates and configures the Flask application. It defines registration, login, logout, dashboard, brain-dump, plan, item-status, and history routes. It also validates form input, manages sessions, calls the prioritization pipeline, and enforces plan and item ownership.
- `db.py` contains the SQLite helper functions. It creates connections, initializes the schema, saves users, dumps, items, and plans, and performs user-scoped retrieval and status updates.
- `schema.sql` defines the `users`, `dumps`, `items`, and `plans` tables, including their foreign-key relationships and default values.
- `requirements.txt` lists the external Python packages needed to run the project: Flask, the OpenAI-compatible client library, and python-dotenv.
- `.env.example` documents the required `NVIDIA_API_KEY` and `SECRET_KEY` environment variables without containing real credentials.
- `.gitignore` excludes secrets, the local SQLite database, Python bytecode, and virtual environments from version control and submission.
- `engine/__init__.py` marks the `engine` directory as a Python package.
- `engine/llm.py` implements the GLM-5.2 API client. It loads configuration, validates the API key, makes the model request, extracts JSON defensively, retries malformed responses once, and raises a readable application error when the integration fails.
- `engine/prompts.py` contains the system message and plan prompt. Keeping prompt text separate from request and ranking code makes the requested output format easier to inspect and adjust.
- `engine/pipeline.py` coordinates the model call, validates and normalizes returned values, calculates deterministic priority scores, separates one-time, recurring, and someday items, and assembles the final plan. It also includes a sample dump for command-line testing.
- `templates/layout.html` provides the shared HTML document, Bootstrap stylesheet, navigation bar, and content block used by every page.
- `templates/register.html` and `templates/login.html` provide the account forms and display validation errors.
- `templates/index.html` is the dashboard. It shows either the onboarding call to action or the newest plan's summary and next unfinished action.
- `templates/dump.html` contains the brain-dump form, optional carryover list, loading indicator, and small script that prevents duplicate submissions.
- `templates/plan.html` renders the complete ordered plan and the controls for marking one-time items done or dropped.
- `templates/history.html` lists earlier plans and links each entry to its full plan page.
- `static/style.css` adds the small set of custom styles used in addition to Bootstrap.

Runtime-generated files such as `.env`, `priority.db`, and `__pycache__` are intentionally not project source files and are excluded by `.gitignore`.

Design decisions

I chose a deterministic ranking formula instead of asking the model to directly decide the final order. Model judgments can vary between requests, whereas a visible formula is understandable, tunable, and easier to debug. The weights make impact most important, urgency next, and effort a smaller cost. The model still supplies the estimates because it can interpret context from unstructured writing.

I chose one comprehensive model call instead of a chain of separate extraction, scoring, and sequencing calls. A single call reduces network delay and keeps every concern in the same context. The pipeline then performs the reliable transformations—range validation, score calculation, sorting, and grouping—in ordinary Python.

I made carryover optional rather than automatic. A user might submit a new dump for an unrelated situation, so silently mixing old tasks into it could create a confusing plan. The form displays unfinished items and lets the user decide whether they belong in the new request. I also store the original dump unchanged so the user can preserve what they actually wrote even though the application later creates more structured records.

Setup and use

Python 3 is required. From the project directory, create and activate a virtual environment if desired, then run:

```powershell
pip install -r requirements.txt
copy .env.example .env
flask run
```

Edit `.env` before starting the application. Set `NVIDIA_API_KEY` to a key obtained from [NVIDIA's GLM-5.2 page](https://build.nvidia.com/z-ai/glm-5.2), and replace `SECRET_KEY` with a long random value used to sign session cookies. Then open `http://127.0.0.1:5000`, register an account, enter a brain dump, and wait for the plan to be created.

AI assistance disclosure

I used Claude Code only to assist with implementing the GLM-5.2 model API integration in `engine/llm.py`. All other project design and implementation were completed by me, using claude here and there for some explnations of course.
