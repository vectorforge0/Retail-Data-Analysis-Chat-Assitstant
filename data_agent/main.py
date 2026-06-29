import os
import sys
import json
import secrets
import hashlib
import base64
import threading
import time
import re
import uuid
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv

# Load environment variables (optional overrides — setup_gcp() handles first-run config)
load_dotenv()

from agent.graph import build_graph, check_prompt_safety
from langchain_core.messages import ToolMessage, HumanMessage

# ── GCP Configuration ──────────────────────────────────────────────────────────
_GCLOUD_DIR  = "/root/.config/gcloud"
_ADC_FILE    = f"{_GCLOUD_DIR}/application_default_credentials.json"
_PROJECT_FILE = f"{_GCLOUD_DIR}/data_agent_project"

CLIENT_ID = "764086051850-6qr4p6gpi6hn506pt8ejuq83di341hur.apps.googleusercontent.com"
CLIENT_SECRET = "d-FL95Q19q7MQmFpd7hHD0Ty"
PORT = 8085
REDIRECT_URI = f"http://localhost:{PORT}/"

class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        if 'code' in params:
            self.server.auth_code = params['code'][0]
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(b"<html><body style='font-family:sans-serif; text-align:center; padding-top:50px;'><h1>Authentication Successful!</h1><p>You can close this tab and return to the terminal.</p></body></html>")
        else:
            self.send_response(400)
            self.wfile.write(b"Bad Request: Missing code parameter.")
            self.end_headers()

    def log_message(self, format, *args):
        pass

def run_local_server():
    server = HTTPServer(('0.0.0.0', PORT), OAuthCallbackHandler)
    server.auth_code = None
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    return server

