import React from 'react';
import { Menu, X, Plus, MessageSquare, Clock, BookOpen, Atom } from 'lucide-react';
import { PromptHistory } from '../types';

interface SidebarProps {
  isOpen: boolean;
  onToggle: () => void;
  promptHistories: PromptHistory[];
  onNewChat: () => void;
  onLoadSession: (sessionId: string) => void;
}

const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  onToggle,
  promptHistories,
  onNewChat,
  onLoadSession
}) => {
  const formatTime = (date: Date) => {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    }).format(date);
  };

  const formatDuration = (seconds: number) => {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}s`;
    }
    return `${Math.floor(seconds / 60)}m ${(seconds % 60).toFixed(0)}s`;
  };

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-40 lg:hidden"
          onClick={onToggle}
        />
      )}

      {/* Sidebar */}
      <div
        className={`fixed lg:relative inset-y-0 left-0 z-50 w-80 bg-white border-r border-gray-200 transform transition-transform duration-300 ease-in-out ${
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-gray-200">
          <div className="flex items-center space-x-3">
            <div className="molecule-icon">
              <span className="text-white font-bold text-sm">P</span>
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900 font-scientific">PlaMol</h1>
              <p className="text-xs text-lab-600 font-mono">Molecular AI Lab</p>
            </div>
          </div>
            <button
              onClick={onToggle}
              className="lg:hidden p-2 rounded-md hover:bg-gray-100"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* New Chat Button */}
          <div className="p-4">
            <button
              onClick={onNewChat}
              className="btn btn-primary w-full flex items-center justify-center space-x-2 px-4 py-3"
            >
              <Plus className="w-5 h-5" />
              <span>New Experiment</span>
            </button>
          </div>

          {/* Prompt Histories */}
          <div className="flex-1 overflow-y-auto px-4 pb-4">
            <h3 className="text-sm font-medium text-gray-600 mb-3 font-mono">Recent Experiments</h3>
            <div className="space-y-2">
              {promptHistories.length === 0 ? (
                <p className="text-gray-500 text-sm text-center py-8 font-mono">
                  No experiments yet
                </p>
              ) : (
                promptHistories.map((history) => (
                  <button
                    key={history.id}
                    onClick={() => onLoadSession(history.id)}
                    className="w-full text-left p-3 rounded-lg hover:bg-gray-100 transition-all duration-200 group card"
                  >
                    <div className="flex items-start space-x-3">
                      <MessageSquare className="w-4 h-4 text-primary-500 mt-0.5 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate font-scientific">
                          {history.title}
                        </p>
                        <div className="flex items-center space-x-2 mt-1">
                          <span className={`chip text-xs ${
                            history.agentMode === 'multi-agent' 
                              ? 'chip-molecular' 
                              : 'chip-lab'
                          }`}>
                            {history.agentMode === 'multi-agent' ? 'Multi-Agent' : 'Single-Agent'}
                          </span>
                          {history.processingTime && (
                            <span className="text-xs text-gray-600 flex items-center font-mono">
                              <Clock className="w-3 h-3 mr-1" />
                              {formatDuration(history.processingTime)}
                            </span>
                          )}
                        </div>
                        {/* Knowledge Pack and Structural Analysis indicators */}
                        
                        <p className="text-xs text-gray-500 mt-1 font-mono">
                          {formatTime(history.timestamp)}
                        </p>
                      </div>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default Sidebar;
