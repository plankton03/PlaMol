import React from 'react';
import { BookOpen, ExternalLink, Search, Clock } from 'lucide-react';
import { KnowledgeSource } from '../types';

interface KnowledgePackProps {
  knowledgeSources: KnowledgeSource[];
}

const KnowledgePack: React.FC<KnowledgePackProps> = ({ knowledgeSources }) => {
  const getRelevanceColor = (relevance: number) => {
    if (relevance >= 0.9) return 'text-green-600 bg-green-100';
    if (relevance >= 0.8) return 'text-blue-600 bg-blue-100';
    if (relevance >= 0.7) return 'text-yellow-600 bg-yellow-100';
    return 'text-gray-600 bg-gray-100';
  };

  const getRelevanceText = (relevance: number) => {
    if (relevance >= 0.9) return 'Very High';
    if (relevance >= 0.8) return 'High';
    if (relevance >= 0.7) return 'Medium';
    return 'Low';
  };

  return (
    <div className="card p-6 h-full">
      <div className="flex items-center space-x-3 mb-6">
        <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-500 rounded-full flex items-center justify-center">
          <BookOpen className="w-5 h-5 text-white" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-gray-900 font-scientific">Knowledge Pack</h3>
          <p className="text-sm text-gray-600 font-mono">AI Research Sources</p>
        </div>
      </div>

      <div className="space-y-4">
        {knowledgeSources.map((source, index) => (
          <div key={source.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
            <div className="flex items-start justify-between mb-3">
              <div className="flex items-center space-x-2">
                <Search className="w-4 h-4 text-gray-500" />
                <span className="text-sm font-medium text-gray-700 font-mono">Query {index + 1}</span>
              </div>
              <div className={`px-2 py-1 rounded-full text-xs font-medium ${getRelevanceColor(source.relevance)}`}>
                {getRelevanceText(source.relevance)}
              </div>
            </div>
            
            <div className="space-y-3">
              <div>
                <p className="text-sm font-medium text-gray-900 mb-1 font-scientific">Search Query:</p>
                <p className="text-sm text-gray-700 font-mono bg-gray-50 p-2 rounded border">
                  "{source.query}"
                </p>
              </div>
              
              <div>
                <p className="text-sm font-medium text-gray-900 mb-1 font-scientific">Result:</p>
                <p className="text-sm text-gray-700 leading-relaxed">
                  {source.result}
                </p>
              </div>
              
              <div className="flex items-center justify-between pt-2 border-t border-gray-100">
                <div className="flex items-center space-x-2">
                  <ExternalLink className="w-3 h-3 text-gray-400" />
                  <span className="text-xs text-gray-600 font-mono">{source.source}</span>
                </div>
                <div className="flex items-center space-x-1">
                  <Clock className="w-3 h-3 text-gray-400" />
                  <span className="text-xs text-gray-500">
                    {source.timestamp.toLocaleTimeString()}
                  </span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-6 p-3 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border border-gray-200">
        <p className="text-xs text-gray-600 font-mono">
          <strong>Note:</strong> Sources are ranked by relevance to your query. Higher relevance indicates more direct correlation with your molecular analysis question.
        </p>
      </div>
    </div>
  );
};

export default KnowledgePack;
