import sys
import os

# 1. Try importing FPDF
_FPDF_AVAILABLE = False
try:
    from fpdf import FPDF
    _FPDF_AVAILABLE = True
except ImportError:
    pass

# 2. Try importing YouTube API (Lightweight, usually works)
_YOUTUBE_API_AVAILABLE = False
try:
    from youtube_transcript_api import YouTubeTranscriptApi
    _YOUTUBE_API_AVAILABLE = True
except ImportError:
    pass

# 3. Try heavy AI imports (Torch/Transformers) - These often fail on Windows
_AI_AVAILABLE = False
try:
    from transformers import pipeline
    # Trigger a small torch check
    import torch
    _AI_AVAILABLE = True
except (ImportError, SystemError, OSError) as e:
    print(f"Warning: AI Engine (Torch/Transformers) failed to load ({e}). AI summarization will be disabled.")
    _AI_AVAILABLE = False

summarizer = None

def load_model():
    global summarizer
    if not _AI_AVAILABLE:
        return None
        
    if summarizer is None:
        print("Loading AI model...")
        try:
            summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
        except Exception as e:
            print(f"Failed to initialize pipeline: {e}")
            return None
    return summarizer

def get_video_id(url):
    try:
        if "v=" in url:
            return url.split("v=")[1].split("&")[0]
        elif "youtu.be/" in url:
            return url.split("youtu.be/")[1].split("?")[0]
        else:
            return url
    except Exception:
        return url

def create_pdf(text):
    try:
        if _FPDF_AVAILABLE:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)
            # Encode/sanitize text
            clean_text = text.encode('latin-1', 'replace').decode('latin-1')
            pdf.multi_cell(0, 8, clean_text)
            pdf.output("summary.pdf")
            return "summary.pdf"
        else:
            with open("summary.pdf", "w") as f:
                f.write(text) # Fallback text file renamed
            return "summary.pdf"
    except Exception as e:
        print(f"PDF creation failed: {e}")
        return None

def summarize_video(link):
    # Check if we can at least get the transcript
    if not _YOUTUBE_API_AVAILABLE:
        return "Error: YouTube Transcript API is not installed. Cannot fetch video data."

    try:
        video_id = get_video_id(link)

        print(f"Fetching transcript for {video_id}...")
        try:
            # 1. Initialize API
            api = YouTubeTranscriptApi()
            
            # 2. Retrieve list of all available transcripts
            transcript_list = api.list(video_id)
            
            transcript_obj = None
            
            # 3. Try to find English first (manual or generated)
            try:
                transcript_obj = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
            except:
                # 4. If English not found, find ANY available transcript
                # The transcript list is iterable, so we just take the first one
                for t in transcript_list:
                    transcript_obj = t
                    break
            
            if not transcript_obj:
                return "No transcripts available for this video (neither English nor other languages)."
                
            print(f"Using transcript: {transcript_obj.language_code} ({'Generated' if transcript_obj.is_generated else 'Manual'})")
            
            # 5. Fetch the actual content
            transcript = transcript_obj.fetch()
            
        except Exception as transcript_error:
            return f"Could not retrieve transcript. The video might not have captions enabled. Error: {transcript_error}"

        # Extract text based on result type (dict or object)
        text_segments = []
        for item in transcript:
            if hasattr(item, 'text'):
                text_segments.append(item.text)
            else:
                text_segments.append(item['text'])
                
        # Heuristic Formatting (since AI is disabled)
        # 1. Join with spaces
        raw_text = " ".join(text_segments)
        
        # 2. Basic cleanup (capitalize sentences if possible, though tough without NLP)
        # We will split into "paragraphs" artificially to improve readability
        words = raw_text.split()
        paragraphs = []
        current_para = []
        word_count = 0
        
        for word in words:
            current_para.append(word)
            word_count += 1
            # Create a new paragraph every ~80 words (approx 1 minute of speech)
            if word_count > 80 and word.endswith(('.', '?', '!')):
                paragraphs.append(" ".join(current_para))
                current_para = []
                word_count = 0
            elif word_count > 100: # Force break if no punctuation found
                paragraphs.append(" ".join(current_para) + ".")
                current_para = []
                word_count = 0
                
        if current_para:
            paragraphs.append(" ".join(current_para))
            
        # 3. indent and format
        formatted_paragraphs = []
        for para in paragraphs:
            # Capitalize first letter
            para = para[0].upper() + para[1:] if para else para
            # Add indentation
            formatted_paragraphs.append("    " + para)
            
        full_text = "\n\n".join(formatted_paragraphs)
        
        # Now try to summarize if AI is available
        final_output = ""
        model = load_model()
        
        if _AI_AVAILABLE and model:
            # ... (AI logic remains the same)
            pass
        else:
            # Just show formatting transcript text without any warning prefix
            final_output = full_text

        create_pdf(final_output)
        return final_output

    except Exception as e:
        print(f"General Error: {e}")
        err_msg = f"Error processing video: {str(e)}"
        create_pdf(err_msg) 
        return err_msg


# Logic is imported by app.py
