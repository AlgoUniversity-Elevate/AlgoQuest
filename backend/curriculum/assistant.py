# Copyright 2026 AlgoUniversity YC S21                                                                                                                        
# SPDX-License-Identifier: Apache-2.0                                                                                                                         
                                                                                                                                                                
import json                                                                                                                                                   
import re                                                                                                                                                     
                                                                                                                                                                
from .transcripts import truncate_transcript                                                                                                                  
                                                                                                                                                                
MAX_QUESTION_CHARS = 1000                                                                                                                                     
MAX_HISTORY_TURNS = 6                                                                                                                                         
MAX_HISTORY_MSG_CHARS = 1000                                                                                                                                  
                                                                                                                                                                
_STOP_WORDS = {                                                                                                                                               
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'can', 'could', 'did',                                                                                   
    'do', 'does', 'for', 'from', 'how', 'i', 'in', 'is', 'it', 'me', 'my',                                                                                    
    'of', 'on', 'or', 'please', 'should', 'tell', 'that', 'the', 'their',                                                                                     
    'them', 'there', 'these', 'they', 'this', 'to', 'us', 'was', 'we',                                                                                        
    'were', 'what', 'when', 'where', 'which', 'who', 'why', 'will', 'with',                                                                                   
    'would', 'you', 'your',                                                                                                                                   
}                                                                                                                                                             
                                                                                                                                                                
                                                                                                                                                                
def build_lesson_context(lesson, transcript: str = '') -> tuple[str, bool]:                                                                                   
    """Assemble context strictly from the current lesson's notes, MCQs, and transcript.                                                                       
                                                                                                                                                                
    Returns `(context_text, has_real_content)`.                                                                                                               
    """                                                                                                                                                       
    context_parts = [f"Lesson Title: {lesson.title}"]                                                                                                         
                                                                                                                                                                
    if lesson.description and lesson.description.strip():                                                                                                     
        context_parts.append(f"Lesson Description:\n{lesson.description.strip()}")                                                                            
                                                                                                                                                                
    notes_titles = [note.title.strip() for note in lesson.notes.all() if note.title.strip()]                                                                  
    if notes_titles:                                                                                                                                          
        context_parts.append("Attached Notes:\n" + "\n".join(f"- {t}" for t in notes_titles))                                                                 
                                                                                                                                                                
    mcq_parts = []                                                                                                                                            
    for mcq in lesson.mcqs.all():                                                                                                                             
        entry = f"Q: {mcq.question}"                                                                                                                          
        if mcq.explanation:                                                                                                                                   
            entry += f"\nExplanation: {mcq.explanation}"                                                                                                      
        mcq_parts.append(entry)                                                                                                                               
    if mcq_parts:                                                                                                                                             
        context_parts.append("Lesson Practice Questions:\n" + "\n\n".join(mcq_parts))                                                                         
                                                                                                                                                                
    video = getattr(lesson, 'video', None)                                                                                                                    
    content_notes = video.content_notes.strip() if video and video.content_notes else ''                                                                      
    if content_notes:                                                                                                                                         
        context_parts.append(f"Video Content Notes:\n{content_notes}")                                                                                        
                                                                                                                                                                
    clean_transcript = transcript.strip() if transcript else ''                                                                                               
    if clean_transcript:                                                                                                                                      
        context_parts.append(f"Video Transcript:\n{truncate_transcript(clean_transcript)}")                                                                   
                                                                                                                                                                
    has_real_content = bool(                                                                                                                                  
        (lesson.description and lesson.description.strip())                                                                                                   
        or notes_titles                                                                                                                                       
        or mcq_parts                                                                                                                                          
        or content_notes                                                                                                                                      
        or clean_transcript                                                                                                                                   
    )                                                                                                                                                         
    return "\n\n".join(context_parts), has_real_content                                                                                                       
                                                                                                                                                                
                                                                                                                                                                
def _extract_topic_bullets(lesson) -> list[str]:                                                                                                              
    """Pull up to 3 topic bullet items from video.content_notes if present."""                                                                                
    video = getattr(lesson, 'video', None)                                                                                                                    
    content_notes = video.content_notes if video and video.content_notes else ''                                                                              
    topics = []                                                                                                                                               
    for raw_line in content_notes.splitlines():                                                                                                               
        line = raw_line.strip()                                                                                                                               
        if line.startswith(('-', '*', '•')):                                                                                                                  
            cleaned = line.lstrip('-*• ').strip()                                                                                                             
            # Keep the topic heading before any long colon explanation                                                                                        
            topic = cleaned.split(':', 1)[0].strip()                                                                                                          
            if 3 <= len(topic) <= 80:                                                                                                                         
                topics.append(topic)                                                                                                                          
        if len(topics) >= 3:                                                                                                                                  
            break                                                                                                                                             
    return topics                                                                                                                                             
                                                                                                                                                                
                                                                                                                                                                
