import React from 'react';
import { User, Clock } from 'lucide-react';
import { ScientistAnswer } from '../types';

interface ScientistAnswerBoxProps {
  answer: ScientistAnswer;
}

const ScientistAnswerBox: React.FC<ScientistAnswerBoxProps> = ({ answer }) => {
  const formatTime = (date: Date) => {
    return new Intl.DateTimeFormat('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    }).format(date);
  };

  return (
    <div className="scientist-card h-full">
      <div className="flex items-center space-x-3 mb-4">
        <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-blue-500 rounded-full flex items-center justify-center shadow-lg">
          <User className="w-5 h-5 text-white" />
        </div>
        <div className="flex-1">
          <h4 className="font-semibold text-gray-900 text-sm font-scientific">
            {answer.scientistName}
          </h4>
          <div className="flex items-center text-xs text-gray-600 font-mono">
            <Clock className="w-3 h-3 mr-1" />
            {formatTime(answer.timestamp)}
          </div>
        </div>
      </div>
      
      <div className="prose prose-sm max-w-none">
        <p className="text-gray-900 leading-relaxed text-sm font-scientific">
          {answer.content}
        </p>
      </div>
    </div>
  );
};

export default ScientistAnswerBox;
