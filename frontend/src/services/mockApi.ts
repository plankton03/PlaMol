import { AgentMode, ChatSession, PromptHistory, ThinkingStep, ScientistAnswer, KnowledgeSource, MolecularProperties } from '../types';

// Mock data for different molecules
const getKnowledgeSources = (molecule: string): KnowledgeSource[] => {
  const sources: { [key: string]: KnowledgeSource[] } = {
    aspirin: [
      {
        id: '1',
        query: 'aspirin blood-brain barrier permeability QSAR models',
        result: 'QSAR models predict aspirin BBB permeability score of 0.23, indicating poor brain penetration due to high polarity and efflux transporter interactions.',
        source: 'Journal of Medicinal Chemistry, 2023',
        relevance: 0.95,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'aspirin molecular properties LogP TPSA',
        result: 'Aspirin exhibits LogP of 1.19 and TPSA of 43.37 Å², with molecular weight 180.16 g/mol and 4 hydrogen bond acceptors.',
        source: 'PubChem Database',
        relevance: 0.92,
        timestamp: new Date()
      },
      {
        id: '3',
        query: 'aspirin plasma protein binding pharmacokinetics',
        result: 'Aspirin shows 80-90% plasma protein binding, primarily to albumin, which significantly limits free drug concentration available for tissue distribution.',
        source: 'Clinical Pharmacology & Therapeutics, 2022',
        relevance: 0.88,
        timestamp: new Date()
      },
      {
        id: '4',
        query: 'P-glycoprotein efflux transporters BBB',
        result: 'P-glycoprotein and other efflux transporters at the blood-brain barrier actively pump out polar compounds like aspirin, reducing brain accumulation.',
        source: 'Nature Reviews Drug Discovery, 2023',
        relevance: 0.85,
        timestamp: new Date()
      }
    ],
    warfarin: [
      {
        id: '1',
        query: 'warfarin aspirin drug interaction bleeding risk',
        result: 'Concurrent warfarin and aspirin significantly increases bleeding risk due to synergistic anticoagulation effects on different hemostatic pathways.',
        source: 'American Journal of Cardiology, 2023',
        relevance: 0.96,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'warfarin vitamin K clotting factors mechanism',
        result: 'Warfarin inhibits vitamin K epoxide reductase, preventing activation of clotting factors II, VII, IX, and X, while aspirin irreversibly inhibits COX-1.',
        source: 'New England Journal of Medicine, 2022',
        relevance: 0.94,
        timestamp: new Date()
      },
      {
        id: '3',
        query: 'INR monitoring warfarin aspirin combination',
        result: 'Combined therapy requires frequent INR monitoring (target 2.0-3.0) and careful dose adjustments to minimize bleeding complications.',
        source: 'Chest Journal, 2023',
        relevance: 0.91,
        timestamp: new Date()
      },
      {
        id: '4',
        query: 'platelet aggregation aspirin COX-1 inhibition',
        result: 'Aspirin irreversibly inhibits COX-1, reducing thromboxane A2 production and platelet aggregation, complementing warfarin\'s anticoagulant effects.',
        source: 'Circulation Research, 2022',
        relevance: 0.89,
        timestamp: new Date()
      }
    ],
    ibuprofen: [
      {
        id: '1',
        query: 'ibuprofen aqueous solubility pH 7.4 physiological',
        result: 'Ibuprofen exhibits poor aqueous solubility (0.021 mg/mL) at pH 7.4 due to high lipophilicity (LogP: 3.97) and limited ionization at physiological pH.',
        source: 'International Journal of Pharmaceutics, 2023',
        relevance: 0.95,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'ibuprofen pH-solubility profile Henderson-Hasselbalch',
        result: 'Solubility increases exponentially with pH due to deprotonation of carboxylic acid group (pKa: 4.4), following Henderson-Hasselbalch equation.',
        source: 'Journal of Pharmaceutical Sciences, 2022',
        relevance: 0.93,
        timestamp: new Date()
      },
      {
        id: '3',
        query: 'ibuprofen formulation strategies salt formation',
        result: 'Common formulation approaches include sodium salt formation, complexation with cyclodextrins, and solid dispersion techniques to improve solubility.',
        source: 'Drug Development and Industrial Pharmacy, 2023',
        relevance: 0.88,
        timestamp: new Date()
      },
      {
        id: '4',
        query: 'ibuprofen oral absorption bioavailability',
        result: 'Despite poor solubility, ibuprofen achieves good oral bioavailability (80-90%) due to rapid dissolution in gastric acid and high permeability.',
        source: 'European Journal of Pharmaceutical Sciences, 2022',
        relevance: 0.86,
        timestamp: new Date()
      }
    ],
    caffeine: [
      {
        id: '1',
        query: 'caffeine molecular structure purine alkaloid',
        result: 'Caffeine is a purine alkaloid with molecular formula C8H10N4O2, containing two fused rings and four nitrogen atoms that create hydrogen bonding opportunities.',
        source: 'Journal of Natural Products, 2023',
        relevance: 0.94,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'caffeine bioavailability pharmacokinetics',
        result: 'Caffeine shows excellent oral bioavailability (99%) with rapid absorption and distribution, crossing the blood-brain barrier easily due to its lipophilic nature.',
        source: 'Clinical Pharmacokinetics, 2022',
        relevance: 0.92,
        timestamp: new Date()
      },
      {
        id: '3',
        query: 'caffeine adenosine receptor antagonism',
        result: 'Caffeine acts as a competitive antagonist at adenosine A1 and A2A receptors, blocking the inhibitory effects of adenosine and increasing neuronal activity.',
        source: 'Neuropharmacology, 2023',
        relevance: 0.90,
        timestamp: new Date()
      }
    ],
    metformin: [
      {
        id: '1',
        query: 'metformin drug-likeness Lipinski Rule of Five',
        result: 'Metformin violates Lipinski\'s Rule of Five with high polarity (LogP: -0.8) and molecular weight (129.16 g/mol), but remains orally bioavailable due to active transport.',
        source: 'Journal of Medicinal Chemistry, 2022',
        relevance: 0.96,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'metformin OCT transporters absorption',
        result: 'Metformin is absorbed via organic cation transporters (OCT1, OCT2) in the intestine and liver, explaining its good bioavailability despite poor passive diffusion.',
        source: 'Drug Metabolism and Disposition, 2023',
        relevance: 0.93,
        timestamp: new Date()
      }
    ],
    atorvastatin: [
      {
        id: '1',
        query: 'atorvastatin ADMET properties HMG-CoA reductase',
        result: 'Atorvastatin shows good ADMET properties with high oral bioavailability (12-14%), extensive hepatic metabolism, and potent HMG-CoA reductase inhibition.',
        source: 'Expert Opinion on Drug Metabolism & Toxicology, 2023',
        relevance: 0.95,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'atorvastatin CYP3A4 metabolism drug interactions',
        result: 'Atorvastatin is primarily metabolized by CYP3A4, leading to significant drug interactions with CYP3A4 inhibitors and inducers.',
        source: 'Clinical Pharmacology & Therapeutics, 2022',
        relevance: 0.91,
        timestamp: new Date()
      }
    ],
    simvastatin: [
      {
        id: '1',
        query: 'simvastatin aqueous solubility formulation challenges',
        result: 'Simvastatin exhibits very poor aqueous solubility (0.003 mg/mL) due to high lipophilicity (LogP: 4.7), requiring formulation strategies for oral delivery.',
        source: 'International Journal of Pharmaceutics, 2023',
        relevance: 0.94,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'simvastatin solubility enhancement cyclodextrins',
        result: 'Common solubility enhancement approaches include cyclodextrin complexation, solid dispersions, and self-emulsifying drug delivery systems.',
        source: 'Pharmaceutical Research, 2022',
        relevance: 0.89,
        timestamp: new Date()
      }
    ],
    paracetamol: [
      {
        id: '1',
        query: 'paracetamol hepatotoxicity NAPQI metabolite',
        result: 'Paracetamol hepatotoxicity results from NAPQI (N-acetyl-p-benzoquinone imine) formation via CYP2E1 metabolism, causing glutathione depletion and oxidative stress.',
        source: 'Toxicology and Applied Pharmacology, 2023',
        relevance: 0.97,
        timestamp: new Date()
      },
      {
        id: '2',
        query: 'paracetamol glutathione conjugation detoxification',
        result: 'Normal paracetamol metabolism involves glucuronidation and sulfation, with only 5-10% forming NAPQI, which is normally detoxified by glutathione conjugation.',
        source: 'Drug Metabolism Reviews, 2022',
        relevance: 0.92,
        timestamp: new Date()
      }
    ]
  };
  
  return sources[molecule] || sources.aspirin;
};

