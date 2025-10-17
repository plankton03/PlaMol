import React, { useState, useEffect } from 'react';
import { Brain, CheckCircle, MessageSquare } from 'lucide-react';
import { ThinkingStep } from '../types';

interface ThinkingProcessProps {
  thinkingSteps: ThinkingStep[];
  streamingTokens?: string;
}

const ThinkingProcess: React.FC<ThinkingProcessProps> = ({ thinkingSteps, streamingTokens = '' }) => {
  const [displayedSteps, setDisplayedSteps] = useState<ThinkingStep[]>([]);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [displayedTokens, setDisplayedTokens] = useState('');

  useEffect(() => {
    if (thinkingSteps.length === 0) return;

    const interval = setInterval(() => {
      if (currentStepIndex < thinkingSteps.length) {
        setDisplayedSteps(prev => {
          const newSteps = [...prev, thinkingSteps[currentStepIndex]];
          // Keep only the last 4 steps
          return newSteps.slice(-4);
        });
        setCurrentStepIndex(prev => prev + 1);
      } else {
        clearInterval(interval);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [thinkingSteps, currentStepIndex]);

  // Typing animation for streaming tokens
  useEffect(() => {
    if (!streamingTokens) {
      setDisplayedTokens('');
      return;
    }

    let currentIndex = displayedTokens.length;
    
    if (currentIndex < streamingTokens.length) {
      const timeout = setTimeout(() => {
        setDisplayedTokens(streamingTokens.substring(0, currentIndex + 1));
      }, 20); // 20ms delay for typing effect
      
      return () => clearTimeout(timeout);
    } else if (currentIndex > streamingTokens.length) {
      // Reset if streamingTokens is shorter (new agent started)
      setDisplayedTokens(streamingTokens);
    }
  }, [streamingTokens, displayedTokens]);

  return (
    <div className="card-lab p-6">
      <div className="flex items-center space-x-3 mb-6">
        <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center">
          <Brain className="w-4 h-4 text-white" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-gray-900 font-scientific">
            Analysis in Progress
          </h3>
          <p className="text-sm text-gray-600 font-mono">Computational thinking...</p>
        </div>
      </div>
      
      <div className="space-y-3">
        {displayedSteps.map((step, index) => (
          <div
            key={step.id}
            className="thinking-step animate-fade-in"
          >
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0 mt-1">
                {index < displayedSteps.length - 1 ? (
                  <CheckCircle className="w-4 h-4 text-gray-500" />
                ) : (
                  <div className="w-4 h-4 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
                )}
              </div>
              <div className="flex-1">
                <p className="text-gray-900 text-sm font-mono">{step.content}</p>
              </div>
            </div>
          </div>
        ))}
        
        {currentStepIndex < thinkingSteps.length && (
          <div className="flex items-center space-x-2 text-sm text-gray-600 font-mono">
            <div className="w-4 h-4 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
            <span>Computing next analysis step...</span>
          </div>
        )}
      </div>

      {/* Streaming LLM Tokens Box */}
      {streamingTokens && (
        <div className="mt-6 border-t border-gray-200 pt-6">
          <div className="flex items-center space-x-3 mb-4">
            <div className="w-6 h-6 bg-gradient-to-br from-green-500 to-teal-500 rounded-full flex items-center justify-center">
              <MessageSquare className="w-3 h-3 text-white" />
            </div>
            <h4 className="text-sm font-semibold text-gray-900 font-scientific">
              Agent Response Stream
            </h4>
          </div>
          <div className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg p-4 border border-gray-200">
            <p className="text-gray-900 text-sm font-mono leading-relaxed whitespace-pre-wrap">
              {displayedTokens}
              <span className="inline-block w-1 h-4 bg-green-500 ml-1 animate-pulse"></span>
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default ThinkingProcess;
