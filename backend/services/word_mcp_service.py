"""
Word MCP Service - Integrates with Word MCP Server for document creation.

This service connects to the Office-Word-MCP-Server to create Word documents
with OCR extracted content.
"""
import os
import asyncio
import logging
import base64
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List
from io import BytesIO

logger = logging.getLogger(__name__)

# Path to the Word MCP Server
WORD_MCP_SERVER_PATH = Path(__file__).parent.parent.parent / "Office-Word-MCP-Server" / "word_mcp_server.py"

# Lazy loading of MCP client
_mcp_client = None
_mcp_tools = None


async def get_mcp_client():
    """Get or initialize the MCP client and tools."""
    global _mcp_client, _mcp_tools
    
    if _mcp_client is None:
        try:
            from langchain_mcp_adapters.client import MultiServerMCPClient
            
            mcp_config = {
                "word": {
                    "command": "python",
                    "args": [str(WORD_MCP_SERVER_PATH)],
                    "transport": "stdio",
                }
            }
            
            _mcp_client = MultiServerMCPClient(mcp_config)
            all_tools = await _mcp_client.get_tools()
            
            # Filter to safe tools
            safe_tool_names = {
                'create_document', 'add_heading', 'add_paragraph',
                'add_image', 'add_page_break', 'get_document_text',
            }
            _mcp_tools = {t.name: t for t in all_tools if t.name in safe_tool_names}
            
            logger.info(f"MCP client initialized with {len(_mcp_tools)} tools")
            
        except Exception as e:
            logger.error(f"Failed to initialize MCP client: {e}")
            raise
    
    return _mcp_client, _mcp_tools


async def invoke_mcp_tool(tool_name: str, **kwargs) -> str:
    """Invoke an MCP tool by name with given arguments."""
    try:
        client, tools = await get_mcp_client()
        
        if tool_name not in tools:
            raise ValueError(f"Tool '{tool_name}' not found. Available: {list(tools.keys())}")
        
        tool = tools[tool_name]
        result = await tool.ainvoke(kwargs)
        
        return str(result)
    except Exception as e:
        logger.error(f"MCP tool invocation failed: {e}")
        raise


