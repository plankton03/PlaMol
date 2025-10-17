import React, { useState, useEffect } from 'react';
import { 
  ArrowLeft, 
  ArrowRight, 
  ThumbsUp, 
  ThumbsDown, 
  RotateCcw, 
  Clock,
  Users,
  User,
  Loader2
} from 'lucide-react';
import { ChatSession } from '../types';
import ThinkingProcess from './ThinkingProcess';
import ScientistAnswerBox from './ScientistAnswerBox';
import KnowledgePack from './KnowledgePack';
import StructuralAnalysis from './StructuralAnalysis';

interface ReviewSectionProps {
  session: ChatSession;
  onRegenerate: () => void;
  isProcessing: boolean;
  streamingTokens?: string;
}

const ReviewSection: React.FC<ReviewSectionProps> = ({
  session,
  onRegenerate,
  isProcessing,
  streamingTokens
}) => {
  const [currentVersion, setCurrentVersion] = useState(session.version);
  const [isLiked, setIsLiked] = useState<boolean | null>(null);
  const [showThinking, setShowThinking] = useState(true);

  const formatDuration = (seconds: number) => {
    if (seconds < 60) {
      return `${seconds.toFixed(1)}s`;
    }
    return `${Math.floor(seconds / 60)}m ${(seconds % 60).toFixed(0)}s`;
  };

  const handleLike = () => {
    setIsLiked(isLiked === true ? null : true);
  };

  const handleDislike = () => {
    setIsLiked(isLiked === false ? null : false);
  };

  const handleVersionChange = (direction: 'prev' | 'next') => {
    // Mock version navigation - in real app, this would fetch different versions
    if (direction === 'next' && currentVersion < 3) {
      setCurrentVersion(currentVersion + 1);
    } else if (direction === 'prev' && currentVersion > 1) {
      setCurrentVersion(currentVersion - 1);
    }
  };

  return (
    <div className="flex-1 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-900 font-scientific">Analysis Results</h2>
            <p className="text-sm text-gray-600 font-mono">Molecular Intelligence Report</p>
          </div>
          <div className="flex items-center space-x-4">
            <span className="text-sm text-gray-600 font-mono bg-gray-100 px-3 py-1 rounded-full">
              Version {currentVersion} of 3
            </span>
            <div className="flex items-center space-x-2">
              <button
                onClick={() => handleVersionChange('prev')}
                disabled={currentVersion <= 1}
                className="btn btn-ghost p-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ArrowLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => handleVersionChange('next')}
                disabled={currentVersion >= 3}
                className="btn btn-ghost p-2 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-6xl mx-auto p-6 space-y-6">
          {/* Question Section */}
          <div className="card p-6">
            <div className="flex items-start justify-between mb-4">
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2 font-scientific">
                  Research Query
                </h3>
                <p className="text-gray-900 font-mono text-sm bg-gray-50 p-3 rounded-lg border border-gray-200">{session.prompt}</p>
              </div>
              <div className="flex items-center space-x-2 ml-4">
                <span className={`chip ${
                  session.agentMode === 'multi-agent' 
                    ? 'chip-molecular' 
                    : 'chip-lab'
                }`}>
                  {session.agentMode === 'multi-agent' ? (
                    <>
                      <Users className="w-3 h-3 mr-1" />
                      Multi-Agent
                    </>
                  ) : (
                    <>
                      <User className="w-3 h-3 mr-1" />
                      Single-Agent
                    </>
                  )}
                </span>
                <span className="chip chip-primary">
                  <Clock className="w-3 h-3 mr-1" />
                  {formatDuration(session.processingTime)}
                </span>
              </div>
            </div>
          </div>

          {/* Thinking Process (if still processing) */}
          {isProcessing && (
            <ThinkingProcess 
              thinkingSteps={session.thinkingSteps} 
              streamingTokens={streamingTokens}
            />
          )}

          {/* Final Answer */}
          <div className="card p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4 font-scientific">
              Analysis Results
            </h3>
            <div className="prose max-w-none">
              <p className="text-gray-900 leading-relaxed font-scientific">
                {session.finalAnswer}
              </p>
            </div>
          </div>

          {/* Multi-Agent: Scientist Answers */}
          {session.agentMode === 'multi-agent' && session.scientistAnswers && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gray-900 font-scientific">
                Expert Panel Analysis
              </h3>
              <div className="grid gap-4 md:grid-cols-1 lg:grid-cols-3">
                {session.scientistAnswers.map((answer) => (
                  <ScientistAnswerBox key={answer.id} answer={answer} />
                ))}
              </div>
            </div>
          )}

          {/* Single-Agent: Thought Process Summary */}
          {session.agentMode === 'single-agent' && session.thoughtProcessSummary && (
            <div className="card p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4 font-scientific">
                Computational Analysis Summary
              </h3>
              <div className="prose max-w-none">
                <p className="text-gray-900 leading-relaxed font-scientific">
                  {session.thoughtProcessSummary}
                </p>
              </div>
            </div>
          )}

          {/* Knowledge Pack and Structural Analysis Row - Hidden during processing */}
          {!isProcessing && (session.knowledgeSources || session.molecularProperties) && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Left: Structural Analysis */}
              {session.molecularProperties && (
                <StructuralAnalysis molecularProperties={session.molecularProperties} />
              )}
              
              {/* Right: Knowledge Pack */}
              {session.knowledgeSources && (
                <KnowledgePack knowledgeSources={session.knowledgeSources} />
              )}
            </div>
          )}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="bg-white border-t border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button
              onClick={onRegenerate}
              disabled={isProcessing}
              className="btn btn-chemical px-4 py-2 flex items-center space-x-2"
            >
              {isProcessing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <RotateCcw className="w-4 h-4" />
              )}
              <span>Re-analyze</span>
            </button>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handleLike}
              className={`btn p-2 rounded-lg transition-all duration-200 ${
                isLiked === true 
                  ? 'btn-secondary text-gray-800' 
                  : 'btn-ghost text-gray-600'
              }`}
            >
              <ThumbsUp className="w-5 h-5" />
            </button>
            <button
              onClick={handleDislike}
              className={`btn p-2 rounded-lg transition-all duration-200 ${
                isLiked === false 
                  ? 'btn-chemical text-orange-800' 
                  : 'btn-ghost text-gray-600'
              }`}
            >
              <ThumbsDown className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReviewSection;
