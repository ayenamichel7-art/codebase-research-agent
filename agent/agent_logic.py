import os
import subprocess
import json
import requests
from django.conf import settings
from .models import ResearchSession, AgentFinding

class CodebaseAgent:
    def __init__(self, session_id):
        self.session = ResearchSession.objects.get(id=session_id)
        self.repo_url = self.session.repository.url
        self.local_path = self.setup_repo()
        self.ollama_url = f"{settings.OLLAMA_BASE_URL}/api/chat"
        self.model = "gpt-oss:120b-cloud"

    def setup_repo(self):
        """Clones the repo if not already present."""
        repo_name = self.repo_url.split('/')[-1].replace('.git', '')
        base_repos_dir = os.path.join(settings.BASE_DIR, 'repos')
        if not os.path.exists(base_repos_dir):
            os.makedirs(base_repos_dir)
        
        local_path = os.path.join(base_repos_dir, repo_name)
        if not os.path.exists(local_path):
            subprocess.run(['git', 'clone', '--depth', '1', self.repo_url, local_path], check=True)
        
        return local_path

    def _sanitize_path(self, path):
        """Ensures the path is within the local repository directory."""
        # Handle potentially malicious paths like '../../etc/passwd'
        normalized_path = os.path.normpath(os.path.join(self.local_path, path))
        if not normalized_path.startswith(os.path.abspath(self.local_path)):
            raise ValueError("Access denied: Path is outside of the repository.")
        return normalized_path

    # Tools
    def list_files(self, path="."):
        try:
            full_path = self._sanitize_path(path)
            items = os.listdir(full_path)
            return "\n".join(items)
        except Exception as e:
            return str(e)

    def read_file(self, path):
        try:
            full_path = self._sanitize_path(path)
            with open(full_path, 'r') as f:
                return f.read()
        except Exception as e:
            return str(e)

    def search_code(self, query):
        try:
            result = subprocess.run(
                ['grep', '-rn', query, self.local_path],
                capture_output=True, text=True, timeout=10
            )
            # Limit output length
            output = result.stdout[:5000]
            return output if output else "No matches found."
        except Exception as e:
            return str(e)

    def get_file_summary(self, path):
        """Uses the LLM to create a summary of the file to save context tokens."""
        content = self.read_file(path)
        if len(content) > 10000:
            content = content[:10000] + "... [truncated]"
        
        summary_prompt = f"Summarize the following code file concisely, focusing on its main purpose and key exported functions/classes:\n\n{content}"
        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": summary_prompt}],
                    "stream": False
                },
                timeout=30
            )
            return response.json()['message']['content']
        except Exception as e:
            return f"Error summarizing file: {str(e)}"

    def save_finding(self, file_path, note):
        """Saves an explicit finding from the agent."""
        finding = AgentFinding.objects.create(
            session=self.session,
            thought=f"Manual finding for {file_path}",
            tool_name="save_finding",
            tool_input={"file_path": file_path, "note": note},
            tool_output=note
        )
        return f"Finding saved successfully (ID: {finding.id})"

    def get_previous_findings(self, repo_url):
        """Retrieves findings from other sessions of the same repo."""
        findings = AgentFinding.objects.filter(
            session__repository__url=repo_url
        ).exclude(session=self.session).order_by('-created_at')[:10]
        
        if not findings:
            return "No previous findings found for this repository."
        
        result = "Recent findings from previous sessions:\n"
        for f in findings:
            result += f"- [{f.created_at.date()}] Tool: {f.tool_name} | Output: {f.tool_output[:200]}...\n"
        return result

    def list_past_sessions(self, repo_url):
        """Lists metadata of previous sessions."""
        sessions = ResearchSession.objects.filter(
            repository__url=repo_url
        ).exclude(id=self.session.id).order_by('-created_at')
        
        if not sessions:
            return "No past sessions found."
        
        result = "Past research sessions:\n"
        for s in sessions:
            result += f"- Session ID: {s.id} | Question: {s.question} | Status: {s.status}\n"
        return result

    def run(self):
        """Main loop for the agent using Ollama."""
        self.session.status = 'running'
        self.session.save()

        system_prompt = """You are a Codebase Research Agent. Your goal is to answer technical questions about a repository.
You have access to the following tools:

### Code Exploration Tools:
1. list_files(path): Lists files in a directory.
2. read_file(path): Reads a file's content.
3. search_code(query): Searches for a string in the codebase using grep.
4. get_file_summary(path): Returns a concise summary of a file's purpose and key functions.

### Database Interaction Tools:
5. save_finding(file_path, note): Saves a specific observation about a file to the database.
6. get_previous_findings(repo_url): Retrieves findings from previous research sessions for this repository.
7. list_past_sessions(repo_url): Lists previous research sessions conducted on this repository.

To use a tool, you MUST output a JSON object in the following format:
{"thought": "Your reasoning here", "tool": "tool_name", "parameters": {"param_name": "value"}}

If you have found the final answer, output:
{"thought": "I have enough info", "answer": "Your detailed technical answer here"}

Always respond with ONLY the JSON object. 
RECOMMENDATION: Start by checking 'list_past_sessions' and 'get_previous_findings' to see if the work has already been done!"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": self.session.question}
        ]
        
        for _ in range(10): # Limit to 10 steps
            try:
                response = requests.post(
                    self.ollama_url,
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "format": "json"
                    },
                    timeout=60
                )
                response.raise_for_status()
                data = response.json()
                content_str = data['message']['content']
                
                # Parse the JSON response from the model
                try:
                    res_json = json.loads(content_str)
                except json.JSONDecodeError:
                    # Fallback if model didn't return perfect JSON
                    messages.append({"role": "assistant", "content": content_str})
                    messages.append({"role": "user", "content": "Invalid JSON format. Please use the specified JSON format."})
                    continue

                thought = res_json.get("thought", "")
                
                # Check if we have an answer
                if "answer" in res_json:
                    self.session.answer = res_json["answer"]
                    self.session.status = 'completed'
                    self.session.save()
                    break

                # Handle tool use
                tool_name = res_json.get("tool")
                params = res_json.get("parameters", {})
                
                if tool_name == "list_files":
                    result = self.list_files(params.get("path", "."))
                elif tool_name == "read_file":
                    result = self.read_file(params.get("path"))
                elif tool_name == "search_code":
                    result = self.search_code(params.get("query"))
                elif tool_name == "get_file_summary":
                    result = self.get_file_summary(params.get("path"))
                elif tool_name == "save_finding":
                    result = self.save_finding(params.get("file_path"), params.get("note"))
                elif tool_name == "get_previous_findings":
                    result = self.get_previous_findings(params.get("repo_url"))
                elif tool_name == "list_past_sessions":
                    result = self.list_past_sessions(params.get("repo_url"))
                else:
                    result = f"Error: Tool '{tool_name}' not found."

                # Save finding
                AgentFinding.objects.create(
                    session=self.session,
                    thought=thought,
                    tool_name=tool_name,
                    tool_input=params,
                    tool_output=result
                )

                # Update messages for next iteration
                messages.append({"role": "assistant", "content": content_str})
                messages.append({
                    "role": "user",
                    "content": f"Tool result: {result}"
                })

            except Exception as e:
                self.session.status = 'failed'
                self.session.answer = f"Error during agent execution: {str(e)}"
                self.session.save()
                break
        else:
            self.session.status = 'failed'
            self.session.answer = "Agent exceeded maximum steps without finding an answer."
            self.session.save()