const getMolecularProperties = (molecule: string): MolecularProperties => {
  const properties: { [key: string]: MolecularProperties } = {
    aspirin: {
      smiles: 'CC(=O)OC1=CC=CC=C1C(=O)O',
      iupac: '2-acetoxybenzoic acid',
      molecularFormula: 'C9H8O4',
      averageMolarMass: 180.157,
      logP: 1.19,
      tpsa: 43.37,
      hydrogenBondDonors: 1,
      hydrogenBondAcceptors: 4,
      rotatableBonds: 2,
      aromaticRings: 1,
      molecularWeight: 180.157,
      density: 1.40,
      meltingPoint: 135,
      boilingPoint: 140
    },
    warfarin: {
      smiles: 'CC(=O)CC(C1=CC=CC=C1)C2=C(C3=CC=CC=C3O2)O',
      iupac: '4-hydroxy-3-(3-oxo-1-phenylbutyl)-2H-chromen-2-one',
      molecularFormula: 'C19H16O4',
      averageMolarMass: 308.33,
      logP: 2.70,
      tpsa: 63.60,
      hydrogenBondDonors: 1,
      hydrogenBondAcceptors: 4,
      rotatableBonds: 4,
      aromaticRings: 3,
      molecularWeight: 308.33,
      density: 1.32,
      meltingPoint: 161,
      boilingPoint: 545
    },
    ibuprofen: {
      smiles: 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O',
      iupac: '2-(4-isobutylphenyl)propanoic acid',
      molecularFormula: 'C13H18O2',
      averageMolarMass: 206.28,
      logP: 3.97,
      tpsa: 37.30,
      hydrogenBondDonors: 1,
      hydrogenBondAcceptors: 2,
      rotatableBonds: 4,
      aromaticRings: 1,
      molecularWeight: 206.28,
      density: 1.03,
      meltingPoint: 75,
      boilingPoint: 157
    },
    caffeine: {
      smiles: 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C',
      iupac: '1,3,7-trimethylpurine-2,6-dione',
      molecularFormula: 'C8H10N4O2',
      averageMolarMass: 194.19,
      logP: -0.07,
      tpsa: 58.44,
      hydrogenBondDonors: 0,
      hydrogenBondAcceptors: 6,
      rotatableBonds: 0,
      aromaticRings: 2,
      molecularWeight: 194.19,
      density: 1.23,
      meltingPoint: 235,
      boilingPoint: 178
    },
    metformin: {
      smiles: 'CN(C)C(=N)N=C(N)N',
      iupac: 'N,N-dimethylimidodicarbonimidic diamide',
      molecularFormula: 'C4H11N5',
      averageMolarMass: 129.16,
      logP: -0.8,
      tpsa: 86.99,
      hydrogenBondDonors: 3,
      hydrogenBondAcceptors: 5,
      rotatableBonds: 0,
      aromaticRings: 0,
      molecularWeight: 129.16,
      density: 1.45,
      meltingPoint: 223,
      boilingPoint: 330
    },
    atorvastatin: {
      smiles: 'CC(C)(C)OC(=O)N(CC1=CC=C(C=C1)C2=CC=CC=C2)C(=O)C(CC(=O)O)C3=CC=CC=C3',
      iupac: 'calcium (3R,5R)-7-[2-(4-fluorophenyl)-3-phenyl-4-(phenylcarbamoyl)-5-propan-2-yl-1H-pyrrol-1-yl]-3,5-dihydroxyheptanoate',
      molecularFormula: 'C33H35FN2O5',
      averageMolarMass: 558.64,
      logP: 4.1,
      tpsa: 112.00,
      hydrogenBondDonors: 2,
      hydrogenBondAcceptors: 7,
      rotatableBonds: 8,
      aromaticRings: 3,
      molecularWeight: 558.64,
      density: 1.22,
      meltingPoint: 159,
      boilingPoint: 555
    },
    simvastatin: {
      smiles: 'CC(C)C1=CC=C(C=C1)C2=C(C(=O)OC2)C(=O)O',
      iupac: 'methyl (1S,3R,7S,8S,8aR)-8-[2-[(2R,4R)-4-hydroxy-6-oxo-2H-pyran-2-yl]ethyl]-3,7-dimethyl-1,2,3,7,8,8a-hexahydronaphthalen-1-yl 2,2-dimethylbutanoate',
      molecularFormula: 'C25H38O5',
      averageMolarMass: 418.57,
      logP: 4.7,
      tpsa: 72.83,
      hydrogenBondDonors: 1,
      hydrogenBondAcceptors: 5,
      rotatableBonds: 6,
      aromaticRings: 0,
      molecularWeight: 418.57,
      density: 1.05,
      meltingPoint: 135,
      boilingPoint: 445
    },
    paracetamol: {
      smiles: 'CC(=O)NC1=CC=C(C=C1)O',
      iupac: 'N-(4-hydroxyphenyl)acetamide',
      molecularFormula: 'C8H9NO2',
      averageMolarMass: 151.16,
      logP: 0.46,
      tpsa: 49.33,
      hydrogenBondDonors: 2,
      hydrogenBondAcceptors: 3,
      rotatableBonds: 1,
      aromaticRings: 1,
      molecularWeight: 151.16,
      density: 1.26,
      meltingPoint: 169,
      boilingPoint: 420
    }
  };
  
  return properties[molecule] || properties.aspirin;
};

