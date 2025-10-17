export type AgentMode = 'single-agent' | 'multi-agent';

export interface PromptHistory {
  id: string;
  title: string;
  prompt: string;
  agentMode: AgentMode;
  timestamp: Date;
  processingTime?: number;
  knowledgeSources?: KnowledgeSource[];
  molecularProperties?: MolecularProperties;
}

export interface ThinkingStep {
  id: string;
  content: string;
  timestamp: Date;
}

export interface ScientistAnswer {
  id: string;
  scientistName: string;
  content: string;
  timestamp: Date;
}

export interface KnowledgeSource {
  id: string;
  query: string;
  result: string;
  source: string;
  relevance: number; // 0-1 scale
  timestamp: Date;
}

export interface MolecularProperties {
  smiles: string;
  iupac: string;
  molecularFormula: string;
  averageMolarMass: number;
  logP: number;
  tpsa: number;
  hydrogenBondDonors: number;
  hydrogenBondAcceptors: number;
  rotatableBonds: number;
  aromaticRings: number;
  molecularWeight: number;
  density?: number;
  meltingPoint?: number;
  boilingPoint?: number;
}

export interface ChatSession {
  id: string;
  prompt: string;
  agentMode: AgentMode;
  thinkingSteps: ThinkingStep[];
  finalAnswer: string;
  scientistAnswers?: ScientistAnswer[];
  thoughtProcessSummary?: string;
  knowledgeSources?: KnowledgeSource[];
  molecularProperties?: MolecularProperties;
  processingTime: number;
  timestamp: Date;
  version: number;
}

export interface ReviewData {
  initialPrompt: string;
  agentMode: AgentMode;
  processingTime: number;
  finalAnswer: string;
  scientistAnswers?: ScientistAnswer[];
  thoughtProcessSummary?: string;
  version: number;
  totalVersions: number;
}
