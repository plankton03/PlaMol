import { AgentMode, ChatSession, PromptHistory, ThinkingStep, ScientistAnswer, KnowledgeSource, MolecularProperties } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// Helper to convert backend snake_case to frontend camelCase
const convertMolecularProperties = (props: any): MolecularProperties => ({
  smiles: props.smiles || '',
  iupac: props.iupac || '',
  molecularFormula: props.molecular_formula || props.molecularFormula || '',
  averageMolarMass: props.molecular_weight || props.averageMolarMass || 0,
  logP: props.log_p || props.logP || 0,
  tpsa: props.tpsa || 0,
  hydrogenBondDonors: props.h_bond_donors || props.hydrogenBondDonors || 0,
  hydrogenBondAcceptors: props.h_bond_acceptors || props.hydrogenBondAcceptors || 0,
  rotatableBonds: props.rotatable_bonds || props.rotatableBonds || 0,
  aromaticRings: props.aromatic_rings || props.aromaticRings || 0,
  molecularWeight: props.molecular_weight || props.molecularWeight || 0,
  density: props.density,
  meltingPoint: props.melting_point || props.meltingPoint,
  boilingPoint: props.boiling_point || props.boilingPoint
});

// API functions
export const api = {
  // Start a new analysis
  startAnalysis: async (prompt: string, agentMode: AgentMode): Promise<{session_id: string}> => {
    const response = await fetch(`${API_BASE_URL}/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        prompt,
        agent_mode: agentMode
      })
    });

    if (!response.ok) {
      throw new Error(`Failed to start analysis: ${response.statusText}`);
    }

    return response.json();
  },

  // Stream events via SSE
  streamEvents: (
    sessionId: string,
    onThinking: (step: ThinkingStep) => void,
    onToken: (agent: string, text: string) => void,
    onProperties: (properties: MolecularProperties) => void,
    onKnowledge: (source: KnowledgeSource) => void,
    onAnswer: (answer: string) => void,
    onComplete: () => void,
    onError: (error: string) => void
  ): EventSource => {
    const eventSource = new EventSource(`${API_BASE_URL}/stream/${sessionId}`);

    eventSource.addEventListener('connected', (e) => {
      console.log('SSE connected:', JSON.parse(e.data));
    });

    eventSource.addEventListener('agent_thinking', (e) => {
      const data = JSON.parse(e.data);
      onThinking({
        id: `thinking-${Date.now()}`,
        content: data.message || '',
        timestamp: new Date(data.timestamp || Date.now())
      });
    });

    eventSource.addEventListener('llm_token', (e) => {
      const data = JSON.parse(e.data);
      onToken(data.agent || 'unknown', data.text || '');
    });

    eventSource.addEventListener('properties', (e) => {
      const data = JSON.parse(e.data);
      const properties = convertMolecularProperties(data);
      onProperties(properties);
    });

    eventSource.addEventListener('knowledge', (e) => {
      const data = JSON.parse(e.data);
      onKnowledge({
        id: `knowledge-${Date.now()}`,
        query: data.query || '',
        result: data.result || '',
        source: data.source || 'Unknown',
        relevance: 0.9,
        timestamp: new Date(data.timestamp || Date.now())
      });
    });

    eventSource.addEventListener('answer', (e) => {
      const data = JSON.parse(e.data);
      onAnswer(data.content || '');
    });

    eventSource.addEventListener('complete', () => {
      onComplete();
      eventSource.close();
    });

    eventSource.addEventListener('error', (e: any) => {
      if (e.data) {
        const data = JSON.parse(e.data);
        onError(data.message || 'Unknown error');
      } else {
        onError('Connection error');
      }
      eventSource.close();
    });

    eventSource.onerror = (error) => {
      console.error('SSE error:', error);
      onError('Stream connection error');
      eventSource.close();
    };

    return eventSource;
  },

  // Get session results
  getSession: async (sessionId: string): Promise<ChatSession | null> => {
    try {
      const response = await fetch(`${API_BASE_URL}/session/${sessionId}`);
      
      if (!response.ok) {
        if (response.status === 404) {
          return null;
        }
        throw new Error(`Failed to fetch session: ${response.statusText}`);
      }

      const data = await response.json();
      
      // Convert backend format to frontend format
      const result = data.result || {};
      
      return {
        id: data.id,
        prompt: data.prompt,
        agentMode: data.agent_mode as AgentMode,
        thinkingSteps: (result.thinking_steps || []).map((step: any, index: number) => ({
          id: `step-${index}`,
          content: step.content || step,
          timestamp: new Date(step.timestamp || Date.now())
        })),
        finalAnswer: result.final_answer || '',
        scientistAnswers: result.scientist_answers?.map((answer: any, index: number) => ({
          id: `scientist-${index}`,
          scientistName: answer.scientist_name || answer.scientistName || `Scientist ${index + 1}`,
          content: answer.content || '',
          timestamp: new Date(answer.timestamp || Date.now())
        })),
        thoughtProcessSummary: result.thought_process_summary || result.thoughtProcessSummary,
        knowledgeSources: result.knowledge?.map((source: any, index: number) => ({
          id: `knowledge-${index}`,
          query: source.query || '',
          result: source.result || '',
          source: source.source || 'Unknown',
          relevance: source.relevance || 0.9,
          timestamp: new Date(source.timestamp || Date.now())
        })),
        molecularProperties: result.properties ? convertMolecularProperties(result.properties) : undefined,
        processingTime: data.processing_time || 0,
        timestamp: new Date(data.created_at || Date.now()),
        version: 1
      };
    } catch (error) {
      console.error('Error fetching session:', error);
      return null;
    }
  },

  // Get all sessions (for history)
  getSessions: async (limit: number = 50): Promise<PromptHistory[]> => {
    try {
      const response = await fetch(`${API_BASE_URL}/sessions?limit=${limit}`);
      
      if (!response.ok) {
        throw new Error(`Failed to fetch sessions: ${response.statusText}`);
      }

      const sessions = await response.json();
      
      return sessions.map((session: any) => ({
        id: session.id,
        title: session.prompt.substring(0, 50) + (session.prompt.length > 50 ? '...' : ''),
        prompt: session.prompt,
        agentMode: session.agent_mode as AgentMode,
        timestamp: new Date(session.created_at || Date.now()),
        processingTime: session.processing_time,
      }));
    } catch (error) {
      console.error('Error fetching sessions:', error);
      return [];
    }
  },

  // Process a prompt with SSE streaming
  processPromptWithStreaming: async (
    prompt: string,
    agentMode: AgentMode,
    callbacks: {
      onThinking: (step: ThinkingStep) => void;
      onToken: (agent: string, text: string) => void;
      onProperties: (properties: MolecularProperties) => void;
      onKnowledge: (source: KnowledgeSource) => void;
      onAnswer: (answer: string) => void;
      onComplete: (session: ChatSession) => void;
      onError: (error: string) => void;
    }
  ): Promise<{ sessionId: string; eventSource: EventSource }> => {
    // Start analysis
    const { session_id } = await api.startAnalysis(prompt, agentMode);

    // Connect to stream
    const eventSource = api.streamEvents(
      session_id,
      callbacks.onThinking,
      callbacks.onToken,
      callbacks.onProperties,
      callbacks.onKnowledge,
      callbacks.onAnswer,
      async () => {
        // On complete, fetch final session data
        const session = await api.getSession(session_id);
        if (session) {
          callbacks.onComplete(session);
        }
      },
      callbacks.onError
    );

    return { sessionId: session_id, eventSource };
  }
};