// Mock data
const mockPromptHistories: PromptHistory[] = [
  {
    id: '1',
    title: 'Blood-brain barrier permeability',
    prompt: 'Can aspirin cross the blood-brain barrier?',
    agentMode: 'single-agent',
    timestamp: new Date('2024-01-15T10:30:00'),
    processingTime: 3.2,
    knowledgeSources: getKnowledgeSources('aspirin'),
    molecularProperties: getMolecularProperties('aspirin')
  },
  {
    id: '2',
    title: 'Drug-drug interaction analysis',
    prompt: 'What happens when warfarin and aspirin are taken together?',
    agentMode: 'multi-agent',
    timestamp: new Date('2024-01-15T09:15:00'),
    processingTime: 4.8,
    knowledgeSources: getKnowledgeSources('warfarin'),
    molecularProperties: getMolecularProperties('warfarin')
  },
  {
    id: '3',
    title: 'Molecular solubility prediction',
    prompt: 'What is the aqueous solubility of ibuprofen at pH 7.4?',
    agentMode: 'single-agent',
    timestamp: new Date('2024-01-14T16:45:00'),
    processingTime: 2.1,
    knowledgeSources: getKnowledgeSources('ibuprofen'),
    molecularProperties: getMolecularProperties('ibuprofen')
  },
  {
    id: '4',
    title: 'Metabolic pathway analysis',
    prompt: 'How is acetaminophen metabolized in the liver?',
    agentMode: 'multi-agent',
    timestamp: new Date('2024-01-14T14:20:00'),
    processingTime: 5.3,
    knowledgeSources: getKnowledgeSources('paracetamol'),
    molecularProperties: getMolecularProperties('paracetamol')
  },
  {
    id: '5',
    title: 'Protein binding affinity',
    prompt: 'What is the plasma protein binding percentage of digoxin?',
    agentMode: 'single-agent',
    timestamp: new Date('2024-01-13T11:10:00'),
    processingTime: 2.7,
    knowledgeSources: getKnowledgeSources('aspirin'),
    molecularProperties: getMolecularProperties('aspirin')
  },
  {
    id: '6',
    title: 'Molecular structure analysis',
    prompt: 'Analyze the molecular structure and properties of caffeine',
    agentMode: 'multi-agent',
    timestamp: new Date('2024-01-13T08:45:00'),
    processingTime: 3.8,
    knowledgeSources: getKnowledgeSources('caffeine'),
    molecularProperties: getMolecularProperties('caffeine')
  },
  {
    id: '7',
    title: 'Drug-likeness assessment',
    prompt: 'Evaluate the drug-likeness of metformin using Lipinski\'s Rule of Five',
    agentMode: 'single-agent',
    timestamp: new Date('2024-01-12T15:20:00'),
    processingTime: 2.4,
    knowledgeSources: getKnowledgeSources('metformin'),
    molecularProperties: getMolecularProperties('metformin')
  },
  {
    id: '8',
    title: 'Pharmacokinetic modeling',
    prompt: 'What are the ADMET properties of atorvastatin?',
    agentMode: 'multi-agent',
    timestamp: new Date('2024-01-12T11:30:00'),
    processingTime: 4.2,
    knowledgeSources: getKnowledgeSources('atorvastatin'),
    molecularProperties: getMolecularProperties('atorvastatin')
  },
  {
    id: '9',
    title: 'Solubility enhancement',
    prompt: 'How can we improve the aqueous solubility of simvastatin?',
    agentMode: 'single-agent',
    timestamp: new Date('2024-01-11T16:15:00'),
    processingTime: 3.1,
    knowledgeSources: getKnowledgeSources('simvastatin'),
    molecularProperties: getMolecularProperties('simvastatin')
  },
  {
    id: '10',
    title: 'Toxicity prediction',
    prompt: 'Predict the hepatotoxicity risk of paracetamol metabolites',
    agentMode: 'multi-agent',
    timestamp: new Date('2024-01-11T09:45:00'),
    processingTime: 5.7,
    knowledgeSources: getKnowledgeSources('paracetamol'),
    molecularProperties: getMolecularProperties('paracetamol')
  }
];