def setup_gcp() -> bool:
    """First-run GCP setup: authenticate via pure Python OAuth and persist the project ID.
    
    Credentials and project are stored on the `gcloud_config` Docker named volume
    so this only runs once — subsequent starts skip straight to the chat prompt.
    """
    print("\n" + "-"*60)
    print(" GCP Setup")
    print("-"*60)

    # ── Step 1: Authentication ─────────────────────────────────────
    if os.path.exists(_ADC_FILE):
        print("✅ Google credentials already found — skipping login.")
    else:
        print("\nStep 1/2  Authentication")
        print("No Google credentials found. You need to log in once.")
        print("A local authentication receiver will start on port 8085.")
        print("Make sure port 8085 is not occupied on your host.\n")
        
        # 1. Generate PKCE verifier and challenge
        code_verifier = secrets.token_urlsafe(64)
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode('utf-8')).digest()
        ).decode('utf-8').replace('=', '').replace('+', '-').replace('/', '_')

        # 2. Build auth URL
        params = {
            'client_id': CLIENT_ID,
            'redirect_uri': REDIRECT_URI,
            'response_type': 'code',
            'scope': 'https://www.googleapis.com/auth/cloud-platform https://www.googleapis.com/auth/userinfo.email openid',
            'access_type': 'offline',
            'prompt': 'consent',
            'code_challenge': code_challenge,
            'code_challenge_method': 'S256'
        }
        auth_url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode(params)
        
        # Start local receiver
        server = None
        try:
            server = run_local_server()
            print("A local authentication receiver has started on port 8085.")
        except Exception as e:
            print(f"⚠️ Note: Could not start local receiver on port {PORT} ({e}).")
            print("You can still authenticate by manually pasting the authorization code below.")

        print("Please open this URL in your browser to sign in:")
        print(f"\n{auth_url}\n")
        
        auth_code = None
        try:
            if server:
                print("If the browser redirect fails (e.g., port is not exposed), copy the 'code' parameter")
                print("from the browser's address bar (e.g., code=4/0AdLIrY...) and paste it here.")
                user_code = input("\nEnter authorization code (or press Enter if redirect succeeded): ").strip()
                
                # Check user input first
                if user_code:
                    # Clean up code if they pasted the whole URL
                    if "code=" in user_code:
                        parsed = urllib.parse.urlparse(user_code)
                        queries = urllib.parse.parse_qs(parsed.query)
                        if "code" in queries:
                            auth_code = queries["code"][0]
                        else:
                            auth_code = user_code
                    else:
                        auth_code = user_code
                else:
                    auth_code = server.auth_code
                    if not auth_code:
                        print("❌ No code received. Please copy and paste the code from the browser's address bar.")
                        server.shutdown()
                        return False
                server.shutdown()
            else:
                auth_code = input("\nEnter the authorization code from the browser: ").strip()
                if not auth_code:
                    print("❌ Authorization code is required.")
                    return False
        except KeyboardInterrupt:
            print("\n❌ Login cancelled by user.")
            if server:
                server.shutdown()
            return False

        print("✅ Received authorization code. Exchanging for tokens...")

        # 3. Exchange code for tokens
        token_url = 'https://oauth2.googleapis.com/token'
        token_data = urllib.parse.urlencode({
            'client_id': CLIENT_ID,
            'client_secret': CLIENT_SECRET,
            'code': auth_code,
            'code_verifier': code_verifier,
            'grant_type': 'authorization_code',
            'redirect_uri': REDIRECT_URI
        }).encode('utf-8')
        
        req = urllib.request.Request(
            token_url,
            data=token_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        try:
            with urllib.request.urlopen(req) as response:
                res = json.loads(response.read().decode('utf-8'))
                
                # Construct ADC credentials JSON
                adc_data = {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "refresh_token": res.get("refresh_token"),
                    "type": "authorized_user"
                }
                
                os.makedirs(_GCLOUD_DIR, exist_ok=True)
                with open(_ADC_FILE, "w") as f:
                    json.dump(adc_data, f, indent=2)
                    
                print("✅ Successfully authenticated!")
        except Exception as e:
            print("\n❌ Failed to exchange code for tokens.")
            if hasattr(e, 'read'):
                print(e.read().decode('utf-8'))
            else:
                print(e)
            return False

    # Point the Google Cloud Python SDK at the ADC file explicitly
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _ADC_FILE

    # ── Step 2: Project ────────────────────────────────────────────
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip()

    if not project and os.path.exists(_PROJECT_FILE):
        with open(_PROJECT_FILE) as f:
            project = f.read().strip()

    if project:
        print(f"✅ GCP Project: {project}")
    else:
        print("\nStep 2/2  GCP Project")
        print("Which Google Cloud project should BigQuery queries bill to?")
        project = input("Enter your Project ID: ").strip()
        if not project:
            print("⚠️  No project set — BigQuery queries will fail.")
            return False
        os.makedirs(_GCLOUD_DIR, exist_ok=True)
        with open(_PROJECT_FILE, "w") as f:
            f.write(project)
        print(f"✅ Project '{project}' saved for future runs.")

    os.environ["GOOGLE_CLOUD_PROJECT"] = project
    print("-"*60 + "\n")
    return True

def extract_text(content):
    if isinstance(content, list):
        return "".join([block.get("text", "") if isinstance(block, dict) else str(block) for block in content])
    return str(content)

def sanitize_pii_text(text: str) -> str:
    if not text:
        return text
    # Email regex pattern
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    # Generic phone pattern (matches various international and domestic formats)
    phone_pattern = r'\b(?:\+?\d{1,3}[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}\b'
    
    text = re.sub(email_pattern, "[MASKED_EMAIL]", text)
    text = re.sub(phone_pattern, "[MASKED_PHONE]", text)
    return text

def fix_invalid_chat_history(agent_app, config):
    try:
        state = agent_app.get_state(config)
        messages = state.values.get("messages", [])
        if not messages:
            return
        
        # Build set of all tool_call_ids that have responses
        responded_ids = set()
        for msg in messages:
            if msg.type == "tool":
                responded_ids.add(msg.tool_call_id)
        
        # Find all tool calls that do not have responses
        unresponded_msgs = []
        for msg in messages:
            if msg.type == "ai" and hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    if tc["id"] not in responded_ids:
                        unresponded_msgs.append(ToolMessage(
                            tool_call_id=tc["id"],
                            content="Error: Interrupted before execution.",
                            name=tc["name"]
                        ))
        
        if unresponded_msgs:
            print("\n[Recovery] Detected unresponded tool calls in chat history. Repairing state...")
            agent_app.update_state(config, {"messages": unresponded_msgs})
            print("[Recovery] Chat history state repaired successfully!")
    except Exception as e:
        print(f"⚠️ Failed to inspect/repair chat history state: {e}")

def main():
    print("Initializing Data Analysis Chat Assistant...")

    if not setup_gcp():
        sys.exit(1)

    agent_app = build_graph()
    
    print("\n" + "="*50)
    print("Welcome to the Retail Data Analysis Chat Assistant!")
    print("Type 'exit' or 'quit' to close.")
    print("="*50 + "\n")
    
    session_id = str(uuid.uuid4())
    print(f"Session ID: {session_id}\n")
    config = {"configurable": {"thread_id": session_id}}
    
    while True:
        try:
            user_input = input("\nYou: ")
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            
            if not user_input.strip():
                continue
                
            # Proactively fix any invalid chat history from a previous interrupted run
            fix_invalid_chat_history(agent_app, config)
            
            print("\n[Guardrail] Checking prompt safety...")
            is_safe = check_prompt_safety(user_input)
            if not is_safe:
                print("[Guardrail Blocked] I'm sorry, I can only answer retail data analysis questions. Your prompt was flagged as potentially unsafe or off-topic.")
                continue
                
            print("Agent is thinking...\n")
            
            # Send only the user message (system prompt is set at graph level)
            stream_input = {"messages": [HumanMessage(content=user_input)]}
            
            while True:
                # Stream until the graph ends or hits an interruption
                for event in agent_app.stream(stream_input, config):
                    for value in event.values():
                        if "messages" in value:
                            for msg in value["messages"]:
                                if msg.type == "ai" and msg.content:
                                    print(f"Agent: {sanitize_pii_text(extract_text(msg.content))}")
                                elif msg.type == "tool":
                                    print(f"  [Tool Executed]: {msg.name}")
                
                stream_input = None # For subsequent resumes
                state = agent_app.get_state(config)
                
                # If there is no next node, the agent has finished responding
                if not state.next:
                    break
                    
                # If there IS a next node, we hit our interrupt_before=["tools"]
                last_message = state.values["messages"][-1]
                needs_approval = False
                
                if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                    for tc in last_message.tool_calls:
                        if tc["name"] in ["delete_reports", "clear_user_history"]:
                            needs_approval = True
                            break
                            
                if needs_approval:
                    print("\n" + "!"*50)
                    print("[HIGH-STAKES OVERSIGHT REQUIRED]")
                    for tc in last_message.tool_calls:
                        if tc["name"] in ["delete_reports", "clear_user_history"]:
                            print(f"Action: {tc['name']}")
                            print(f"Args: {tc['args']}")
                    print("!"*50)
                    
                    choice = input("\nDo you approve this action? (y/n): ").strip()
                    if choice.lower() != 'y':
                        print("Action denied. Cancelling...")
                        tool_msgs = []
                        for tc in last_message.tool_calls:
                            tool_msgs.append(ToolMessage(
                                tool_call_id=tc["id"], 
                                content="ERROR: User denied permission to execute this tool.", 
                                name=tc["name"]
                            ))
                        agent_app.update_state(config, {"messages": tool_msgs})
                    else:
                        print("Action approved. Resuming...")
                # The loop continues and automatically streams again, either with the approved tool call or the injected denied message.

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"\nAn unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
