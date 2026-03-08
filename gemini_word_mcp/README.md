# LangChain + Gemini + Word MCP Integration

This project demonstrates how to use **LangChain** as the agent framework, **Google Gemini** as the LLM, and the **Word MCP Server** for document manipulation.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Google Gemini  │◄───►│   LangChain     │◄───►│  Word MCP       │
│      (LLM)      │     │   (Agent)       │     │  Server         │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │                        │
                              │                        │
                              ▼                        ▼
                        Natural Language         Word Documents
                           Input                  (.docx files)
```

## Prerequisites

1. **Python 3.10+** installed
2. **Google Gemini API Key** - Get one from [Google AI Studio](https://ai.google.dev/gemini-api/docs/api-key)
3. **Word MCP Server** - Already available in `../Office-Word-MCP-Server/`

## Setup Instructions

### Step 1: Create and Activate Virtual Environment

```powershell
# Navigate to this folder
cd gemini_word_mcp

# Create virtual environment
python -m venv .venv

# Activate it (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Or for Command Prompt
.\.venv\Scripts\activate.bat
```

### Step 2: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 3: Set Up Your Gemini API Key

**Option A: Environment Variable (Recommended)**
```powershell
# Windows PowerShell - permanent
setx GOOGLE_API_KEY "your_api_key_here"

# Or for current session only
$env:GOOGLE_API_KEY = "your_api_key_here"
```

**Option B: Create a .env file**
```powershell
# Copy the example file
copy .env.example .env

# Edit .env and add your API key
notepad .env
```

### Step 4: Verify Word MCP Server Works

Before running the agent, verify the Word MCP server is working:

```powershell
# Go to the Word MCP server folder
cd ..\Office-Word-MCP-Server

# Install its dependencies (if not already done)
pip install -r requirements.txt

# Test it starts without errors (press Ctrl+C to stop)
python word_mcp_server.py
```

## Running the Agent

### Demo Mode (Creates a sample document)

```powershell
# Make sure you're in the gemini_word_mcp folder with venv activated
python agent.py
```

This will:
1. Initialize the Gemini model
2. Connect to the Word MCP server
3. Load all available Word document tools
4. Create a demo document in your Documents folder

### Interactive Mode

```powershell
python agent.py --interactive
```

This starts an interactive session where you can type commands like:
- "Create a document called meeting_notes.docx"
- "Add a heading 'Project Status' to my document"
- "Insert a table with project milestones"
- "List all documents in C:\Users\YourName\Documents"

## How It Works

### 1. LangChain MCP Adapters

The `langchain-mcp-adapters` package provides a bridge between LangChain and MCP servers:

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient({
    "word": {
        "command": "python",
        "args": ["path/to/word_mcp_server.py"],
        "transport": "stdio",
    }
})

# Load MCP tools as LangChain tools
tools = await client.get_tools()
```

### 2. Gemini as the LLM

```python
from langchain_google_genai import ChatGoogleGenerativeAI

model = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    temperature=0,
)

# Bind MCP tools to the model
model_with_tools = model.bind_tools(tools)
```

### 3. LangGraph Agent

```python
from langgraph.graph import StateGraph, MessagesState, START
from langgraph.prebuilt import ToolNode, tools_condition

builder = StateGraph(MessagesState)
builder.add_node("call_model", call_model)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "call_model")
builder.add_conditional_edges("call_model", tools_condition)
builder.add_edge("tools", "call_model")

graph = builder.compile()

# Run the agent
result = await graph.ainvoke({"messages": [("user", "Create a document...")]})
```

## Available Word MCP Tools

The Word MCP server provides many tools including:

| Tool | Description |
|------|-------------|
| `create_document` | Create a new Word document |
| `add_heading` | Add a heading with specified level |
| `add_paragraph` | Add a paragraph with text |
| `add_table` | Insert a table with data |
| `add_image` | Insert an image |
| `format_text` | Format specific text (bold, italic, etc.) |
| `search_replace` | Find and replace text |
| `get_document_info` | Get document properties |
| `list_documents` | List documents in a folder |
| `copy_document` | Copy a document |
| `merge_documents` | Merge multiple documents |
| `convert_to_pdf` | Convert to PDF format |
| ... | And many more! |

## Troubleshooting

### "GOOGLE_API_KEY not found"
- Make sure you've set the environment variable correctly
- Try restarting your terminal after using `setx`
- Check if `.env` file exists with the correct key

### "Module not found" errors
- Ensure your virtual environment is activated
- Run `pip install -r requirements.txt` again

### Word MCP server connection issues
- Verify the server path in `agent.py` is correct
- Test the server independently first
- Check that `python-docx` is installed in the server's environment

### Document not created
- Check the file path is valid and writable
- Ensure the Documents folder exists
- Look for error messages in the agent output

## Project Structure

```
gemini_word_mcp/
├── .env.example      # Template for API key
├── .env              # Your actual API key (create this)
├── requirements.txt  # Python dependencies
├── agent.py          # Main agent script
└── README.md         # This file
```

## Next Steps

1. **Customize prompts**: Modify the demo prompt in `agent.py`
2. **Add more MCP servers**: Connect to multiple MCP servers
3. **Build a UI**: Create a web interface using Streamlit or Gradio
4. **Extend functionality**: Add more document operations

## Resources

- [LangChain MCP Adapters](https://github.com/langchain-ai/langchain-mcp-adapters)
- [LangChain Google GenAI](https://python.langchain.com/docs/integrations/chat/google_generative_ai/)
- [Word MCP Server](https://github.com/GongRzhe/Office-Word-MCP-Server)
- [Model Context Protocol](https://modelcontextprotocol.io/)
