# Codebase Research Agent - Senior Backend Task

## Features
- **Hybrid Cloud-Local Agent**: Powered by **Gemini (via gpt-oss:120b-cloud)** through the Ollama interface.
- **Active Memory**: The agent explicitly queries the database for past findings and sessions to avoid redundant analysis.
- **Advanced Toolset**: Includes code exploration (`grep`, `ls`, `cat`), automated file summarization, and manual finding persistence.
- **Full Traceability**: Logs every thought, tool action, and LLM response in **PostgreSQL**.
- **Security-First**: Implements path sanitization to prevent traversal attacks during codebase exploration.
- **REST API**: Built with Django REST Framework for seamless integration.

## Setup Instructions
1. **Prerequisites**: 
   - Docker (for PostgreSQL)
   - [Ollama](https://ollama.com/) (running with `llama3` model)
   - [uv](https://github.com/astral-sh/uv)

2. **Database**: 
   Start PostgreSQL using Docker:
   ```bash
   docker run --name codefusion-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=codefusion -p 5432:5432 -d postgres
   ```

3. **Environment**:
   Copy `.env.example` to `.env`. Ensure `DATABASE_URL` matches your Docker setup.

4. **Install & Run**:
   ```bash
   uv sync
   uv run python manage.py migrate
   uv run python manage.py seed_data
   uv run python manage.py runserver
   ```

## API Usage
- **Start Research**: `POST /api/sessions/`
  ```json
  {
    "repository_url": "https://github.com/tiangolo/fastapi",
    "question": "How does FastAPI handle dependencies?"
  }
  ```
- **List Repositories**: `GET /api/repositories/`
- **Retrieve Session Findings**: `GET /api/sessions/{id}/`
- **Django Admin**: Access at `/admin/` (after creating superuser) to view all detailed findings and tool logs.

## Development & Testing
- **Seed Data**: Run `python manage.py seed_data` to populate the DB with complex multi-step reasoning examples.
- **Security Scan**: The project is pre-scanned with Snyk for common vulnerabilities.

## Video Walkthrough
You can watch the technical demonstration of the agent here: [Project Walkthrough - Ayena Michel](https://drive.google.com/file/d/1b5yEEkxxsn3Hkn7lg1CJCI5j3S0L1MSz/view?usp=sharing)
