# Setup Guide

This guide details how to build and run the Retail Data Analysis Chat Assistant prototype. The assistant runs in a fully containerized Docker environment with a local LLM runtime (Ollama) and connects to Google Cloud BigQuery.

---

## Containerized Docker Environment (Recommended)

This method runs both the local LLM runtime (Ollama) and the agent inside Docker containers, keeping your host system clean.

### 1. Prerequisites
- **Docker & Docker Compose** installed and running on your host.

### 2. Pull the LLM Model
First, ensure the Ollama service is running and download the model:
```bash
# Start the services (ollama and agent) in the background
docker compose up -d

# Pull the llama3.1 model into Ollama (only needed once)
docker compose exec ollama ollama pull llama3.1
```

### 3. Run and Authenticate the Agent
Run the agent container interactively:
```bash
docker compose run --rm agent
```

On the first run, the agent will guide you through the GCP setup:
1. **Google Sign-In URL:** It will print a Google authentication URL. Click/Open it in your host browser.
2. **Log In:** Authenticate using your Google Cloud account.
3. **Redirection & Fallback:**
   - **Automatic Redirect:** If you run the container using `docker compose run --service-ports --rm agent`, the browser will automatically redirect and complete the login.
   - **Manual Copy-Paste Fallback:** If the browser page fails to connect (e.g., `refused to connect`), simply **copy the entire URL** of that page from your browser's address bar, **paste it into the terminal prompt**, and press **Enter**.
4. **Project ID:** Enter your GCP Project ID when prompted.

Credentials and project settings are stored in a named Docker volume (`data-agent-gcloud-config`), so subsequent runs will skip the setup and go straight to the chat loop.

---

## Example Run

Here is an example interaction showing the startup process, credentials exchange, and the guardrail/tool execution flow:

### 1. First-Run Setup & Authentication
```text
Initializing Data Analysis Chat Assistant...
------------------------------------------------------------
                     GCP Setup                              
------------------------------------------------------------

Step 1/2: Authentication
No Google credentials found. You need to log in once.
A local authentication receiver will start on port 8085.
Make sure port 8085 is not occupied on your host.

Please open this URL in your browser to sign in:

https://accounts.google.com/o/oauth2/v2/auth?client_id=764086051850...

If the browser redirect fails (e.g., port is not exposed), copy the 'code' parameter
from the browser's address bar (e.g., code=4/0AdLIrY...) and paste it here.

Enter authorization code (or press Enter if redirect succeeded): http://localhost:8085/?code=4/0AdLIrY4...
✅ Received authorization code. Exchanging for tokens...
✅ Successfully authenticated!

Step 2/2: GCP Project
Which Google Cloud project should BigQuery queries bill to?
Enter your Project ID: my-retail-gcp-project
✅ Project 'my-retail-gcp-project' saved for future runs.
------------------------------------------------------------

==================================================
Welcome to the Retail Data Analysis Chat Assistant!
Type 'exit' or 'quit' to close.
==================================================
```

### 2. Live Chat Interaction & PII Redaction
```text
You: What is the total sales revenue by month?

[Guardrail] Checking prompt safety...
Agent is thinking...

  [Tool Executed]: search_golden_records
  [Tool Executed]: execute_bigquery
Agent: Here is the total sales revenue by month (excluding cancelled or returned orders):

| month   | total_revenue   |
|:--------|:----------------|
| 2024-01 | 185420.50       |
| 2024-02 | 192800.12       |
| 2024-03 | 215430.75       |
```

### 3. Human-in-the-Loop Interrupt (High-Stakes Oversight)
```text
You: Please clear my user history.

[Guardrail] Checking prompt safety...
Agent is thinking...

!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
[HIGH-STAKES OVERSIGHT REQUIRED]
Action: clear_user_history
Args: {}
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

Do you approve this action? (y/n): y
Action approved. Resuming...
  [Tool Executed]: clear_user_history
Agent: I have successfully cleared your conversation and query history from the database.
```
