import PyPDF2
import docx
import os
from typing import Optional

def process_file(file_path: str) -> Optional[str]:
    """
    Process different file types and extract text content
    """
    try:
        file_extension = os.path.splitext(file_path)[1].lower()
        
        if file_extension == '.txt':
            return process_txt_file(file_path)
        elif file_extension == '.pdf':
            return process_pdf_file(file_path)
        elif file_extension == '.docx':
            return process_docx_file(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
            
    except Exception as e:
        raise Exception(f"Error processing file {file_path}: {str(e)}")

def process_txt_file(file_path: str) -> str:
    """Process text files"""
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def process_pdf_file(file_path: str) -> str:
    """Process PDF files"""
    text = ""
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
    return text

def process_docx_file(file_path: str) -> str:
    """Process DOCX files"""
    doc = docx.Document(file_path)
    text = ""
    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"
    return text