"""
LangChain + Gemini + Word MCP Server Integration

This script demonstrates how to use:
- LangChain as the agent framework
- Google Gemini as the LLM
- Word MCP Server for document manipulation

Usage:
1. Set your GOOGLE_API_KEY environment variable
2. Run: python agent.py
"""

import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode, tools_condition


# Configuration
WORD_MCP_SERVER_PATH = Path(__file__).parent.parent / "Office-Word-MCP-Server" / "word_mcp_server.py"
DOCUMENTS_FOLDER = Path.home() / "Documents"


def get_gemini_model():
    """Initialize the Gemini model with API key from environment."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY not found in environment variables.\n"
            "Please set it:\n"
            "  Windows PowerShell: $env:GOOGLE_API_KEY = 'your_key'\n"
            "  Or create a .env file with: GOOGLE_API_KEY=your_key"
        )
    
    return ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",  # Use a capable model
        temperature=0,
        google_api_key=api_key,
    )


async def run_agent_with_mcp():
    """
    Main function to run the LangChain agent with Gemini and Word MCP tools.
    Uses MultiServerMCPClient to connect to the Word MCP server via stdio.
    """
    
    print("=" * 60)
    print("LangChain + Gemini + Word MCP Server Demo")
    print("=" * 60)
    
    # Initialize Gemini model
    print("\n[1] Initializing Gemini model...")
    model = get_gemini_model()
    print("    ✓ Gemini model initialized")
    
    # Configure the MCP client to connect to the Word MCP server
    print("\n[2] Configuring Word MCP Server connection...")
    print(f"    Server path: {WORD_MCP_SERVER_PATH}")
    
    # Create MCP client configuration
    mcp_config = {
        "word": {
            "command": "python",
            "args": [str(WORD_MCP_SERVER_PATH)],
            "transport": "stdio",
        }
    }
    
    # Create the MultiServerMCPClient
    client = MultiServerMCPClient(mcp_config)
    
    # Get tools from the MCP server
    print("\n[3] Loading Word MCP tools...")
    all_tools = await client.get_tools()
    print(f"    ✓ Loaded {len(all_tools)} tools from Word MCP server")
    
    # Use a whitelist of tools that are known to work with Gemini
    # Some MCP tools have array parameters without proper schema 'items' that Gemini rejects
    safe_tools = {
        'create_document',
        'copy_document', 
        'get_document_info',
        'get_document_text',
        'get_document_outline',
        'list_available_documents',
        'add_heading',
        'add_paragraph',
        'add_page_break',
        'add_image',
        'format_text',
        'search_and_replace',
        'delete_paragraph',
        'protect_document',
        'unprotect_document',
        'merge_documents',
        'add_footnote',
        'add_endnote',
        'add_comment',
        'get_comments',
    }
    
    tools = [t for t in all_tools if t.name in safe_tools]
    print(f"    ✓ Using {len(tools)} Gemini-compatible tools")
    
    # Show available tools
    print("\n    Available tools:")
    for tool in tools[:10]:  # Show first 10 tools
        print(f"      - {tool.name}")
    if len(tools) > 10:
        print(f"      ... and {len(tools) - 10} more tools")
    
    # Bind tools to the model
    model_with_tools = model.bind_tools(tools)
    
    # Define the agent graph
    def call_model(state: MessagesState):
        """Call the model with tools bound."""
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}
    
    # Build the state graph
    print("\n[4] Building agent graph...")
    builder = StateGraph(MessagesState)
    builder.add_node("call_model", call_model)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "call_model")
    builder.add_conditional_edges("call_model", tools_condition)
    builder.add_edge("tools", "call_model")
    
    graph = builder.compile()
    print("    ✓ Agent graph compiled")
    
    # Run the agent with a test prompt
    print("\n[5] Running agent with document creation task...")
    print("-" * 60)
    
    # Create a document with timestamp in name to avoid conflicts
    import time
    timestamp = int(time.time())
    doc_path = str(DOCUMENTS_FOLDER / f"mcp_test_{timestamp}.docx")
    
    # Ask user for custom message
    print(f"\n📄 Document will be created at: {doc_path}")
    print("\n💬 What heading text do you want in the document?")
    print("   (Just type the text, e.g., 'My First Document')")
    custom_message = input("\n   Your heading: ").strip()
    if not custom_message:
        custom_message = "Hello from MCP!"  # Default if empty
    
    # The prompt tells Gemini what to do - be very explicit
    prompt = f"""
    You MUST do these two things:
    1. First, use the create_document tool to create a new document at exactly this path: {doc_path}
    2. Then, use the add_heading tool to add a heading with this exact text: {custom_message}
    
    Do not skip any steps. Execute both tools.
    """
    
    print(f"\n📝 Creating: {doc_path}")
    print(f"📝 Heading: {custom_message}")
    print("-" * 60)
    
    # Invoke the agent
    result = await graph.ainvoke({"messages": [("user", prompt)]})
    
    # Print the final response
    print("\n[6] Agent Response:")
    print("-" * 60)
    final_message = result["messages"][-1]
    print(final_message.content)
    
    print("\n" + "=" * 60)
    print("Demo complete! Check your Documents folder for mcp_demo.docx")
    print("=" * 60)
    
    return result


async def interactive_mode():
    """
    Run the agent in interactive mode where you can type prompts.
    """
    print("=" * 60)
    print("Interactive Mode: LangChain + Gemini + Word MCP")
    print("=" * 60)
    print("Type 'quit' or 'exit' to stop.\n")
    
    # Initialize Gemini model
    model = get_gemini_model()
    
    # Configure MCP client
    mcp_config = {
        "word": {
            "command": "python",
            "args": [str(WORD_MCP_SERVER_PATH)],
            "transport": "stdio",
        }
    }
    
    client = MultiServerMCPClient(mcp_config)
    all_tools = await client.get_tools()
    
    # Use whitelist of Gemini-compatible tools
    safe_tools = {
        'create_document', 'copy_document', 'get_document_info', 'get_document_text',
        'get_document_outline', 'list_available_documents', 'add_heading', 'add_paragraph',
        'add_page_break', 'add_image', 'format_text', 'search_and_replace', 'delete_paragraph',
        'protect_document', 'unprotect_document', 'merge_documents', 'add_footnote',
        'add_endnote', 'add_comment', 'get_comments',
    }
    tools = [t for t in all_tools if t.name in safe_tools]
    
    print(f"✓ Loaded {len(tools)} Word MCP tools")
    print("\nExample commands:")
    print('  - "Create a document called test.docx with a greeting"')
    print('  - "Add a heading to my document"')
    print('  - "List all documents in my Documents folder"')
    print("-" * 60 + "\n")
    
    model_with_tools = model.bind_tools(tools)
    
    def call_model(state: MessagesState):
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}
    
    builder = StateGraph(MessagesState)
    builder.add_node("call_model", call_model)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "call_model")
    builder.add_conditional_edges("call_model", tools_condition)
    builder.add_edge("tools", "call_model")
    
    graph = builder.compile()
    
    while True:
        try:
            user_input = input("\n📝 You: ").strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break
            
            print("\n⏳ Processing...")
            result = await graph.ainvoke({"messages": [("user", user_input)]})
            
            print("\n🤖 Assistant:")
            final_message = result["messages"][-1]
            print(final_message.content)
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        asyncio.run(interactive_mode())
    else:
        asyncio.run(run_agent_with_mcp())
