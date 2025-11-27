import streamlit as st
import os
import tempfile
from utils.file_processor import process_file
from utils.web_scraper import scrape_website
from utils.summarizer import summarize_text
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="AI Text Summarizer",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
def load_css():
    st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #2e86ab;
        margin-bottom: 1rem;
    }
    .summary-box {
        background-color: #f0f8ff;
        padding: 2rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 1rem 0;
    }
    .stats-box {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        color:black
    }
    .upload-section {
        background-color: #1f77b4;
        padding: 0.2rem;
        border-radius: 1px;
        border: .3px solid #255dd5;
    }
    </style>
    """, unsafe_allow_html=True)

def main():
    load_css()
    
    # Header
    st.markdown('<h1 class="main-header">🧠 AI-Powered Text Summarizer</h1>', unsafe_allow_html=True)
    st.markdown("### Transform lengthy documents, articles, and web pages into concise summaries using advanced NLP")
    
    # Sidebar
    with st.sidebar:
        st.markdown("## ⚙️ Settings")
        
        # Input method selection
        input_method = st.radio(
            "Choose input method:",
            ["📝 Direct Text", "📄 File Upload", "🌐 Website URL"]
        )
        
        # Summary type selection
        st.markdown("### 📊 Summary Type")
        summary_type = st.selectbox(
            "Choose summarization method:",
            ["Extractive (Key Sentences)", "Abstractive (AI Generated)"]
        )
        
        # Summary length
        summary_length = st.slider(
            "Summary Length:",
            min_value=10,
            max_value=500,
            value=150,
            help="Approximate word count for the summary"
        )
        
        # Advanced options
        with st.expander("Advanced Options"):
            show_stats = st.checkbox("Show Text Statistics", value=True)
            enable_highlight = st.checkbox("Highlight Key Phrases", value=True)
    
    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown('<div class="upload-section">', unsafe_allow_html=True)
        st.markdown("### 📥 Input")
        
        input_text = ""
        file_content = ""
        
        if input_method == "📝 Direct Text":
            input_text = st.text_area(
                "Enter your text here:",
                height=300,
                placeholder="Paste your text here...",
                help="Enter the text you want to summarize"
            )
            
        elif input_method == "📄 File Upload":
            uploaded_file = st.file_uploader(
                "Choose a file",
                type=['txt', 'pdf', 'docx'],
                help="Supported formats: TXT, PDF, DOCX"
            )
            
            if uploaded_file is not None:
                with tempfile.NamedTemporaryFile(delete=False, suffix=uploaded_file.name) as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    tmp_path = tmp_file.name
                
                try:
                    file_content = process_file(tmp_path)
                    st.success(f"✅ Successfully processed {uploaded_file.name}")
                    with st.expander("View file content"):
                        st.text_area("File Content", file_content, height=200)
                    
                    input_text = file_content
                    os.unlink(tmp_path)
                    
                except Exception as e:
                    st.error(f"Error processing file: {str(e)}")
        
        else:  # Website URL
            url = st.text_input("Enter website URL:", placeholder="https://example.com/article")
            if url:
                if st.button("🌐 Scrape Website"):
                    with st.spinner("Scraping website content..."):
                        try:
                            scraped_content = scrape_website(url)
                            if scraped_content:
                                input_text = scraped_content
                                st.success("✅ Successfully scraped website content!")
                                with st.expander("View scraped content"):
                                    st.text_area("Website Content", scraped_content, height=200)
                            else:
                                st.error("❌ Could not extract content from the website")
                        except Exception as e:
                            st.error(f"Error scraping website: {str(e)}")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown("### 📤 Output")
        
        if st.button("🚀 Generate Summary", type="primary", use_container_width=True):
            if not input_text.strip():
                st.warning("⚠️ Please provide some text, upload a file, or enter a website URL.")
            else:
                with st.spinner("🤖 AI is analyzing and summarizing your content..."):
                    try:
                        # Generate summary
                        summary, stats, processing_time = summarize_text(
                            input_text, 
                            summary_type, 
                            summary_length
                        )
                        
                        # Display summary
                        st.markdown('<div class="summary-box">', unsafe_allow_html=True)
                        st.markdown("### 📋 Summary")
                        st.write(summary)
                        st.markdown('</div>', unsafe_allow_html=True)
                        
                        # Display statistics
                        if show_stats:
                            st.markdown("### 📊 Text Statistics")
                            col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
                            
                            with col_stat1:
                                st.markdown(f'<div class="stats-box">'
                                          f'<h4>📝 Original</h4>'
                                          f'<h3>{stats["original_words"]}</h3>'
                                          f'<p>words</p>'
                                          f'</div>', unsafe_allow_html=True)
                            
                            with col_stat2:
                                st.markdown(f'<div class="stats-box text-black">'
                                          f'<h4>📊 Summary</h4>'
                                          f'<h3>{stats["summary_words"]}</h3>'
                                          f'<p>words</p>'
                                          f'</div>', unsafe_allow_html=True)
                            
                            with col_stat3:
                                reduction = stats["reduction_percentage"]
                                st.markdown(f'<div class="stats-box">'
                                          f'<h4>📉 Reduction</h4>'
                                          f'<h3>{reduction}%</h3>'
                                          f'<p>less text</p>'
                                          f'</div>', unsafe_allow_html=True)
                            
                            with col_stat4:
                                st.markdown(f'<div class="stats-box">'
                                          f'<h4>⏱️ Time</h4>'
                                          f'<h3>{processing_time:.2f}s</h3>'
                                          f'<p>processing</p>'
                                          f'</div>', unsafe_allow_html=True)
                        
                        # Download option
                        st.download_button(
                            label="📥 Download Summary",
                            data=summary,
                            file_name="ai_summary.txt",
                            mime="text/plain",
                            use_container_width=True
                        )
                        
                    except Exception as e:
                        st.error(f"❌ Error generating summary: {str(e)}")
        
        # Instructions
        with st.expander("💡 How to use"):
            st.markdown("""
            **1. Choose Input Method:**
            - **Direct Text**: Paste your text directly
            - **File Upload**: Upload TXT, PDF, or DOCX files
            - **Website URL**: Enter a URL to scrape content
            
            **2. Adjust Settings:**
            - Select summary type (Extractive/Abstractive)
            - Choose summary length
            - Enable advanced options as needed
            
            **3. Generate & Download:**
            - Click 'Generate Summary'
            - Download your summarized text
            """)

if __name__ == "__main__":
    main()