async def create_word_document(
    file_path: str,
    title: Optional[str] = None,
    author: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Create a new Word document at the specified path.
    
    Args:
        file_path: Full path where to create the document
        title: Optional document title
        author: Optional author name
        
    Returns:
        Tuple of (success, message)
    """
    try:
        # Ensure the directory exists
        dir_path = os.path.dirname(file_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        
        # Ensure .docx extension
        if not file_path.lower().endswith('.docx'):
            file_path += '.docx'
        
        result = await invoke_mcp_tool(
            'create_document',
            filename=file_path,
            title=title or "OCR Document",
            author=author or "OCR Agent"
        )
        
        success = "created" in result.lower() or os.path.exists(file_path)
        return success, result
        
    except Exception as e:
        return False, str(e)


async def add_heading_to_document(
    file_path: str,
    text: str,
    level: int = 1,
    font_size: Optional[int] = None,
    bold: Optional[bool] = None
) -> Tuple[bool, str]:
    """Add a heading to an existing Word document."""
    try:
        kwargs = {
            'filename': file_path,
            'text': text,
            'level': level
        }
        if font_size:
            kwargs['font_size'] = font_size
        if bold is not None:
            kwargs['bold'] = bold
            
        result = await invoke_mcp_tool('add_heading', **kwargs)
        success = "added" in result.lower()
        return success, result
        
    except Exception as e:
        return False, str(e)


async def add_paragraph_to_document(
    file_path: str,
    text: str,
    font_size: Optional[int] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None
) -> Tuple[bool, str]:
    """Add a paragraph to an existing Word document."""
    try:
        kwargs = {
            'filename': file_path,
            'text': text
        }
        if font_size:
            kwargs['font_size'] = font_size
        if bold is not None:
            kwargs['bold'] = bold
        if italic is not None:
            kwargs['italic'] = italic
            
        result = await invoke_mcp_tool('add_paragraph', **kwargs)
        success = "added" in result.lower()
        return success, result
        
    except Exception as e:
        return False, str(e)


async def add_image_to_document(
    file_path: str,
    image_path: str,
    width: Optional[float] = None
) -> Tuple[bool, str]:
    """Add an image to an existing Word document."""
    try:
        kwargs = {
            'filename': file_path,
            'image_path': image_path
        }
        if width:
            kwargs['width'] = width
            
        result = await invoke_mcp_tool('add_image', **kwargs)
        success = "added" in result.lower()
        return success, result
        
    except Exception as e:
        return False, str(e)


def render_latex_to_image(latex: str, output_path: str) -> Tuple[bool, str]:
    """
    Render LaTeX formula to a PNG image file.
    
    Args:
        latex: LaTeX formula string
        output_path: Path to save the PNG image
        
    Returns:
        Tuple of (success, message_or_error)
    """
    try:
        import matplotlib
        matplotlib.use('Agg')  # Non-interactive backend
        import matplotlib.pyplot as plt
        
        # Create figure with transparent background
        fig, ax = plt.subplots(figsize=(10, 2))
        ax.axis('off')
        
        # Render the LaTeX
        ax.text(0.5, 0.5, f'${latex}$', 
                transform=ax.transAxes,
                fontsize=20,
                ha='center', va='center')
        
        # Save with tight bounding box
        fig.savefig(output_path, format='png', dpi=150, 
                   bbox_inches='tight', pad_inches=0.1,
                   transparent=False, facecolor='white')
        plt.close(fig)
        
        return True, output_path
        
    except Exception as e:
        logger.error(f"LaTeX render error: {e}")
        return False, str(e)


async def create_document_with_content(
    file_path: str,
    content_blocks: List[dict],
    title: Optional[str] = None
) -> Tuple[bool, str, List[str]]:
    """
    Create a Word document and add multiple content blocks.
    
    Args:
        file_path: Full path where to create the document
        content_blocks: List of content blocks, each with 'type' and 'content'
            - type: 'heading', 'paragraph', 'formula', 'image'
            - content: The text/latex/image_path
            - level: For headings (1-6)
        title: Optional document title
        
    Returns:
        Tuple of (success, message, list_of_operations)
    """
    operations = []
    temp_files = []
    
    try:
        # Create the document
        success, msg = await create_word_document(file_path, title=title)
        operations.append(f"Create document: {msg}")
        
        if not success:
            return False, msg, operations
        
        # Process each content block
        for i, block in enumerate(content_blocks):
            block_type = block.get('type', 'paragraph')
            content = block.get('content', '')
            
            if not content:
                continue
            
            if block_type == 'heading':
                level = block.get('level', 1)
                success, msg = await add_heading_to_document(
                    file_path, content, level=level
                )
                operations.append(f"Add heading (level {level}): {msg}")
                
            elif block_type == 'paragraph':
                success, msg = await add_paragraph_to_document(
                    file_path, content
                )
                operations.append(f"Add paragraph: {msg}")
                
            elif block_type == 'formula':
                # Render formula as image and insert
                temp_img = tempfile.NamedTemporaryFile(
                    suffix='.png', delete=False
                )
                temp_files.append(temp_img.name)
                temp_img.close()
                
                success, result = render_latex_to_image(content, temp_img.name)
                if success:
                    img_success, img_msg = await add_image_to_document(
                        file_path, temp_img.name, width=5.0
                    )
                    operations.append(f"Add formula image: {img_msg}")
                else:
                    # Fallback: add as text
                    success, msg = await add_paragraph_to_document(
                        file_path, f"[Formula: {content}]"
                    )
                    operations.append(f"Add formula as text (render failed): {msg}")
                    
            elif block_type == 'image':
                image_path = block.get('image_path', content)
                success, msg = await add_image_to_document(
                    file_path, image_path, width=block.get('width', 5.0)
                )
                operations.append(f"Add image: {msg}")
        
        # Clean up temp files
        for temp_file in temp_files:
            try:
                os.unlink(temp_file)
            except:
                pass
        
        return True, f"Document created at {file_path}", operations
        
    except Exception as e:
        # Clean up temp files on error
        for temp_file in temp_files:
            try:
                os.unlink(temp_file)
            except:
                pass
        return False, str(e), operations


# Alternative: Direct python-docx implementation for simpler cases
def create_word_document_direct(
    file_path: str,
    content_blocks: List[dict],
    title: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Create a Word document directly using python-docx (no MCP).
    This is a fallback if MCP is not available.
    
    Args:
        file_path: Full path where to create the document
        content_blocks: List of content blocks
        title: Optional document title
        
    Returns:
        Tuple of (success, message)
    """
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        
        doc = Document()
        
        # Add title if provided
        if title:
            title_para = doc.add_heading(title, level=0)
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        for block in content_blocks:
            block_type = block.get('type', 'paragraph')
            content = block.get('content', '')
            
            if not content:
                continue
            
            if block_type == 'heading':
                level = min(block.get('level', 1), 9)
                doc.add_heading(content, level=level)
                
            elif block_type == 'paragraph':
                doc.add_paragraph(content)
                
            elif block_type == 'formula':
                # Add formula as editable Word equation using OMML
                success = add_latex_equation_to_doc(doc, content)
                if not success:
                    # Fallback: add as styled text that can be copied
                    para = doc.add_paragraph()
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = para.add_run(content)
                    run.font.name = 'Cambria Math'
                    run.font.size = Pt(12)
        
        # Ensure directory exists
        dir_path = os.path.dirname(file_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
        
        # Ensure .docx extension
        if not file_path.lower().endswith('.docx'):
            file_path += '.docx'
        
        doc.save(file_path)
        
        return True, f"Document saved to {file_path}"
        
    except Exception as e:
        logger.error(f"Direct Word creation failed: {e}")
        return False, str(e)


def latex_to_omml(latex: str) -> str:
    """
    Convert LaTeX to OMML (Office Math Markup Language).
    This uses latex2mathml to get MathML, then transforms to OMML.
    
    Args:
        latex: LaTeX formula string
        
    Returns:
        OMML XML string
    """
    from latex2mathml import converter
    import xml.etree.ElementTree as ET
    import re
    
    # Clean up LaTeX
    latex = latex.strip()
    if latex.startswith('$'):
        latex = latex[1:]
    if latex.endswith('$'):
        latex = latex[:-1]
    if latex.startswith('\\('):
        latex = latex[2:]
    if latex.endswith('\\)'):
        latex = latex[:-2]
    if latex.startswith('\\['):
        latex = latex[2:]
    if latex.endswith('\\]'):
        latex = latex[:-2]
    latex = latex.strip()
    
    # Convert LaTeX to MathML
    mathml = converter.convert(latex)
    
    # Transform MathML to OMML manually
    # Parse the MathML
    # Remove namespace prefixes for easier processing
    mathml_clean = re.sub(r'xmlns[^"]*"[^"]*"', '', mathml)
    mathml_clean = re.sub(r'<math[^>]*>', '<math>', mathml_clean)
    
    # Build OMML from LaTeX directly (more reliable than MathML conversion)
    omml = build_omml_from_latex(latex)
    
    return omml


def build_omml_from_latex(latex: str) -> str:
    """
    Build OMML XML directly from LaTeX.
    This handles common LaTeX constructs.
    
    Args:
        latex: LaTeX string (without $ delimiters)
        
    Returns:
        OMML XML string
    """
    import re
    
    # OMML namespace
    m_ns = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    
    def wrap_omml(content: str) -> str:
        """Wrap content in oMath element."""
        return f'<m:oMath xmlns:m="{m_ns}">{content}</m:oMath>'
    
    def make_run(text: str) -> str:
        """Create an OMML run element."""
        # Escape XML special characters
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        return f'<m:r><m:t>{text}</m:t></m:r>'
    
    def process_frac(num: str, denom: str) -> str:
        """Create a fraction."""
        return f'<m:f><m:num>{process_latex(num)}</m:num><m:den>{process_latex(denom)}</m:den></m:f>'
    
    def process_sqrt(content: str, index: str = None) -> str:
        """Create a square/nth root."""
        if index:
            return f'<m:rad><m:radPr><m:degHide m:val="0"/></m:radPr><m:deg>{process_latex(index)}</m:deg><m:e>{process_latex(content)}</m:e></m:rad>'
        else:
            return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{process_latex(content)}</m:e></m:rad>'
    
    def process_superscript(base: str, sup: str) -> str:
        """Create a superscript."""
        return f'<m:sSup><m:e>{process_latex(base)}</m:e><m:sup>{process_latex(sup)}</m:sup></m:sSup>'
    
    def process_subscript(base: str, sub: str) -> str:
        """Create a subscript."""
        return f'<m:sSub><m:e>{process_latex(base)}</m:e><m:sub>{process_latex(sub)}</m:sub></m:sSub>'
    
    def process_subsup(base: str, sub: str, sup: str) -> str:
        """Create a subscript and superscript."""
        return f'<m:sSubSup><m:e>{process_latex(base)}</m:e><m:sub>{process_latex(sub)}</m:sub><m:sup>{process_latex(sup)}</m:sup></m:sSubSup>'
    
    def process_integral(lower: str = None, upper: str = None) -> str:
        """Create an integral symbol."""
        if lower and upper:
            return f'<m:nary><m:naryPr><m:chr m:val="∫"/><m:limLoc m:val="subSup"/></m:naryPr><m:sub>{process_latex(lower)}</m:sub><m:sup>{process_latex(upper)}</m:sup><m:e></m:e></m:nary>'
        elif lower:
            return f'<m:nary><m:naryPr><m:chr m:val="∫"/><m:limLoc m:val="subSup"/></m:naryPr><m:sub>{process_latex(lower)}</m:sub><m:sup></m:sup><m:e></m:e></m:nary>'
        else:
            return make_run("∫")
    
    def process_sum(lower: str = None, upper: str = None) -> str:
        """Create a sum symbol."""
        if lower or upper:
            return f'<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/></m:naryPr><m:sub>{process_latex(lower) if lower else ""}</m:sub><m:sup>{process_latex(upper) if upper else ""}</m:sup><m:e></m:e></m:nary>'
        else:
            return make_run("∑")
    
    def find_matching_brace(text: str, start: int) -> int:
        """Find the matching closing brace."""
        count = 1
        i = start
        while i < len(text) and count > 0:
            if text[i] == '{':
                count += 1
            elif text[i] == '}':
                count -= 1
            i += 1
        return i - 1
    
    def extract_group(text: str, start: int) -> tuple:
        """Extract content within braces or a single character."""
        if start >= len(text):
            return "", start
        if text[start] == '{':
            end = find_matching_brace(text, start + 1)
            return text[start + 1:end], end + 1
        else:
            return text[start], start + 1
    
    def process_latex(latex: str) -> str:
        """Process LaTeX string to OMML."""
        result = []
        i = 0
        latex = latex.strip()
        
        while i < len(latex):
            char = latex[i]
            
            if char == '\\':
                # Command
                cmd_match = re.match(r'\\([a-zA-Z]+)', latex[i:])
                if cmd_match:
                    cmd = cmd_match.group(1)
                    i += len(cmd_match.group(0))
                    
                    if cmd == 'frac':
                        num, i = extract_group(latex, i)
                        denom, i = extract_group(latex, i)
                        result.append(process_frac(num, denom))
                    elif cmd == 'sqrt':
                        # Check for optional argument
                        if i < len(latex) and latex[i] == '[':
                            # nth root
                            end_bracket = latex.find(']', i)
                            index = latex[i+1:end_bracket]
                            i = end_bracket + 1
                            content, i = extract_group(latex, i)
                            result.append(process_sqrt(content, index))
                        else:
                            content, i = extract_group(latex, i)
                            result.append(process_sqrt(content))
                    elif cmd == 'int':
                        result.append(make_run("∫"))
                    elif cmd == 'sum':
                        result.append(make_run("∑"))
                    elif cmd == 'prod':
                        result.append(make_run("∏"))
                    elif cmd == 'lim':
                        result.append(make_run("lim"))
                    elif cmd == 'infty':
                        result.append(make_run("∞"))
                    elif cmd == 'alpha':
                        result.append(make_run("α"))
                    elif cmd == 'beta':
                        result.append(make_run("β"))
                    elif cmd == 'gamma':
                        result.append(make_run("γ"))
                    elif cmd == 'delta':
                        result.append(make_run("δ"))
                    elif cmd == 'epsilon':
                        result.append(make_run("ε"))
                    elif cmd == 'theta':
                        result.append(make_run("θ"))
                    elif cmd == 'lambda':
                        result.append(make_run("λ"))
                    elif cmd == 'mu':
                        result.append(make_run("μ"))
                    elif cmd == 'pi':
                        result.append(make_run("π"))
                    elif cmd == 'sigma':
                        result.append(make_run("σ"))
                    elif cmd == 'phi':
                        result.append(make_run("φ"))
                    elif cmd == 'omega':
                        result.append(make_run("ω"))
                    elif cmd == 'Delta':
                        result.append(make_run("Δ"))
                    elif cmd == 'Sigma':
                        result.append(make_run("Σ"))
                    elif cmd == 'Pi':
                        result.append(make_run("Π"))
                    elif cmd == 'Omega':
                        result.append(make_run("Ω"))
                    elif cmd == 'partial':
                        result.append(make_run("∂"))
                    elif cmd == 'nabla':
                        result.append(make_run("∇"))
                    elif cmd == 'pm':
                        result.append(make_run("±"))
                    elif cmd == 'mp':
                        result.append(make_run("∓"))
                    elif cmd == 'times':
                        result.append(make_run("×"))
                    elif cmd == 'div':
                        result.append(make_run("÷"))
                    elif cmd == 'cdot':
                        result.append(make_run("·"))
                    elif cmd == 'leq':
                        result.append(make_run("≤"))
                    elif cmd == 'geq':
                        result.append(make_run("≥"))
                    elif cmd == 'neq':
                        result.append(make_run("≠"))
                    elif cmd == 'approx':
                        result.append(make_run("≈"))
                    elif cmd == 'equiv':
                        result.append(make_run("≡"))
                    elif cmd == 'rightarrow':
                        result.append(make_run("→"))
                    elif cmd == 'leftarrow':
                        result.append(make_run("←"))
                    elif cmd == 'Rightarrow':
                        result.append(make_run("⇒"))
                    elif cmd == 'Leftarrow':
                        result.append(make_run("⇐"))
                    elif cmd == 'leftrightarrow':
                        result.append(make_run("↔"))
                    elif cmd == 'forall':
                        result.append(make_run("∀"))
                    elif cmd == 'exists':
                        result.append(make_run("∃"))
                    elif cmd == 'in':
                        result.append(make_run("∈"))
                    elif cmd == 'notin':
                        result.append(make_run("∉"))
                    elif cmd == 'subset':
                        result.append(make_run("⊂"))
                    elif cmd == 'subseteq':
                        result.append(make_run("⊆"))
                    elif cmd == 'cup':
                        result.append(make_run("∪"))
                    elif cmd == 'cap':
                        result.append(make_run("∩"))
                    elif cmd == 'log':
                        result.append(make_run("log"))
                    elif cmd == 'ln':
                        result.append(make_run("ln"))
                    elif cmd == 'sin':
                        result.append(make_run("sin"))
                    elif cmd == 'cos':
                        result.append(make_run("cos"))
                    elif cmd == 'tan':
                        result.append(make_run("tan"))
                    elif cmd == 'cot':
                        result.append(make_run("cot"))
                    elif cmd == 'sec':
                        result.append(make_run("sec"))
                    elif cmd == 'csc':
                        result.append(make_run("csc"))
                    elif cmd == 'left' or cmd == 'right':
                        # Skip \left and \right, just process the delimiter
                        pass
                    elif cmd == 'text':
                        content, i = extract_group(latex, i)
                        result.append(make_run(content))
                    elif cmd == 'mathrm':
                        content, i = extract_group(latex, i)
                        result.append(make_run(content))
                    elif cmd == 'mathbf':
                        content, i = extract_group(latex, i)
                        result.append(make_run(content))
                    else:
                        # Unknown command, just output the name
                        result.append(make_run(cmd))
                else:
                    # Escaped character
                    i += 1
                    if i < len(latex):
                        result.append(make_run(latex[i]))
                        i += 1
                        
            elif char == '^':
                # Superscript
                i += 1
                sup, i = extract_group(latex, i)
                # Check if there's a base
                if result:
                    base = result.pop()
                    # Extract just the content for base
                    base_content = re.search(r'<m:t>([^<]*)</m:t>', base)
                    if base_content:
                        result.append(process_superscript(base_content.group(1), sup))
                    else:
                        # Complex base, wrap it
                        result.append(f'<m:sSup><m:e>{base}</m:e><m:sup>{process_latex(sup)}</m:sup></m:sSup>')
                else:
                    result.append(f'<m:sSup><m:e></m:e><m:sup>{process_latex(sup)}</m:sup></m:sSup>')
                    
            elif char == '_':
                # Subscript
                i += 1
                sub, i = extract_group(latex, i)
                # Check if there's also a superscript
                if i < len(latex) and latex[i] == '^':
                    i += 1
                    sup, i = extract_group(latex, i)
                    if result:
                        base = result.pop()
                        base_content = re.search(r'<m:t>([^<]*)</m:t>', base)
                        if base_content:
                            result.append(process_subsup(base_content.group(1), sub, sup))
                        else:
                            result.append(f'<m:sSubSup><m:e>{base}</m:e><m:sub>{process_latex(sub)}</m:sub><m:sup>{process_latex(sup)}</m:sup></m:sSubSup>')
                    else:
                        result.append(process_subsup("", sub, sup))
                else:
                    if result:
                        base = result.pop()
                        base_content = re.search(r'<m:t>([^<]*)</m:t>', base)
                        if base_content:
                            result.append(process_subscript(base_content.group(1), sub))
                        else:
                            result.append(f'<m:sSub><m:e>{base}</m:e><m:sub>{process_latex(sub)}</m:sub></m:sSub>')
                    else:
                        result.append(f'<m:sSub><m:e></m:e><m:sub>{process_latex(sub)}</m:sub></m:sSub>')
                        
            elif char == '{':
                # Group - process contents
                end = find_matching_brace(latex, i + 1)
                content = latex[i + 1:end]
                result.append(process_latex(content))
                i = end + 1
                
            elif char == '(':
                result.append(make_run("("))
                i += 1
            elif char == ')':
                result.append(make_run(")"))
                i += 1
            elif char == '[':
                result.append(make_run("["))
                i += 1
            elif char == ']':
                result.append(make_run("]"))
                i += 1
            elif char == '+':
                result.append(make_run("+"))
                i += 1
            elif char == '-':
                result.append(make_run("−"))  # Use proper minus sign
                i += 1
            elif char == '=':
                result.append(make_run("="))
                i += 1
            elif char == '<':
                result.append(make_run("<"))
                i += 1
            elif char == '>':
                result.append(make_run(">"))
                i += 1
            elif char == ',':
                result.append(make_run(","))
                i += 1
            elif char == '.':
                result.append(make_run("."))
                i += 1
            elif char == ' ':
                # Skip spaces in math
                i += 1
            elif char == '|':
                result.append(make_run("|"))
                i += 1
            elif char.isalnum():
                result.append(make_run(char))
                i += 1
            else:
                # Other characters
                result.append(make_run(char))
                i += 1
        
        return ''.join(result)
    
    omml_content = process_latex(latex)
    return wrap_omml(omml_content)


def add_latex_equation_to_doc(doc, latex: str) -> bool:
    """
    Add a LaTeX equation to a Word document as an OMML equation.
    This creates a native, editable Word equation.
    
    Args:
        doc: python-docx Document object
        latex: LaTeX formula string
        
    Returns:
        True if successful, False otherwise
    """
    try:
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        import xml.etree.ElementTree as ET
        
        # Convert LaTeX to OMML
        omml_str = latex_to_omml(latex)
        
        # Parse the OMML
        omml_element = ET.fromstring(omml_str)
        
        # Create a paragraph
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Convert ElementTree element to lxml element (used by python-docx)
        from lxml import etree
        omml_lxml = etree.fromstring(omml_str.encode())
        
        # Add the OMML element to the paragraph
        para._p.append(omml_lxml)
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to add OMML equation: {e}")
        # Fallback: try adding as styled text
        try:
            from docx.shared import Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Clean up LaTeX
            display_text = latex.strip()
            for prefix in ['$', '\\(', '\\[']:
                if display_text.startswith(prefix):
                    display_text = display_text[len(prefix):]
            for suffix in ['$', '\\)', '\\]']:
                if display_text.endswith(suffix):
                    display_text = display_text[:-len(suffix)]
            
            run = para.add_run(display_text)
            run.font.name = 'Cambria Math'
            run.font.size = Pt(14)
            
            return True
        except:
            return False