def build_suggested_questions(lesson) -> list[str]:                                                                                                           
    """Generate 3-4 starter questions grounded in the current lesson (no LLM call)."""                                                                        
    title = lesson.title.strip()                                                                                                                              
    suggestions = [f"Summarize the key takeaways from \"{title}\"."]                                                                                          
                                                                                                                                                                
    topics = _extract_topic_bullets(lesson)                                                                                                                   
    if topics:                                                                                                                                                
        suggestions.append(f"Can you explain {topics[0]} based on this lesson?")                                                                              
        if len(topics) > 1:                                                                                                                                   
            suggestions.append(f"How does {topics[1]} connect to the rest of this lesson?")                                                                   
    else:                                                                                                                                                     
        suggestions.append(f"What are the most important concepts covered in \"{title}\"?")                                                                   
        suggestions.append("Can you walk through an example from this lesson's notes?")                                                                       
                                                                                                                                                                
    suggestions.append("What common mistakes or tricky points should I watch out for here?")                                                                  
    return suggestions[:4]                                                                                                                                    
                                                                                                                                                                
                                                                                                                                                                
def sanitize_history(raw_history) -> list[dict]:                                                                                                              
    """Keep only valid recent user/assistant turns within length bounds."""                                                                                   
    if not isinstance(raw_history, list):                                                                                                                     
        return []                                                                                                                                             
    cleaned = []                                                                                                                                              
    for item in raw_history[-MAX_HISTORY_TURNS:]:                                                                                                             
        if not isinstance(item, dict):                                                                                                                        
            continue                                                                                                                                          
        role = item.get('role')                                                                                                                               
        content = item.get('content')                                                                                                                         
        if role not in ('user', 'assistant') or not isinstance(content, str):                                                                                 
            continue                                                                                                                                          
        text = content.strip()[:MAX_HISTORY_MSG_CHARS]                                                                                                        
        if text:                                                                                                                                              
            cleaned.append({'role': role, 'content': text})                                                                                                   
    return cleaned                                                                                                                                            
                                                                                                                                                                
                                                                                                                                                                
def build_assistant_messages(context_text: str, question: str, history: list[dict] | None = None) -> list[dict]:                                              
    """Build chat completion messages with strict lesson-context grounding."""                                                                                
    system_prompt = (                                                                                                                                         
        "You are AlgoQuest's AI Lesson Assistant. Answer the student's question using ONLY "                                                                  
        "the current lesson's notes, description, practice questions, and transcript provided below.\n\n"                                                     
        "STRICT RULES:\n"                                                                                                                                     
        "1. NEVER use outside knowledge that is not supported by the lesson context.\n"                                                                       
        "2. If the student asks something not covered in the lesson context, politely say: "                                                                  
        "\"I can only answer questions based on this lesson's notes and transcript, and that topic isn't covered here.\" "                                    
        "and suggest related questions from this lesson instead.\n"                                                                                           
        "3. Keep answers concise, clear, and helpful for self-paced learning (use short paragraphs or bullet points).\n"                                      
        "4. Return ONLY a valid JSON object matching this exact schema:\n"                                                                                    
        "{\n"                                                                                                                                                 
        "  \"answer\": \"Your markdown-formatted answer grounded strictly in the lesson\",\n"                                                                 
        "  \"followUpPrompts\": [\"Follow-up question 1\", \"Follow-up question 2\", \"Follow-up question 3\"]\n"                                             
        "}\n"                                                                                                                                                 
        "Each follow-up prompt must be a short, relevant next question answerable from this lesson.\n\n"                                                      
        f"--- CURRENT LESSON CONTEXT ---\n{context_text}\n--- END LESSON CONTEXT ---"                                                                         
    )                                                                                                                                                         
                                                                                                                                                                
    messages = [{'role': 'system', 'content': system_prompt}]                                                                                                 
    if history:                                                                                                                                               
        messages.extend(history)                                                                                                                              
    messages.append({'role': 'user', 'content': question})                                                                                                    
    return messages                                                                                                                                           
                                                                                                                                                                
                                                                                                                                                                
def _default_follow_ups(lesson_title: str) -> list[str]:                                                                                                      
    return [                                                                                                                                                  
        f"Give me a quick recap of \"{lesson_title}\".",                                                                                                      
        "Can you break down the main concept step by step?",                                                                                                  
        "What should I review again from this lesson?",                                                                                                       
    ]                                                                                                                                                         
                                                                                                                                                                
                                                                                                                                                                