const mockThinkingSteps: ThinkingStep[] = [
  {
    id: '1',
    content: 'Initializing molecular analysis framework...',
    timestamp: new Date()
  },
  {
    id: '2',
    content: 'Retrieving molecular structure from chemical database...',
    timestamp: new Date()
  },
  {
    id: '3',
    content: 'Calculating molecular weight and lipophilicity (LogP)...',
    timestamp: new Date()
  },
  {
    id: '4',
    content: 'Analyzing hydrogen bond donors and acceptors...',
    timestamp: new Date()
  },
  {
    id: '5',
    content: 'Computing topological polar surface area (TPSA)...',
    timestamp: new Date()
  },
  {
    id: '6',
    content: 'Evaluating blood-brain barrier permeability using QSAR models...',
    timestamp: new Date()
  },
  {
    id: '7',
    content: 'Cross-referencing with known BBB penetration data...',
    timestamp: new Date()
  },
  {
    id: '8',
    content: 'Generating comprehensive molecular analysis report...',
    timestamp: new Date()
  }
];

const mockScientistAnswers: ScientistAnswer[] = [
  {
    id: '1',
    scientistName: 'Dr. Sarah Chen',
    content: 'Based on molecular properties analysis, aspirin has a LogP of 1.19 and TPSA of 43.37 Å². The low molecular weight (180.16 g/mol) and moderate lipophilicity suggest limited BBB penetration. The carboxylic acid group increases polarity, reducing brain uptake potential.',
    timestamp: new Date()
  },
  {
    id: '2',
    scientistName: 'Dr. Michael Rodriguez',
    content: 'From a pharmacokinetic perspective, aspirin\'s plasma protein binding of 80-90% significantly limits free drug concentration available for BBB crossing. The compound follows Lipinski\'s Rule of Five but fails the BBB-specific criteria due to high polarity and hydrogen bonding capacity.',
    timestamp: new Date()
  },
  {
    id: '3',
    scientistName: 'Dr. Emily Watson',
    content: 'QSAR modeling indicates aspirin has a BBB permeability score of 0.23 (scale 0-1), classifying it as poorly brain-penetrant. The aromatic ring system and polar functional groups create unfavorable interactions with BBB efflux transporters, particularly P-glycoprotein.',
    timestamp: new Date()
  }
];

