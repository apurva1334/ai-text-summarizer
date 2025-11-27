import spacy
import nltk
from transformers import pipeline
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lex_rank import LexRankSummarizer
from sumy.summarizers.lsa import LsaSummarizer
import re
import time
from typing import Tuple, Dict
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

class TextSummarizer:
    def __init__(self):
        self.nlp = None
        self.abstractive_summarizer = None
        self._setup_models()
    
    def _setup_models(self):
        """Initialize NLP models"""
        try:
            # Load spaCy model
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.info("Downloading spaCy model...")
                # If model not found, download it
                import subprocess
                import sys
                subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
                self.nlp = spacy.load("en_core_web_sm")
            
            # Initialize abstractive summarizer (but don't load until needed)
            self.abstractive_summarizer_available = False
            logger.info("Models initialized successfully")
            
        except Exception as e:
            logger.warning(f"Model initialization had issues: {e}")
    
    def _get_abstractive_summarizer(self):
        """Lazy loading of abstractive summarizer"""
        if not hasattr(self, '_abstractive_summarizer'):
            try:
                self._abstractive_summarizer = pipeline(
                    "summarization",
                    model="facebook/bart-large-cnn",
                    tokenizer="facebook/bart-large-cnn",
                    framework="pt"
                )
                self.abstractive_summarizer_available = True
            except Exception as e:
                logger.warning(f"Abstractive summarizer failed to load: {e}")
                self._abstractive_summarizer = None
                self.abstractive_summarizer_available = False
        return self._abstractive_summarizer
    
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess text"""
        if not text or not text.strip():
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:]', '', text)
        return text.strip()
    
    def extractive_summarize(self, text: str, target_length: int = 150) -> str:
        """Extractive summarization using TextRank-like approach"""
        if not text.strip():
            return "No text to summarize."
            
        if not self.nlp:
            return self.fallback_summarize(text, target_length)
        
        try:
            # Preprocess text
            text = self.preprocess_text(text)
            doc = self.nlp(text)
            
            # Calculate sentence scores based on word frequency and position
            word_freq = {}
            for token in doc:
                if not token.is_stop and not token.is_punct and token.is_alpha:
                    word_freq[token.lemma_.lower()] = word_freq.get(token.lemma_.lower(), 0) + 1
            
            # Score sentences
            sentence_scores = []
            sentences = list(doc.sents)
            
            if not sentences:
                return self.fallback_summarize(text, target_length)
            
            for i, sentence in enumerate(sentences):
                score = 0
                # Position bonus (first sentences are often important)
                position_weight = 1.0 / (i + 1)
                
                for token in sentence:
                    if not token.is_stop and not token.is_punct and token.is_alpha:
                        score += word_freq.get(token.lemma_.lower(), 0)
                
                # Normalize by sentence length and add position weight
                if len(sentence) > 0:
                    score = score / len(sentence) + position_weight
                sentence_scores.append((sentence.text, score))
            
            # Sort sentences by score
            sentence_scores.sort(key=lambda x: x[1], reverse=True)
            
            # Select top sentences until we reach target length
            selected_sentences = []
            current_length = 0
            
            for sentence, score in sentence_scores:
                sentence_word_count = len(sentence.split())
                if current_length + sentence_word_count <= target_length:
                    selected_sentences.append(sentence)
                    current_length += sentence_word_count
                else:
                    break
            
            # If no sentences selected, take top 3
            if not selected_sentences:
                selected_sentences = [sentence for sentence, _ in sentence_scores[:3]]
            
            # Return sentences in original order
            selected_sentences_ordered = []
            for sentence in sentences:
                if sentence.text in selected_sentences:
                    selected_sentences_ordered.append(sentence.text)
            
            result = ' '.join(selected_sentences_ordered)
            return result if result.strip() else self.fallback_summarize(text, target_length)
            
        except Exception as e:
            logger.error(f"Extractive summarization failed: {e}")
            return self.fallback_summarize(text, target_length)
    
    def abstractive_summarize(self, text: str, target_length: int = 150) -> str:
        """Abstractive summarization using transformers"""
        try:
            summarizer = self._get_abstractive_summarizer()
            
            if not summarizer:
                logger.info("Falling back to extractive summarization")
                return self.extractive_summarize(text, target_length)
            
            # Preprocess and truncate if too long
            text = self.preprocess_text(text)
            words = text.split()
            
            if len(words) > 1024:
                text = ' '.join(words[:1024])
                logger.info("Text truncated to 1024 words for abstractive summarization")
            
            # Calculate appropriate lengths
            max_length = min(target_length + 50, 200)
            min_length = max(target_length - 50, 30)
            
            summary = summarizer(
                text,
                max_length=max_length,
                min_length=min_length,
                do_sample=False,
                clean_up_tokenization_spaces=True
            )
            
            return summary[0]['summary_text']
            
        except Exception as e:
            logger.warning(f"Abstractive summarization failed, falling back to extractive: {e}")
            return self.extractive_summarize(text, target_length)
    
    def fallback_summarize(self, text: str, target_length: int = 150) -> str:
        """Fallback summarization using Sumy"""
        try:
            text = self.preprocess_text(text)
            parser = PlaintextParser.from_string(text, Tokenizer("english"))
            summarizer = LexRankSummarizer()
            
            # Calculate how many sentences we need
            words = text.split()
            avg_sentence_length = max(10, len(words) // max(1, text.count('.') + text.count('!') + text.count('?')))
            num_sentences = max(1, target_length // avg_sentence_length)
            
            summary_sentences = summarizer(parser.document, num_sentences)
            result = ' '.join(str(sentence) for sentence in summary_sentences)
            return result if result.strip() else ' '.join(words[:target_length])
            
        except Exception as e:
            logger.error(f"Fallback summarization failed: {e}")
            # Ultimate fallback: first n words
            words = text.split()
            return ' '.join(words[:target_length])
    
    def calculate_stats(self, original_text: str, summary_text: str) -> Dict:
        """Calculate text statistics"""
        original_words = len(original_text.split())
        summary_words = len(summary_text.split())
        
        if original_words > 0:
            reduction_percentage = round(((original_words - summary_words) / original_words) * 100, 1)
        else:
            reduction_percentage = 0
        
        return {
            "original_words": original_words,
            "summary_words": summary_words,
            "reduction_percentage": reduction_percentage
        }

# Global summarizer instance
_summarizer = None

def get_summarizer():
    global _summarizer
    if _summarizer is None:
        _summarizer = TextSummarizer()
    return _summarizer

def summarize_text(text: str, summary_type: str, target_length: int) -> Tuple[str, Dict, float]:
    """
    Main function to summarize text
    Returns: (summary, statistics, processing_time)
    """
    start_time = time.time()
    
    summarizer = get_summarizer()
    
    # Choose summarization method
    if summary_type == "Abstractive (AI Generated)":
        summary = summarizer.abstractive_summarize(text, target_length)
    else:  # Extractive
        summary = summarizer.extractive_summarize(text, target_length)
    
    processing_time = time.time() - start_time
    
    # Calculate statistics
    stats = summarizer.calculate_stats(text, summary)
    
    return summary, stats, processing_time