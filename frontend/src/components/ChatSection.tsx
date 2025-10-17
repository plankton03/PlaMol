import React, { useState } from 'react';
import { Send, Bot, Users, User, Loader2 } from 'lucide-react';
import { AgentMode } from '../types';

interface ChatSectionProps {
  onPromptSubmit: (prompt: string, mode: AgentMode) => void;
  isProcessing: boolean;
  currentPrompt: string;
  agentMode: AgentMode;
  onAgentModeChange: (mode: AgentMode) => void;
}

const ChatSection: React.FC<ChatSectionProps> = ({
  onPromptSubmit,
  isProcessing,
  currentPrompt,
  agentMode,
  onAgentModeChange
}) => {
  const [prompt, setPrompt] = useState(currentPrompt);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (prompt.trim() && !isProcessing) {
      onPromptSubmit(prompt.trim(), agentMode);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-900 font-scientific">Molecular Analysis Lab</h2>
            <p className="text-sm text-gray-600 font-mono">AI-Powered Chemical Intelligence</p>
          </div>
          
          {/* Agent Mode Dropdown */}
          <div className="flex items-center space-x-2">
            <label className="text-sm font-medium text-gray-700 font-mono">Analysis Mode:</label>
            <select
              value={agentMode}
              onChange={(e) => onAgentModeChange(e.target.value as AgentMode)}
              disabled={isProcessing}
              className="input w-44 text-sm"
            >
              <option value="single-agent">Single Agent</option>
              <option value="multi-agent">Multi-Agent</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-4xl">
          {/* Welcome Message */}
          <div className="text-center mb-8">
            <div className="w-20 h-20 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center mx-auto mb-6 shadow-2xl">
              <Bot className="w-10 h-10 text-white" />
            </div>
            <h3 className="text-3xl font-bold text-gray-900 mb-3 font-scientific">
              Welcome to PlaMol
            </h3>
            <p className="text-gray-700 mb-6 text-lg font-scientific">
              Advanced AI for molecular analysis, blood-brain barrier permeability, drug interactions, and pharmaceutical properties
            </p>
            
            <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-4 mb-6 border border-gray-200 max-w-2xl mx-auto">
              <p className="text-sm text-gray-600 font-mono">
                <strong>Example queries:</strong> "Can aspirin cross the blood-brain barrier?", "What happens when warfarin and aspirin are taken together?", "What is the aqueous solubility of ibuprofen at pH 7.4?"
              </p>
            </div>
            
            {/* Mode Description */}
            <div className="flex items-center justify-center space-x-8 mb-8">
              <div className={`flex items-center space-x-2 px-6 py-3 rounded-xl transition-all duration-200 ${
                agentMode === 'single-agent' 
                  ? 'bg-gradient-to-r from-blue-100 to-blue-200 text-blue-800 shadow-lg' 
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}>
                <User className="w-5 h-5" />
                <span className="font-medium font-scientific">Single Agent</span>
              </div>
              <div className={`flex items-center space-x-2 px-6 py-3 rounded-xl transition-all duration-200 ${
                agentMode === 'multi-agent' 
                  ? 'bg-gradient-to-r from-purple-100 to-purple-200 text-purple-800 shadow-lg' 
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}>
                <Users className="w-5 h-5" />
                <span className="font-medium font-scientific">Multi-Agent</span>
              </div>
            </div>
          </div>

          {/* Prompt Input */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="relative">
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Enter your molecular analysis query... (e.g., 'Can aspirin cross the blood-brain barrier?', 'What happens when warfarin and aspirin are taken together?', 'What is the aqueous solubility of ibuprofen at pH 7.4?')"
                disabled={isProcessing}
                className="w-full h-32 px-4 py-3 pr-12 border border-gray-300 rounded-xl resize-none focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50 disabled:cursor-not-allowed shadow-lg hover:shadow-xl transition-all duration-200 font-mono text-sm"
              />
              <button
                type="submit"
                disabled={!prompt.trim() || isProcessing}
                className="btn btn-primary absolute bottom-3 right-3 p-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isProcessing ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </button>
            </div>
            
            <div className="text-center">
              <p className="text-sm text-gray-600 font-mono">
                Press Enter to analyze, Shift+Enter for new line
              </p>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ChatSection;
