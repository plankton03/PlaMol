import React, { useState, useEffect, useRef } from 'react';
import { PromptHistory, AgentMode } from './types';
import { api } from './services/api';
import Sidebar from './components/Sidebar';
import ChatSection from './components/ChatSection';
import ReviewSection from './components/ReviewSection';
import { ChatSession, ThinkingStep, KnowledgeSource, MolecularProperties } from './types';

function App() {
  const [promptHistories, setPromptHistories] = useState<PromptHistory[]>([]);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentPrompt, setCurrentPrompt] = useState('');
  const [agentMode, setAgentMode] = useState<AgentMode>('single-agent');
  
  // Track streaming data
  const [streamingThinkingSteps, setStreamingThinkingSteps] = useState<ThinkingStep[]>([]);
  const [streamingKnowledge, setStreamingKnowledge] = useState<KnowledgeSource[]>([]);
  const [streamingProperties, setStreamingProperties] = useState<MolecularProperties | undefined>();
  const [streamingAnswer, setStreamingAnswer] = useState<string>('');
  const [streamingTokens, setStreamingTokens] = useState<string>('');
  const eventSourceRef = useRef<EventSource | null>(null);

  // Load prompt histories on mount
  useEffect(() => {
    const loadHistories = async () => {
      const histories = await api.getSessions();
      setPromptHistories(histories);
    };
    loadHistories();
  }, []);
  
  // Cleanup event source on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  const handleNewChat = () => {
    // Close any existing event source
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    
    setCurrentSession(null);
    setCurrentPrompt('');
    setIsProcessing(false);
    setStreamingThinkingSteps([]);
    setStreamingKnowledge([]);
    setStreamingProperties(undefined);
    setStreamingAnswer('');
    setStreamingTokens('');
  };

  const handlePromptSubmit = async (prompt: string, mode: AgentMode) => {
    setIsProcessing(true);
    setCurrentPrompt(prompt);
    setAgentMode(mode);
    
    // Reset streaming state
    setStreamingThinkingSteps([]);
    setStreamingKnowledge([]);
    setStreamingProperties(undefined);
    setStreamingAnswer('');
    setStreamingTokens('');
    
    try {
      const { sessionId, eventSource } = await api.processPromptWithStreaming(
        prompt,
        mode,
        {
          onThinking: (step) => {
            setStreamingThinkingSteps(prev => [...prev, step]);
            // Clear streaming tokens for the new agent/step
            setStreamingTokens('');
          },
          onToken: (agent, text) => {
            // Accumulate streaming tokens for display
            setStreamingTokens(prev => prev + text);
          },
          onProperties: (properties) => {
            setStreamingProperties(properties);
          },
          onKnowledge: (source) => {
            setStreamingKnowledge(prev => [...prev, source]);
          },
          onAnswer: (answer) => {
            setStreamingAnswer(answer);
          },
          onComplete: async (session) => {
            setCurrentSession(session);
            setIsProcessing(false);
            
            // Refresh prompt histories
            const histories = await api.getSessions();
            setPromptHistories(histories);
          },
          onError: (error) => {
            console.error('Error processing prompt:', error);
            alert(`Error: ${error}`);
            setIsProcessing(false);
          }
        }
      );
      
      eventSourceRef.current = eventSource;
    } catch (error) {
      console.error('Error starting analysis:', error);
      alert(`Failed to start analysis: ${error}`);
      setIsProcessing(false);
    }
  };

  const handleRegenerate = async () => {
    if (!currentSession) return;
    
    // Regenerate by resubmitting the same prompt
    handlePromptSubmit(currentSession.prompt, currentSession.agentMode);
  };

  const handleLoadSession = async (sessionId: string) => {
    const session = await api.getSession(sessionId);
    if (session) {
      setCurrentSession(session);
      setCurrentPrompt(session.prompt);
      setAgentMode(session.agentMode);
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
        promptHistories={promptHistories}
        onNewChat={handleNewChat}
        onLoadSession={handleLoadSession}
      />

      {/* Main Content */}
      <div className="flex-1 flex flex-col">
        {!currentSession && !isProcessing ? (
          <ChatSection
            onPromptSubmit={handlePromptSubmit}
            isProcessing={isProcessing}
            currentPrompt={currentPrompt}
            agentMode={agentMode}
            onAgentModeChange={setAgentMode}
          />
        ) : isProcessing && !currentSession ? (
          <ReviewSection
            session={{
              id: 'streaming',
              prompt: currentPrompt,
              agentMode: agentMode,
              thinkingSteps: streamingThinkingSteps,
              finalAnswer: streamingAnswer || 'Processing...',
              knowledgeSources: streamingKnowledge,
              molecularProperties: streamingProperties,
              processingTime: 0,
              timestamp: new Date(),
              version: 1
            }}
            onRegenerate={handleRegenerate}
            isProcessing={isProcessing}
            streamingTokens={streamingTokens}
          />
        ) : currentSession ? (
          <ReviewSection
            session={currentSession}
            onRegenerate={handleRegenerate}
            isProcessing={isProcessing}
          />
        ) : null}
      </div>
    </div>
  );
}

export default App;
