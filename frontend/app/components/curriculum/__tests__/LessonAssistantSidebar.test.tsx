                                                                                                                                                               
    // Copyright 2026 AlgoUniversity YC S21                                                                                                                       
    // SPDX-License-Identifier: Apache-2.0                                                                                                                        
                                                                                                                                                                  
    import { describe, it, expect, vi, beforeEach } from "vitest";                                                                                                
    import { render, screen, waitFor } from "@testing-library/react";                                                                                             
    import userEvent from "@testing-library/user-event";                                                                                                          
    import { LessonAssistantSidebar } from "~/components/curriculum/LessonAssistantSidebar";                                                                      
                                                                                                                                                                  
    vi.mock("~/lib/api", () => ({                                                                                                                                 
      api: {                                                                                                                                                      
        getLessonAssistantSuggestions: vi.fn(),                                                                                                                   
        askLessonAssistant: vi.fn(),                                                                                                                              
      },                                                                                                                                                          
    }));                                                                                                                                                          
                                                                                                                                                                  
    import { api } from "~/lib/api";                                                                                                                              
                                                                                                                                                                  
    describe("LessonAssistantSidebar", () => {                                                                                                                    
      beforeEach(() => {                                                                                                                                          
        vi.clearAllMocks();                                                                                                                                       
        // jsdom doesn't implement scrollIntoView                                                                                                                 
        Element.prototype.scrollIntoView = vi.fn();                                                                                                               
      });                                                                                                                                                         
                                                                                                                                                                  
      it("loads suggested questions and sends a question when clicked", async () => {                                                                             
        const user = userEvent.setup();                                                                                                                           
        vi.mocked(api.getLessonAssistantSuggestions).mockResolvedValue({                                                                                          
          lessonId: 10,                                                                                                                                           
          hasContext: true,                                                                                                                                       
          suggestedQuestions: ["Summarize this lesson.", "Explain consistent hashing."],                                                                          
        });                                                                                                                                                       
        vi.mocked(api.askLessonAssistant).mockResolvedValue({                                                                                                     
          answer: "Consistent hashing maps keys onto a hash ring.",                                                                                               
          followUpPrompts: ["What are virtual nodes?"],                                                                                                           
          mode: "llm",                                                                                                                                            
        });                                                                                                                                                       
                                                                                                                                                                  
        render(                                                                                                                                                   
          <LessonAssistantSidebar                                                                                                                                 
            lessonId={10}                                                                                                                                         
            lessonTitle="Consistent Hashing"                                                                                                                      
            isOpen={true}                                                                                                                                         
            onClose={vi.fn()}                                                                                                                                     
          />,                                                                                                                                                     
        );                                                                                                                                                        
                                                                                                                                                                  
        const suggestionButtons = await screen.findAllByRole("button", {                                                                                          
          name: "Explain consistent hashing.",                                                                                                                    
        });                                                                                                                                                       
        await user.click(suggestionButtons[0]);                                                                                                                   
                                                                                                                                                                  
        await waitFor(() => {                                                                                                                                     
          expect(api.askLessonAssistant).toHaveBeenCalledWith(10, "Explain consistent hashing.", []);                                                             
        });                                                                                                                                                       
                                                                                                                                                                  
        expect(                                                                                                                                                   
          (await screen.findAllByText("Consistent hashing maps keys onto a hash ring.")).length,                                                                  
        ).toBeGreaterThan(0);                                                                                                                                     
        expect(                                                                                                                                                   
          screen.getAllByRole("button", { name: "What are virtual nodes?" }).length,                                                                              
        ).toBeGreaterThan(0);                                                                                                                                     
      });                                                                                                                                                         
                                                                                                                                                                  
      it("submits a typed question and displays error if request fails", async () => {                                                                            
        const user = userEvent.setup();                                                                                                                           
        vi.mocked(api.getLessonAssistantSuggestions).mockResolvedValue({                                                                                          
          lessonId: 10,                                                                                                                                           
          hasContext: true,                                                                                                                                       
          suggestedQuestions: [],                                                                                                                                 
        });                                                                                                                                                       
        vi.mocked(api.askLessonAssistant).mockRejectedValue(new Error("Service unavailable"));                                                                    
                                                                                                                                                                  
        render(                                                                                                                                                   
          <LessonAssistantSidebar                                                                                                                                 
            lessonId={10}                                                                                                                                         
            lessonTitle="Consistent Hashing"                                                                                                                      
            isOpen={true}                                                                                                                                         
            onClose={vi.fn()}                                                                                                                                     
          />,                                                                                                                                                     
        );                                                                                                                                                        
                                                                                                                                                                  
        const inputs = await screen.findAllByLabelText("Ask a question about this lesson");                                                                       
        await user.type(inputs[0], "What is a ring?{enter}");                                                                                                     
                                                                                                                                                                  
        expect((await screen.findAllByRole("alert")).length).toBeGreaterThan(0);                                                                                  
      });                                                                                                                                                         
                                                                                                                                                                  
      it("calls onClose when the close button is clicked", async () => {                                                                                          
        const user = userEvent.setup();                                                                                                                           
        const onClose = vi.fn();                                                                                                                                  
        vi.mocked(api.getLessonAssistantSuggestions).mockResolvedValue({                                                                                          
          lessonId: 10,                                                                                                                                           
          hasContext: true,                                                                                                                                       
          suggestedQuestions: [],                                                                                                                                 
        });                                                                                                                                                       
                                                                                                                                                                  
        render(                                                                                                                                                   
          <LessonAssistantSidebar                                                                                                                                 
            lessonId={10}                                                                                                                                         
            lessonTitle="Consistent Hashing"                                                                                                                      
            isOpen={true}                                                                                                                                         
            onClose={onClose}                                                                                                                                     
          />,                                                                                                                                                     
        );                                                                                                                                                        
                                                                                                                                                                  
        const closeBtns = await screen.findAllByLabelText("Close AI assistant");                                                                                  
        await user.click(closeBtns[0]);                                                                                                                           
        expect(onClose).toHaveBeenCalledTimes(1);                                                                                                                 
      });                                                                                                                                                         
    });                           