// Mock API functions
export const mockApi = {
  // Get prompt histories
  getPromptHistories: async (): Promise<PromptHistory[]> => {
    await new Promise(resolve => setTimeout(resolve, 500));
    return [...mockPromptHistories];
  },

  // Process a new prompt
  processPrompt: async (prompt: string, agentMode: AgentMode): Promise<ChatSession> => {
    const startTime = Date.now();
    
    // Simulate thinking process streaming
    const thinkingSteps: ThinkingStep[] = [];
    for (let i = 0; i < mockThinkingSteps.length; i++) {
      await new Promise(resolve => setTimeout(resolve, 1000));
      thinkingSteps.push({
        ...mockThinkingSteps[i],
        id: `thinking-${Date.now()}-${i}`,
        timestamp: new Date()
      });
    }

    const processingTime = (Date.now() - startTime) / 1000;

    // Generate context-aware responses based on the prompt
    const generateResponse = (prompt: string, agentMode: AgentMode) => {
      const lowerPrompt = prompt.toLowerCase();
      
      if (lowerPrompt.includes('blood-brain barrier') || lowerPrompt.includes('bbb')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Based on comprehensive molecular analysis by our expert panel, aspirin demonstrates limited blood-brain barrier permeability. The compound\'s LogP of 1.19, TPSA of 43.37 Å², and high plasma protein binding (80-90%) significantly restrict brain uptake. QSAR modeling indicates a BBB permeability score of 0.23, classifying it as poorly brain-penetrant due to unfavorable interactions with efflux transporters.'
            : 'Molecular analysis reveals that aspirin has limited blood-brain barrier permeability. Key factors include moderate lipophilicity (LogP: 1.19), high polar surface area (43.37 Å²), and extensive plasma protein binding. The carboxylic acid group increases polarity, reducing brain uptake potential. QSAR models predict poor BBB penetration with a score of 0.23.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis involved molecular weight calculation (180.16 g/mol), lipophilicity assessment using LogP, TPSA computation, hydrogen bonding analysis, and QSAR modeling for BBB permeability prediction. The compound\'s polar nature and protein binding characteristics limit brain penetration.'
            : undefined,
          molecule: 'aspirin'
        };
      } else if (lowerPrompt.includes('warfarin') && lowerPrompt.includes('aspirin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Critical drug-drug interaction analysis reveals that concurrent use of warfarin and aspirin significantly increases bleeding risk. Both compounds inhibit platelet function through different mechanisms: aspirin irreversibly inhibits COX-1, while warfarin blocks vitamin K-dependent clotting factors. The combination can lead to synergistic anticoagulation effects, requiring careful INR monitoring and dose adjustments.'
            : 'Warfarin and aspirin exhibit a clinically significant drug-drug interaction. Both affect hemostasis through different pathways - aspirin inhibits platelet aggregation while warfarin reduces clotting factor synthesis. Concurrent use increases bleeding risk and requires close monitoring of INR levels and bleeding parameters.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis covered pharmacokinetic interactions, pharmacodynamic effects on hemostasis, protein binding competition, and clinical outcome predictions. Both drugs affect different aspects of the coagulation cascade, creating additive anticoagulant effects.'
            : undefined,
          molecule: 'warfarin'
        };
      } else if (lowerPrompt.includes('solubility') && lowerPrompt.includes('ibuprofen')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Aqueous solubility analysis of ibuprofen at pH 7.4 reveals poor water solubility (0.021 mg/mL) due to its lipophilic nature (LogP: 3.97). The compound exists primarily in its ionized form at physiological pH, with solubility increasing with pH due to deprotonation of the carboxylic acid group. Formulation strategies including salt formation or complexation are typically required for oral delivery.'
            : 'Ibuprofen exhibits poor aqueous solubility at pH 7.4 (0.021 mg/mL) due to high lipophilicity (LogP: 3.97). The compound\'s solubility is pH-dependent, increasing with higher pH values as the carboxylic acid group becomes ionized. This low solubility often necessitates formulation modifications for effective oral absorption.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Solubility analysis involved pH-solubility profiling, ionization state calculation, lipophilicity assessment, and Henderson-Hasselbalch equation application. The compound\'s poor water solubility at physiological pH is primarily due to its hydrophobic nature and limited ionization.'
            : undefined,
          molecule: 'ibuprofen'
        };
      } else if (lowerPrompt.includes('caffeine')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Caffeine analysis reveals a purine alkaloid with excellent bioavailability (99%) and blood-brain barrier penetration. The compound\'s LogP of -0.07 and TPSA of 58.44 Å² indicate good water solubility and moderate polarity. Caffeine acts as a competitive antagonist at adenosine A1 and A2A receptors, explaining its stimulant effects.'
            : 'Caffeine is a purine alkaloid with molecular formula C8H10N4O2, showing excellent oral bioavailability and blood-brain barrier penetration. The compound\'s moderate polarity and good water solubility contribute to its rapid absorption and distribution throughout the body.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis included purine ring structure identification, hydrogen bonding assessment, bioavailability prediction, and receptor interaction modeling. The compound\'s unique structure enables both good solubility and effective receptor binding.'
            : undefined,
          molecule: 'caffeine'
        };
      } else if (lowerPrompt.includes('metformin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Metformin analysis reveals an interesting case where the compound violates Lipinski\'s Rule of Five (LogP: -0.8, MW: 129.16 g/mol) yet maintains good oral bioavailability. This is due to active transport via organic cation transporters (OCT1, OCT2) rather than passive diffusion. The compound\'s high polarity and extensive hydrogen bonding capacity explain its unique pharmacokinetic profile.'
            : 'Metformin demonstrates that drug-likeness rules can be violated while maintaining therapeutic efficacy. Despite high polarity (LogP: -0.8) and small molecular weight (129.16 g/mol), the compound achieves good bioavailability through active transport mechanisms rather than passive diffusion.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis involved drug-likeness assessment, transporter interaction modeling, and bioavailability prediction. The compound\'s unique absorption mechanism via OCT transporters explains its success despite violating traditional drug-likeness criteria.'
            : undefined,
          molecule: 'metformin'
        };
      } else if (lowerPrompt.includes('atorvastatin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Atorvastatin analysis reveals good ADMET properties with moderate oral bioavailability (12-14%) and extensive hepatic metabolism via CYP3A4. The compound\'s LogP of 4.1 and TPSA of 112.00 Å² indicate high lipophilicity and moderate polarity. As an HMG-CoA reductase inhibitor, atorvastatin effectively reduces cholesterol synthesis with manageable pharmacokinetic challenges.'
            : 'Atorvastatin shows favorable drug-like properties with good oral bioavailability and extensive hepatic metabolism. The compound\'s high lipophilicity (LogP: 4.1) and moderate polarity contribute to its effective tissue distribution and therapeutic activity as an HMG-CoA reductase inhibitor.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis included ADMET property assessment, CYP3A4 metabolism prediction, and HMG-CoA reductase binding affinity evaluation. The compound\'s balanced lipophilicity and polarity enable effective drug action with manageable pharmacokinetic profiles.'
            : undefined,
          molecule: 'atorvastatin'
        };
      } else if (lowerPrompt.includes('simvastatin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Simvastatin analysis reveals significant formulation challenges due to very poor aqueous solubility (0.003 mg/mL) and high lipophilicity (LogP: 4.7). The compound requires advanced formulation strategies including cyclodextrin complexation, solid dispersions, or self-emulsifying drug delivery systems for effective oral delivery. Despite solubility challenges, simvastatin remains an effective HMG-CoA reductase inhibitor.'
            : 'Simvastatin exhibits very poor aqueous solubility (0.003 mg/mL) due to high lipophilicity (LogP: 4.7), requiring specialized formulation approaches for oral delivery. The compound\'s hydrophobic nature necessitates solubility enhancement strategies to achieve therapeutic efficacy.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis focused on solubility assessment, formulation strategy evaluation, and bioavailability prediction. The compound\'s extreme lipophilicity requires innovative delivery approaches to overcome solubility limitations while maintaining therapeutic activity.'
            : undefined,
          molecule: 'simvastatin'
        };
      } else if (lowerPrompt.includes('paracetamol') || lowerPrompt.includes('acetaminophen')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Paracetamol toxicity analysis reveals the critical role of NAPQI (N-acetyl-p-benzoquinone imine) formation via CYP2E1 metabolism in hepatotoxicity. Under normal conditions, only 5-10% of paracetamol forms NAPQI, which is detoxified by glutathione conjugation. However, overdose leads to glutathione depletion, causing oxidative stress and liver damage. The compound\'s LogP of 0.46 and TPSA of 49.33 Å² indicate good bioavailability and moderate polarity.'
            : 'Paracetamol hepatotoxicity results from NAPQI metabolite formation when normal detoxification pathways are overwhelmed. The compound\'s good bioavailability (LogP: 0.46) and moderate polarity contribute to its therapeutic efficacy, but overdose can lead to severe liver damage through oxidative stress mechanisms.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis involved metabolic pathway identification, toxicity mechanism evaluation, and glutathione depletion modeling. The compound\'s therapeutic window depends on maintaining adequate glutathione levels for NAPQI detoxification.'
            : undefined,
          molecule: 'paracetamol'
        };
      } else {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? 'Comprehensive molecular analysis reveals complex structural characteristics with significant pharmaceutical implications. The compound demonstrates favorable drug-like properties including appropriate molecular weight, balanced lipophilicity, and good metabolic stability. Further analysis of specific molecular descriptors indicates promising therapeutic potential with manageable pharmacokinetic challenges.'
            : 'Molecular analysis indicates a well-structured compound with good pharmaceutical properties. The structure shows appropriate molecular weight, balanced lipophilicity, and favorable metabolic characteristics. Key molecular descriptors suggest good drug-like properties with potential for therapeutic application.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? 'Analysis included molecular weight calculation, lipophilicity assessment, functional group analysis, and drug-likeness evaluation using established criteria. The compound demonstrates favorable pharmaceutical properties with good potential for therapeutic development.'
            : undefined,
          molecule: 'aspirin'
        };
      }
    };

    const response = generateResponse(prompt, agentMode);

    const session: ChatSession = {
      id: `session-${Date.now()}`,
      prompt,
      agentMode,
      thinkingSteps,
      finalAnswer: response.finalAnswer,
      scientistAnswers: agentMode === 'multi-agent' ? mockScientistAnswers : undefined,
      thoughtProcessSummary: response.thoughtProcessSummary,
      knowledgeSources: getKnowledgeSources(response.molecule),
      molecularProperties: getMolecularProperties(response.molecule),
      processingTime,
      timestamp: new Date(),
      version: 1
    };

    // Add to prompt histories
    mockPromptHistories.unshift({
      id: session.id,
      title: prompt.substring(0, 50) + (prompt.length > 50 ? '...' : ''),
      prompt,
      agentMode,
      timestamp: session.timestamp,
      processingTime,
      knowledgeSources: session.knowledgeSources,
      molecularProperties: session.molecularProperties
    });

    return session;
  },

  // Regenerate response
  regenerateResponse: async (sessionId: string): Promise<ChatSession> => {
    const existingSession = mockPromptHistories.find(h => h.id === sessionId);
    if (!existingSession) {
      throw new Error('Session not found');
    }

    const startTime = Date.now();
    
    // Simulate thinking process streaming
    const thinkingSteps: ThinkingStep[] = [];
    for (let i = 0; i < mockThinkingSteps.length; i++) {
      await new Promise(resolve => setTimeout(resolve, 800));
      thinkingSteps.push({
        ...mockThinkingSteps[i],
        id: `thinking-${Date.now()}-${i}`,
        content: `[Regenerated] ${mockThinkingSteps[i].content}`,
        timestamp: new Date()
      });
    }

    const processingTime = (Date.now() - startTime) / 1000;

    // Generate context-aware regenerated response
    const generateRegeneratedResponse = (prompt: string, agentMode: AgentMode) => {
      const lowerPrompt = prompt.toLowerCase();
      
      if (lowerPrompt.includes('blood-brain barrier') || lowerPrompt.includes('bbb')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated BBB analysis confirms aspirin\'s limited brain penetration with refined QSAR modeling. Enhanced calculations show LogP of 1.19, TPSA of 43.37 Å², and BBB permeability score of 0.23. The compound\'s high plasma protein binding (80-90%) and polar functional groups create significant barriers to brain uptake, consistent with clinical observations.'
            : '[Regenerated] Updated molecular analysis confirms aspirin\'s poor BBB permeability. Refined calculations show LogP: 1.19, TPSA: 43.37 Å², and BBB score: 0.23. The compound\'s polar nature and extensive protein binding significantly limit brain penetration potential.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis used enhanced QSAR models, refined molecular descriptors, and improved BBB prediction algorithms. Results confirm limited brain penetration due to unfavorable physicochemical properties and efflux transporter interactions.'
            : undefined,
          molecule: 'aspirin'
        };
      } else if (lowerPrompt.includes('warfarin') && lowerPrompt.includes('aspirin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated drug interaction analysis confirms the critical bleeding risk associated with concurrent warfarin and aspirin therapy. Enhanced pharmacokinetic modeling shows synergistic anticoagulation effects requiring careful INR monitoring and dose adjustments.'
            : '[Regenerated] Updated analysis confirms the clinically significant drug-drug interaction between warfarin and aspirin, with enhanced risk assessment for bleeding complications requiring close monitoring.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis employed enhanced pharmacokinetic models and improved clinical outcome predictions for the warfarin-aspirin interaction.'
            : undefined,
          molecule: 'warfarin'
        };
      } else if (lowerPrompt.includes('solubility') && lowerPrompt.includes('ibuprofen')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated solubility analysis confirms ibuprofen\'s poor aqueous solubility at pH 7.4 (0.021 mg/mL) with enhanced pH-solubility profiling and improved formulation strategy recommendations.'
            : '[Regenerated] Updated analysis confirms ibuprofen\'s poor solubility characteristics with enhanced pH-dependency modeling and improved formulation approaches.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis used enhanced pH-solubility models and improved Henderson-Hasselbalch calculations for ibuprofen solubility prediction.'
            : undefined,
          molecule: 'ibuprofen'
        };
      } else if (lowerPrompt.includes('caffeine')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated caffeine analysis confirms excellent bioavailability (99%) and blood-brain barrier penetration with enhanced receptor binding studies and improved pharmacokinetic modeling.'
            : '[Regenerated] Updated analysis confirms caffeine\'s excellent bioavailability and receptor interaction profile with enhanced purine ring structure analysis.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis employed enhanced receptor binding models and improved bioavailability prediction algorithms for caffeine.'
            : undefined,
          molecule: 'caffeine'
        };
      } else if (lowerPrompt.includes('metformin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated metformin analysis confirms OCT transporter-mediated absorption with enhanced drug-likeness assessment and improved bioavailability prediction models.'
            : '[Regenerated] Updated analysis confirms metformin\'s unique absorption mechanism with enhanced transporter interaction modeling.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis used enhanced OCT transporter models and improved drug-likeness assessment algorithms for metformin.'
            : undefined,
          molecule: 'metformin'
        };
      } else if (lowerPrompt.includes('atorvastatin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated atorvastatin analysis confirms good ADMET properties with enhanced CYP3A4 metabolism modeling and improved HMG-CoA reductase binding predictions.'
            : '[Regenerated] Updated analysis confirms atorvastatin\'s favorable pharmacokinetic profile with enhanced metabolism prediction models.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis employed enhanced ADMET prediction models and improved CYP3A4 interaction algorithms for atorvastatin.'
            : undefined,
          molecule: 'atorvastatin'
        };
      } else if (lowerPrompt.includes('simvastatin')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated simvastatin analysis confirms very poor solubility (0.003 mg/mL) with enhanced formulation strategy recommendations and improved bioavailability prediction models.'
            : '[Regenerated] Updated analysis confirms simvastatin\'s solubility challenges with enhanced formulation approach recommendations.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis used enhanced solubility prediction models and improved formulation strategy algorithms for simvastatin.'
            : undefined,
          molecule: 'simvastatin'
        };
      } else if (lowerPrompt.includes('paracetamol') || lowerPrompt.includes('acetaminophen')) {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated paracetamol analysis confirms NAPQI-mediated hepatotoxicity with enhanced metabolic pathway modeling and improved glutathione depletion prediction algorithms.'
            : '[Regenerated] Updated analysis confirms paracetamol\'s toxicity mechanisms with enhanced metabolic pathway predictions.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis employed enhanced toxicity prediction models and improved glutathione depletion algorithms for paracetamol.'
            : undefined,
          molecule: 'paracetamol'
        };
      } else {
        return {
          finalAnswer: agentMode === 'multi-agent' 
            ? '[Regenerated] Updated molecular analysis using advanced computational models reveals enhanced structural insights. The compound demonstrates improved drug-like properties with refined molecular descriptors and updated pharmacokinetic predictions based on latest QSAR methodologies.'
            : '[Regenerated] Updated analysis using advanced computational methods confirms favorable molecular properties. Enhanced calculations show improved drug-likeness scores and refined pharmacokinetic predictions.',
          thoughtProcessSummary: agentMode === 'single-agent' 
            ? '[Regenerated] Updated analysis employed enhanced computational models, refined molecular descriptors, and improved prediction algorithms. Results confirm favorable pharmaceutical properties with updated drug-likeness assessments.'
            : undefined,
          molecule: 'aspirin'
        };
      }
    };

    const regeneratedResponse = generateRegeneratedResponse(existingSession.prompt, existingSession.agentMode);

    return {
      id: sessionId,
      prompt: existingSession.prompt,
      agentMode: existingSession.agentMode,
      thinkingSteps,
      finalAnswer: regeneratedResponse.finalAnswer,
      scientistAnswers: existingSession.agentMode === 'multi-agent' ? mockScientistAnswers.map(sa => ({
        ...sa,
        content: `[Updated Analysis] ${sa.content}`,
        timestamp: new Date()
      })) : undefined,
      thoughtProcessSummary: regeneratedResponse.thoughtProcessSummary,
      knowledgeSources: getKnowledgeSources(regeneratedResponse.molecule),
      molecularProperties: getMolecularProperties(regeneratedResponse.molecule),
      processingTime,
      timestamp: new Date(),
      version: 2
    };
  },

  // Get session by ID
  getSession: async (sessionId: string): Promise<ChatSession | null> => {
    await new Promise(resolve => setTimeout(resolve, 300));
    const history = mockPromptHistories.find(h => h.id === sessionId);
    if (!history) return null;

    return {
      id: history.id,
      prompt: history.prompt,
      agentMode: history.agentMode,
      thinkingSteps: mockThinkingSteps,
      finalAnswer: 'This is a mock final answer for the session.',
      scientistAnswers: history.agentMode === 'multi-agent' ? mockScientistAnswers : undefined,
      thoughtProcessSummary: history.agentMode === 'single-agent' ? 'Mock thought process summary.' : undefined,
      knowledgeSources: history.knowledgeSources,
      molecularProperties: history.molecularProperties,
      processingTime: history.processingTime || 0,
      timestamp: history.timestamp,
      version: 1
    };
  }
};
