 // Copyright 2026 AlgoUniversity YC S21                                                                                                                       
    // SPDX-License-Identifier: Apache-2.0                                                                                                                        
                                                                                                                                                                  
    import { useEffect, useRef, useState } from "react";                                                                                                          
    import { AnimatePresence, motion } from "motion/react";                                                                                                       
    import { Sparkles, Send, X, Loader2, RotateCcw, AlertCircle, BookOpen } from "lucide-react";                                                                  
    import { api, type LessonAssistantMessage } from "~/lib/api";                                                                                                 
    import { Markdown } from "~/components/ctf/Markdown";                                                                                                         
                                                                                                                                                                  
    interface ChatEntry extends LessonAssistantMessage {                                                                                                          
      id: string;                                                                                                                                                 
      followUpPrompts?: string[];                                                                                                                                 
      mode?: "llm" | "extractive";                                                                                                                                
    }                                                                                                                                                             
                                                                                                                                                                  
    interface LessonAssistantSidebarProps {                                                                                                                       
      lessonId: number;                                                                                                                                           
      lessonTitle: string;                                                                                                                                        
      isOpen: boolean;                                                                                                                                            
      onClose: () => void;                                                                                                                                        
    }                                                                                                                                                             
                                                                                                                                                                  
    export function LessonAssistantSidebar({                                                                                                                      
      lessonId,                                                                                                                                                   
      lessonTitle,                                                                                                                                                
      isOpen,                                                                                                                                                     
      onClose,                                                                                                                                                    
    }: LessonAssistantSidebarProps) {                                                                                                                             
      const [messages, setMessages] = useState<ChatEntry[]>([]);                                                                                                  
      const [input, setInput] = useState("");                                                                                                                     
      const [isSending, setIsSending] = useState(false);                                                                                                          
      const [error, setError] = useState<string | null>(null);                                                                                                    
      const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>([]);                                                                                 
      const [hasContext, setHasContext] = useState(true);                                                                                                         
      const [loadingSuggestions, setLoadingSuggestions] = useState(false);                                                                                        
                                                                                                                                                                  
      const messagesEndRef = useRef<HTMLDivElement>(null);                                                                                                        
                                                                                                                                                                  
      // Reset chat and load starter questions whenever the student switches lessons                                                                              
      useEffect(() => {                                                                                                                                           
        setMessages([]);                                                                                                                                          
        setInput("");                                                                                                                                             
        setError(null);                                                                                                                                           
        setSuggestedQuestions([]);                                                                                                                                
        setHasContext(true);                                                                                                                                      
      }, [lessonId]);                                                                                                                                             
                                                                                                                                                                  
      useEffect(() => {                                                                                                                                           
        if (!isOpen) return;                                                                                                                                      
        let cancelled = false;                                                                                                                                    
        setLoadingSuggestions(true);                                                                                                                              
                                                                                                                                                                  
        api                                                                                                                                                       
          .getLessonAssistantSuggestions(lessonId)                                                                                                                
          .then((res) => {                                                                                                                                        
            if (cancelled) return;                                                                                                                                
            setHasContext(res.hasContext);                                                                                                                        
            setSuggestedQuestions(res.suggestedQuestions);                                                                                                        
          })                                                                                                                                                      
          .catch(() => {                                                                                                                                          
            if (cancelled) return;                                                                                                                                
            setSuggestedQuestions([                                                                                                                               
              `Summarize the key takeaways from "${lessonTitle}".`,                                                                                               
              "What are the core concepts covered in this lesson?",                                                                                               
            ]);                                                                                                                                                   
          })                                                                                                                                                      
          .finally(() => {                                                                                                                                        
            if (!cancelled) setLoadingSuggestions(false);                                                                                                         
          });                                                                                                                                                     
                                                                                                                                                                  
        return () => {                                                                                                                                            
          cancelled = true;                                                                                                                                       
        };                                                                                                                                                        
      }, [lessonId, lessonTitle, isOpen]);                                                                                                                        
                                                                                                                                                                  
      useEffect(() => {                                                                                                                                           
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });                                                                                           
      }, [messages, isSending]);                                                                                                                                  
                                                                                                                                                                  
      const sendQuestion = async (rawText: string) => {                                                                                                           
        const question = rawText.trim();                                                                                                                          
        if (!question || isSending || !hasContext) return;                                                                                                        
                                                                                                                                                                  
        const history: LessonAssistantMessage[] = messages.map(({ role, content }) => ({                                                                          
          role,                                                                                                                                                   
          content,                                                                                                                                                
        }));                                                                                                                                                      
                                                                                                                                                                  
        const userMsg: ChatEntry = {                                                                                                                              
          id: `user-${Date.now()}`,                                                                                                                               
          role: "user",                                                                                                                                           
          content: question,                                                                                                                                      
        };                                                                                                                                                        
                                                                                                                                                                  
        setMessages((prev) => [...prev, userMsg]);                                                                                                                
        setInput("");                                                                                                                                             
        setError(null);                                                                                                                                           
        setIsSending(true);                                                                                                                                       
                                                                                                                                                                  
        try {                                                                                                                                                     
          const res = await api.askLessonAssistant(lessonId, question, history);                                                                                  
          const assistantMsg: ChatEntry = {                                                                                                                       
            id: `assistant-${Date.now()}`,                                                                                                                        
            role: "assistant",                                                                                                                                    
            content: res.answer,                                                                                                                                  
            followUpPrompts: res.followUpPrompts,                                                                                                                 
            mode: res.mode,                                                                                                                                       
          };                                                                                                                                                      
          setMessages((prev) => [...prev, assistantMsg]);                                                                                                         
        } catch (err) {                                                                                                                                           
          setError(err instanceof Error ? err.message : "Failed to get a response. Please try again.");                                                           
        } finally {                                                                                                                                               
          setIsSending(false);                                                                                                                                    
        }                                                                                                                                                         
      };                                                                                                                                                          
                                                                                                                                                                  
      const handleSubmit = (e: React.FormEvent) => {                                                                                                              
        e.preventDefault();                                                                                                                                       
        sendQuestion(input);                                                                                                                                      
      };                                                                                                                                                          
                                                                                                                                                                  
      const handleClear = () => {                                                                                                                                 
        setMessages([]);                                                                                                                                          
        setError(null);                                                                                                                                           
      };                                                                                                                                                          
                                                                                                                                                                  
      const panelBody = (                                                                                                                                         
        <div className="h-full flex flex-col bg-surface-1 select-text">                                                                                           
          {/* Header */}                                                                                                                                          
          <div className="flex items-start justify-between gap-2 px-4 py-3 border-b border-border shrink-0">                                                      
            <div className="min-w-0">                                                                                                                             
              <div className="flex items-center gap-2">                                                                                                           
                <Sparkles className="w-4 h-4 text-primary shrink-0" />                                                                                            
                <h2 className="text-sm font-semibold text-foreground truncate">                                                                                   
                  AI Lesson Assistant                                                                                                                             
                </h2>                                                                                                                                             
              </div>                                                                                                                                              
              <p className="text-xs text-muted mt-0.5 truncate" title={lessonTitle}>                                                                              
                Context: {lessonTitle}                                                                                                                            
              </p>                                                                                                                                                
            </div>                                                                                                                                                
                                                                                                                                                                  
            <div className="flex items-center gap-1 shrink-0">                                                                                                    
              {messages.length > 0 && (                                                                                                                           
                <button                                                                                                                                           
                  type="button"                                                                                                                                   
                  onClick={handleClear}                                                                                                                           
                  aria-label="Clear conversation"                                                                                                                 
                  title="Clear conversation"                                                                                                                      
                  className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"                                              
                >                                                                                                                                                 
                  <RotateCcw className="w-4 h-4" />                                                                                                               
                </button>                                                                                                                                         
              )}                                                                                                                                                  
              <button                                                                                                                                             
                type="button"                                                                                                                                     
                onClick={onClose}                                                                                                                                 
                aria-label="Close AI assistant"                                                                                                                   
                title="Collapse sidebar"                                                                                                                          
                className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"                                                
              >                                                                                                                                                   
                <X className="w-4 h-4" />                                                                                                                         
              </button>                                                                                                                                           
            </div>                                                                                                                                                
          </div>                                                                                                                                                  
                                                                                                                                                                  
          {/* Messages / Starter State */}                                                                                                                        
          <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">                                                                                            
            {!hasContext ? (                                                                                                                                      
              <div className="rounded-xl border border-border bg-surface-2 p-4 text-center space-y-2">                                                            
                <BookOpen className="w-6 h-6 text-muted mx-auto" />                                                                                               
                <p className="text-sm font-medium text-foreground">No lesson notes or transcript yet</p>                                                          
                <p className="text-xs text-muted">                                                                                                                
                  This assistant only answers from the current lesson&apos;s notes and transcript.                                                                
                </p>                                                                                                                                              
              </div>                                                                                                                                              
            ) : messages.length === 0 ? (                                                                                                                         
              <div className="space-y-4">                                                                                                                         
                <div className="rounded-xl border border-border bg-surface-2 p-3.5 text-xs text-muted leading-relaxed">                                           
                  Ask anything about <span className="font-medium text-foreground">{lessonTitle}</span>.                                                          
                  Answers are strictly grounded in this lesson&apos;s notes and transcript.                                                                       
                </div>                                                                                                                                            
                                                                                                                                                                  
                <div className="space-y-2">                                                                                                                       
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted">                                                                       
                    Suggested questions                                                                                                                           
                  </p>                                                                                                                                            
                  {loadingSuggestions ? (                                                                                                                         
                    <div className="flex items-center gap-2 text-xs text-muted py-2">                                                                             
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />                                                                                            
                      Loading suggestions...                                                                                                                      
                    </div>                                                                                                                                        
                  ) : (                                                                                                                                           
                    <div className="flex flex-col gap-2">                                                                                                         
                      {suggestedQuestions.map((q) => (                                                                                                            
                        <button                                                                                                                                   
                          key={q}                                                                                                                                 
                          type="button"                                                                                                                           
                          onClick={() => sendQuestion(q)}                                                                                                         
                          disabled={isSending}                                                                                                                    
                          className="text-left text-xs px-3 py-2.5 rounded-lg border border-border bg-surface-2 hover:border-primary/40 hover:bg-surface-3        
                          text-foreground transition-colors disabled:opacity-50"                                                                                  
                        >                                                                                                                                         
                          {q}                                                                                                                                     
                        </button>                                                                                                                                 
                      ))}                                                                                                                                         
                    </div>                                                                                                                                        
                  )}                                                                                                                                              
                </div>                                                                                                                                            
              </div>                                                                                                                                              
            ) : (                                                                                                                                                 
              messages.map((msg, idx) => {                                                                                                                        
                const isLatestAssistant =                                                                                                                         
                  msg.role === "assistant" && idx === messages.length - 1 && !isSending;                                                                          
                                                                                                                                                                  
                return (                                                                                                                                          
                  <div key={msg.id} className="space-y-2">                                                                                                        
                    <div                                                                                                                                          
                      className={                                                                                                                                 
                        msg.role === "user"                                                                                                                       
                          ? "ml-8 rounded-xl bg-primary text-primary-foreground px-3.5 py-2.5 text-sm"                                                            
                          : "mr-2 rounded-xl border border-border bg-surface-2 px-3.5 py-3"                                                                       
                      }                                                                                                                                           
                    >                                                                                                                                             
                      {msg.role === "user" ? (                                                                                                                    
                        <p className="whitespace-pre-wrap break-words">{msg.content}</p>                                                                          
                      ) : (                                                                                                                                       
                        <div className="space-y-2">                                                                                                               
                          <Markdown text={msg.content} className="text-foreground" />                                                                             
                          {msg.mode === "extractive" && (                                                                                                         
                            <p className="text-[11px] text-muted border-t border-border pt-1.5">                                                                  
                              Answered directly from lesson notes (offline mode)                                                                                  
                            </p>                                                                                                                                  
                          )}                                                                                                                                      
                        </div>                                                                                                                                    
                      )}                                                                                                                                          
                    </div>                                                                                                                                        
                                                                                                                                                                  
                    {isLatestAssistant && msg.followUpPrompts && msg.followUpPrompts.length > 0 && (                                                              
                      <div className="space-y-1.5 pt-1">                                                                                                          
                        <p className="text-[11px] font-medium text-muted">Follow-up prompts</p>                                                                   
                        <div className="flex flex-wrap gap-1.5">                                                                                                  
                          {msg.followUpPrompts.map((prompt) => (                                                                                                  
                            <button                                                                                                                               
                              key={prompt}                                                                                                                        
                              type="button"                                                                                                                       
                              onClick={() => sendQuestion(prompt)}                                                                                                
                              className="text-left text-xs px-2.5 py-1.5 rounded-lg border border-border bg-surface-2 hover:border-primary/40 hover:bg-surface-3  
                              text-foreground transition-colors"                                                                                                  
                            >                                                                                                                                     
                              {prompt}                                                                                                                            
                            </button>                                                                                                                             
                          ))}                                                                                                                                     
                        </div>                                                                                                                                    
                      </div>                                                                                                                                      
                    )}                                                                                                                                            
                  </div>                                                                                                                                          
                );                                                                                                                                                
              })                                                                                                                                                  
            )}                                                                                                                                                    
                                                                                                                                                                  
            {isSending && (                                                                                                                                       
              <div className="mr-8 rounded-xl border border-border bg-surface-2 px-3.5 py-2.5 flex items-center gap-2 text-xs text-muted">                        
                <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" />                                                                                     
                Thinking from lesson context...                                                                                                                   
              </div>                                                                                                                                              
            )}                                                                                                                                                    
                                                                                                                                                                  
            {error && (                                                                                                                                           
              <div                                                                                                                                                
                role="alert"                                                                                                                                      
                className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-500 flex items-start gap-2"                               
              >                                                                                                                                                   
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />                                                                                               
                <span>{error}</span>                                                                                                                              
              </div>                                                                                                                                              
            )}                                                                                                                                                    
                                                                                                                                                                  
            <div ref={messagesEndRef} />                                                                                                                          
          </div>                                                                                                                                                  
                                                                                                                                                                  
          {/* Input Composer */}                                                                                                                                  
          <form                                                                                                                                                   
            onSubmit={handleSubmit}                                                                                                                               
            className="p-3 border-t border-border bg-surface-1 shrink-0"                                                                                          
          >                                                                                                                                                       
            <div className="flex items-end gap-2">                                                                                                                
              <input                                                                                                                                              
                type="text"                                                                                                                                       
                value={input}                                                                                                                                     
                onChange={(e) => setInput(e.target.value)}                                                                                                        
                placeholder={hasContext ? "Ask about this lesson..." : "No lesson context available"}                                                             
                disabled={isSending || !hasContext}                                                                                                               
                aria-label="Ask a question about this lesson"                                                                                                     
                className="flex-1 rounded-lg border border-border bg-surface-2 px-3 py-2 text-sm text-foreground placeholder:text-muted focus:outline-none        
                focus:ring-2 focus:ring-primary/50 disabled:opacity-50"                                                                                           
              />                                                                                                                                                  
              <button                                                                                                                                             
                type="submit"                                                                                                                                     
                disabled={isSending || !hasContext || !input.trim()}                                                                                              
                aria-label="Send question"                                                                                                                        
                className="p-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed
                shrink-0"                                                                                                                                         
              >                                                                                                                                                   
                <Send className="w-4 h-4" />                                                                                                                      
              </button>                                                                                                                                           
            </div>                                                                                                                                                
          </form>                                                                                                                                                 
        </div>                                                                                                                                                    
      );                                                                                                                                                          
                                                                                                                                                                  
      return (                                                                                                                                                    
        <>                                                                                                                                                        
          {/* Desktop collapsible right sidebar */}                                                                                                               
          <AnimatePresence initial={false}>                                                                                                                       
            {isOpen && (                                                                                                                                          
              <motion.aside                                                                                                                                       
                key="ai-assistant-desktop"                                                                                                                        
                initial={{ opacity: 0, x: 40 }}                                                                                                                   
                animate={{ opacity: 1, x: 0 }}                                                                                                                    
                exit={{ opacity: 0, x: 40 }}                                                                                                                      
                transition={{ duration: 0.24 }}                                                                                                                   
                aria-label="AI Lesson Assistant"                                                                                                                  
                className="hidden lg:flex w-96 shrink-0 border-l border-border overflow-hidden"                                                                   
              >                                                                                                                                                   
                {panelBody}                                                                                                                                       
              </motion.aside>                                                                                                                                     
            )}                                                                                                                                                    
          </AnimatePresence>                                                                                                                                      
                                                                                                                                                                  
          {/* Mobile slide-over drawer */}                                                                                                                        
          {isOpen && (                                                                                                                                            
            <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-label="AI Lesson Assistant">                                                         
              <div className="absolute inset-0 bg-black/60" onClick={onClose} />                                                                                  
              <div className="absolute right-0 top-0 bottom-0 w-96 max-w-[90vw] bg-surface-1 shadow-2xl border-l border-border">                                  
                {panelBody}                                                                                                                                       
              </div>                                                                                                                                              
            </div>                                                                                                                                                
          )}                                                                                                                                                      
        </>                                                                                                                                                       
      );                                                                                                                                                          
    }             