def parse_assistant_reply(raw_reply: str, lesson_title: str) -> tuple[str, list[str]]:                                                                        
    """Parse JSON `{answer, followUpPrompts}` from LLM output with graceful prose fallback."""                                                                
    cleaned = (raw_reply or '').strip()                                                                                                                       
    if not cleaned:                                                                                                                                           
        raise ValueError("Empty AI reply")                                                                                                                    
                                                                                                                                                                
    candidate = cleaned                                                                                                                                       
    fence_match = re.search(r'```(?:json)?\s*(.*?)\s*```', cleaned, re.DOTALL)                                                                                
    if fence_match:                                                                                                                                           
        candidate = fence_match.group(1).strip()                                                                                                              
    else:                                                                                                                                                     
        start = candidate.find('{')                                                                                                                           
        end = candidate.rfind('}')                                                                                                                            
        if start != -1 and end > start:                                                                                                                       
            candidate = candidate[start:end + 1]                                                                                                              
                                                                                                                                                                
    try:                                                                                                                                                      
        parsed = json.loads(candidate, strict=False)                                                                                                          
        if isinstance(parsed, dict) and isinstance(parsed.get('answer'), str) and parsed['answer'].strip():                                                   
            answer = parsed['answer'].strip()                                                                                                                 
            raw_follow_ups = parsed.get('followUpPrompts') or parsed.get('follow_up_prompts') or []                                                           
            follow_ups = [                                                                                                                                    
                str(item).strip()                                                                                                                             
                for item in raw_follow_ups                                                                                                                    
                if isinstance(item, str) and item.strip()                                                                                                     
            ][:3]                                                                                                                                             
            return answer, (follow_ups or _default_follow_ups(lesson_title))                                                                                  
    except (ValueError, TypeError):                                                                                                                           
        pass                                                                                                                                                  
                                                                                                                                                                
    # If the model replied in plain prose instead of JSON, return it cleanly instead of failing.                                                              
    return cleaned, _default_follow_ups(lesson_title)                                                                                                         
                                                                                                                                                                
                                                                                                                                                                
def _tokenize(text: str) -> set[str]:                                                                                                                         
    return {                                                                                                                                                  
        tok for tok in re.findall(r'[a-z0-9]+', text.lower())                                                                                                 
        if len(tok) > 2 and tok not in _STOP_WORDS                                                                                                            
    }                                                                                                                                                         
                                                                                                                                                                
                                                                                                                                                                
def extractive_fallback_answer(context_text: str, question: str, lesson_title: str) -> tuple[str, list[str]]:                                                 
    """Zero-key fallback: answers strictly from matching sentences in the lesson notes/transcript."""                                                         
    # Strip section headers and split into readable chunks/sentences                                                                                          
    raw_lines = [                                                                                                                                             
        line.strip()                                                                                                                                          
        for line in context_text.splitlines()                                                                                                                 
        if line.strip() and not line.strip().endswith(':') and not line.strip().startswith('Lesson Title:')                                                   
    ]                                                                                                                                                         
    sentences = []                                                                                                                                            
    for line in raw_lines:                                                                                                                                    
        parts = re.split(r'(?<=[.!?])\s+', line)                                                                                                              
        for part in parts:                                                                                                                                    
            part = part.strip().lstrip('-*• ')                                                                                                                
            if len(part) >= 15:                                                                                                                               
                sentences.append(part)                                                                                                                        
                                                                                                                                                                
    if not sentences:                                                                                                                                         
        return (                                                                                                                                              
            "I couldn't find enough detailed notes or transcript text in this lesson to answer that.",                                                        
            _default_follow_ups(lesson_title),                                                                                                                
        )                                                                                                                                                     
                                                                                                                                                                
    q_lower = question.lower()                                                                                                                                
    if any(word in q_lower for word in ('summarize', 'summary', 'takeaway', 'overview', 'recap', 'key')):                                                     
        top = sentences[:4]                                                                                                                                   
        bullets = "\n".join(f"- {s}" for s in top)                                                                                                            
        return (                                                                                                                                              
            f"Here are the key points from **{lesson_title}**:\n\n{bullets}",                                                                                 
            _default_follow_ups(lesson_title),                                                                                                                
        )                                                                                                                                                     
                                                                                                                                                                
    q_tokens = _tokenize(question)                                                                                                                            
    scored = []                                                                                                                                               
    for idx, sent in enumerate(sentences):                                                                                                                    
        overlap = len(q_tokens & _tokenize(sent))                                                                                                             
        if overlap > 0:                                                                                                                                       
            scored.append((overlap, -idx, sent))                                                                                                              
                                                                                                                                                                
    if not scored:                                                                                                                                            
        return (                                                                                                                                              
            "I can only answer questions based on this lesson's notes and transcript, "                                                                       
            "and that topic doesn't appear to be covered in this lesson.",                                                                                    
            _default_follow_ups(lesson_title),                                                                                                                
        )                                                                                                                                                     
                                                                                                                                                                
    scored.sort(reverse=True)                                                                                                                                 
    best_sentences = [item[2] for item in scored[:3]]                                                                                                         
    bullets = "\n".join(f"- {s}" for s in best_sentences)                                                                                                     
    return (                                                                                                                                                  
        f"Based on this lesson's notes and transcript:\n\n{bullets}",                                                                                         
        _default_follow_ups(lesson_title),                                                                                                                    
    )                           