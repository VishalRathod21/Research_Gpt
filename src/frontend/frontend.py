import streamlit as st
import sys
from pathlib import Path
import time
import base64
import os
from datetime import datetime
import subprocess
import shutil
import streamlit.components.v1 as components

# Add parent directories to path for imports
current_dir = Path(__file__).parent
project_root = current_dir.parent.parent
src_dir = project_root / "src"
sys.path.insert(0, str(src_dir))

# Import core components
from core.agent import INITIAL_PROMPT, graph
from config import settings as config
import logging
from langchain_core.messages import AIMessage

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Modern app configuration
st.set_page_config(
    page_title="ResearchGPT - AI Research Assistant",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for modern WhatsApp-like design
st.markdown("""
<style>
    /* Hide default Streamlit elements */
    .stDeployButton {display:none;}
    footer {visibility: hidden;}
    .stApp > header {visibility: hidden;}
    
    /* Main container styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Header styling */
    .header-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 10px 30px rgba(0,0,0,0.1);
    }
    
    .header-title {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .header-subtitle {
        color: rgba(255,255,255,0.9);
        font-size: 1.2rem;
        margin-top: 0.5rem;
        font-weight: 300;
    }
    
    /* Chat container */
    .chat-container {
        background: transparent;
        padding: 1rem;
        min-height: 500px;
        max-height: 600px;
        overflow-y: auto;
        margin-bottom: 1rem;
    }
    
    /* User message styling (right side) */
    .user-message {
        display: flex;
        justify-content: flex-end;
        margin: 1rem 0;
    }
    
    .user-bubble {
        background: linear-gradient(135deg, #25D366, #128C7E);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 5px 20px;
        max-width: 70%;
        box-shadow: 0 3px 10px rgba(37, 211, 102, 0.3);
        font-size: 0.95rem;
        line-height: 1.4;
    }
    
    /* Agent message styling (left side) */
    .agent-message {
        display: flex;
        justify-content: flex-start;
        margin: 1rem 0;
    }
    
    .agent-bubble {
        background: rgba(255, 255, 255, 0.9);
        color: #2c3e50;
        padding: 1rem 1.5rem;
        border-radius: 20px 20px 20px 5px;
        max-width: 70%;
        font-size: 0.95rem;
        line-height: 1.4;
        border-left: 4px solid #667eea;
        font-weight: 500;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    /* Tool indicator styling */
    .tool-indicator {
        background: #3498db;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 15px;
        font-size: 0.8rem;
        margin: 0.5rem 0;
        display: inline-block;
        box-shadow: 0 2px 5px rgba(52, 152, 219, 0.3);
    }
    
    /* Input area styling */
    .input-container {
        background: transparent;
        padding: 1rem;
    }
    
    /* Status indicators */
    .status-online {
        color: #25D366;
        font-weight: 600;
    }
    
    .status-typing {
        color: #3498db;
        font-style: italic;
    }
    
    /* Scrollbar styling */
    .chat-container::-webkit-scrollbar {
        width: 6px;
    }
    
    .chat-container::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 10px;
    }
    
    .chat-container::-webkit-scrollbar-thumb {
        background: #c1c1c1;
        border-radius: 10px;
    }
    
    .chat-container::-webkit-scrollbar-thumb:hover {
        background: #a8a8a8;
    }
    
    /* Animation for new messages */
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .message-animation {
        animation: slideIn 0.3s ease-out;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="header-container">
    <h1 class="header-title">🧠 ResearchGPT</h1>
    <p class="header-subtitle">Your AI-Powered Research Assistant</p>
    <p class="status-online">● Online</p>
</div>
""", unsafe_allow_html=True)

# Initialize session state
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
    logger.info("Initialized chat history")

if "pdf_path" not in st.session_state:
    st.session_state.pdf_path = None

# Chat container
chat_container = st.container()

with chat_container:
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    
    # Display chat history with WhatsApp-like bubbles
    for i, message in enumerate(st.session_state.chat_history):
        # Check if this is the latest assistant message with LaTeX content
        if (
            i == len(st.session_state.chat_history) - 1
            and isinstance(message, dict)
            and message.get("role") in {"assistant", "ai"}
            and isinstance(message.get("content"), str)
            and '```latex' in message.get("content", "")
        ):
            # Extract LaTeX content
            latex_content = message["content"].split('```latex')[1].split('```')[0].strip()

            # Determine filename and ensure output dir
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"research_paper_{timestamp}"
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)

            # Generate PDF once and store bytes in session
            if "generated_pdf_bytes" not in st.session_state:
                try:
                    tex_file = output_dir / f"{filename}.tex"
                    tex_file.write_text(latex_content)
                    pdf_file = output_dir / f"{filename}.pdf"

                    if shutil.which("tectonic"):
                        subprocess.run([
                            "tectonic", tex_file.name, "--outdir", str(output_dir)
                        ], cwd=output_dir, check=True, capture_output=True)
                    else:
                        subprocess.run([
                            "pdflatex", f"-output-directory={output_dir}", str(tex_file)
                        ], check=True, capture_output=True)

                    if pdf_file.exists():
                        with open(pdf_file, "rb") as f:
                            st.session_state.generated_pdf_bytes = f.read()
                        st.session_state.generated_pdf_name = f"{filename}.pdf"
                        # Auto-download once
                        if not st.session_state.get("auto_pdf_dl_done", False):
                            b64 = base64.b64encode(st.session_state.generated_pdf_bytes).decode()
                            components.html(
                                f"""
                                <script>
                                var a = document.createElement('a');
                                a.href = 'data:application/pdf;base64,{b64}';
                                a.download = '{filename}.pdf';
                                document.body.appendChild(a);
                                a.click();
                                document.body.removeChild(a);
                                </script>
                                """,
                                height=0,
                            )
                            st.session_state.auto_pdf_dl_done = True
                    else:
                        st.warning("PDF not found after compilation.")
                except subprocess.CalledProcessError as e:
                    st.error("LaTeX compilation failed.")
                    st.code(e.stderr.decode() if hasattr(e, "stderr") and e.stderr else str(e))
                except Exception as e:
                    st.error(f"Error generating PDF: {str(e)}")

            # Create download buttons
            col1, col2 = st.columns(2)

            with col1:
                # Download LaTeX button
                st.download_button(
                    label="📄 Download LaTeX",
                    data=latex_content,
                    file_name=f"{filename}.tex",
                    mime="text/plain",
                    use_container_width=True
                )

            with col2:
                # Direct PDF download button using stored bytes
                if "generated_pdf_bytes" in st.session_state:
                    st.download_button(
                        label="⬇️ Download PDF",
                        data=st.session_state.generated_pdf_bytes,
                        file_name=st.session_state.get("generated_pdf_name", f"{filename}.pdf"),
                        mime="application/pdf",
                        use_container_width=True,
                    )
                else:
                    st.info("PDF not available yet. Please try again.")
    
    # Display chat history
        if message["role"] == "user":
            st.markdown(f'''
            <div class="user-message message-animation">
                <div class="user-bubble">
                    {message["content"]}
                </div>
            </div>
            ''', unsafe_allow_html=True)
        else:
            st.markdown(f'''
            <div class="agent-message message-animation">
                <div class="agent-bubble">
                    {message["content"]}
                </div>
            </div>
            ''', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

# Input area with modern styling
st.markdown('<div class="input-container">', unsafe_allow_html=True)
user_input = st.chat_input("💬 Ask me anything about research papers...")
st.markdown('</div>', unsafe_allow_html=True)

if user_input:
    # Log and add user input to history
    logger.info(f"User input: {user_input}")
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    
    # Show typing indicator
    with st.empty():
        st.markdown('<p class="status-typing">🧠 ResearchGPT is thinking...</p>', unsafe_allow_html=True)
        time.sleep(1)

    # Prepare input for the agent
    chat_input = {"messages": [{"role": "system", "content": INITIAL_PROMPT}] + st.session_state.chat_history}
    logger.info("Starting agent processing...")

    # Process agent response
    full_response = ""
    tool_calls_made = []
    
    try:
        for s in graph.stream(chat_input, config, stream_mode="values"):
            message = s["messages"][-1]
            
            # Handle tool calls
            if getattr(message, "tool_calls", None):
                for tool_call in message.tool_calls:
                    logger.info(f"Tool call: {tool_call['name']}")
                    tool_calls_made.append(tool_call['name'])
            
            # Handle assistant response
            if isinstance(message, AIMessage) and message.content:
                text_content = message.content if isinstance(message.content, str) else str(message.content)
                full_response = text_content
                
    except Exception as e:
        logger.error(f"Error in agent processing: {str(e)}")
        full_response = f"I encountered an error while processing your request. Please try rephrasing your question or starting a new conversation."

    # Add tool indicators to response if any tools were used
    if tool_calls_made:
        tools_used = ", ".join(set(tool_calls_made))
        full_response = f'<div class="tool-indicator">🔧 Tools used: {tools_used}</div>\n\n{full_response}'

    # Add final response to history
    if full_response:
        st.session_state.chat_history.append({"role": "assistant", "content": full_response})
        
        # Check if a PDF was generated and offer download
        if "PDF successfully generated" in full_response:
            # Extract PDF path from response
            import re
            pdf_match = re.search(r'PDF successfully generated at ([^\s]+)', full_response)
            if pdf_match:
                pdf_path = pdf_match.group(1)
                st.session_state.pdf_path = pdf_path
        
        st.rerun()  # Refresh to show new messages

# PDF Download Section
if st.session_state.pdf_path and Path(st.session_state.pdf_path).exists():
    st.markdown("---")
    st.markdown("### 📄 Generated Research Paper")
    
    with open(st.session_state.pdf_path, "rb") as pdf_file:
        pdf_data = pdf_file.read()
        
    st.download_button(
        label="📥 Download Research Paper (PDF)",
        data=pdf_data,
        file_name=Path(st.session_state.pdf_path).name,
        mime="application/pdf",
        key="download_pdf"
    )
    
    st.success(f"✅ Research paper ready for download!")

# Sidebar with additional features
with st.sidebar:
    st.markdown("### 🎛️ ResearchGPT Features")
    st.markdown("""
    - 🔍 **ArXiv Search**: Find latest research papers
    - 📄 **PDF Analysis**: Extract insights from papers
    - ✍️ **Paper Generation**: Create research papers
    - 📚 **Reference Management**: Auto-generate citations
    - 🎯 **Smart Workflow**: 4-phase research process
    """)
    
    if st.button("🗑️ Clear Chat History"):
        st.session_state.chat_history = []
        st.session_state.pdf_path = None
        st.rerun()
    
    st.markdown("---")
    
    # Import model manager for status
    try:
        from research_gpt.core.model_manager import model_manager
        status = model_manager.get_status()
        
        if status["current_provider"] == "primary":
            st.markdown("**Status**: 🟢 Online (Gemini)")
        else:
            st.markdown("**Status**: 🟡 Fallback Mode (Groq)")

        # Show the actual active model id
        st.markdown(f"**Model**: {status['current_model']}")
            
        if status["fallback_available"]:
            st.markdown("**Fallback**: ✅ Available")
        else:
            st.markdown("**Fallback**: ❌ Not configured")
            
    except Exception:
        st.markdown("**Status**: 🟢 Online")
        st.markdown("**Model**: Gemini 2.0 Flash")
    
    st.markdown("**Version**: v1.0.0")