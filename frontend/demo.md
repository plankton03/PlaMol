# PlaMol Frontend Demo

## Features Overview

### 1. Burger Menu Sidebar
- **Location**: Left side of the screen
- **Features**:
  - PlaMol logo and branding
  - "New Chat" button to start fresh conversations
  - Recent chat history with titles, agent modes, and timestamps
  - Processing time indicators
  - Responsive design (collapsible on mobile)

### 2. Chat Section
- **Agent Mode Dropdown**: Toggle between Single-Agent and Multi-Agent modes
- **Welcome Interface**: Clean, modern design with mode descriptions
- **Prompt Input**: Large textarea with placeholder text and keyboard shortcuts
- **Submit Button**: Send button with loading states

### 3. Thinking Process (Streaming)
- **Real-time Display**: Shows AI thinking steps progressively
- **Visual Indicators**: Loading spinners and checkmarks
- **Smooth Animations**: Fade-in effects for each step
- **Processing Feedback**: Clear indication of current progress

### 4. Review Section

#### Multi-Agent Mode:
- **Question Section**: Shows initial prompt with metadata chips
- **Final Answer**: Comprehensive response from the AI system
- **Expert Analysis**: Three scientist answer boxes with:
  - Scientist names and avatars
  - Individual expert opinions
  - Timestamps
- **Control Buttons**: Regenerate, like/dislike, version navigation

#### Single-Agent Mode:
- **Question Section**: Same as multi-agent mode
- **Final Answer**: Single AI response
- **Thought Process Summary**: Detailed explanation of the AI's reasoning
- **Control Buttons**: Same as multi-agent mode

### 5. Interactive Controls
- **Regenerate Button**: Creates new versions of responses
- **Like/Dislike Buttons**: Feedback system with visual states
- **Version Navigation**: Left/right arrows to browse different versions
- **Version Counter**: Shows current version (e.g., "Version 2 of 3")

## Mock Data Examples

### Sample Prompts:
1. "What is the molecular structure of caffeine?"
2. "Analyze potential drug interactions between aspirin and ibuprofen"
3. "What are the chemical properties of ethanol?"

### Sample Thinking Steps:
1. "Analyzing the molecular structure..."
2. "Identifying functional groups and bonding patterns..."
3. "Calculating molecular properties..."
4. "Generating final analysis..."

### Sample Scientist Responses:
- **Dr. Sarah Chen**: Structural analysis expert
- **Dr. Michael Rodriguez**: Pharmaceutical specialist
- **Dr. Emily Watson**: Electronic properties expert

## User Flow

1. **Start**: User sees welcome screen with mode selection
2. **Input**: User types a molecular analysis question
3. **Processing**: System shows streaming thinking process
4. **Results**: Interface switches to review mode with comprehensive results
5. **Interaction**: User can regenerate, provide feedback, or navigate versions
6. **History**: Session is saved to sidebar for future reference

## Technical Features

- **Responsive Design**: Works on desktop, tablet, and mobile
- **TypeScript**: Full type safety throughout the application
- **Modern UI**: Clean, professional design with Tailwind CSS
- **Smooth Animations**: Fade-in effects and loading states
- **Accessibility**: Proper ARIA labels and keyboard navigation
- **Mock Backend**: Comprehensive simulation of real API calls

## Getting Started

1. Run the setup script: `./setup.sh`
2. Start the dev server: `npm run dev`
3. Open `http://localhost:3000`
4. Try asking: "What is the molecular structure of caffeine?"
5. Switch between single-agent and multi-agent modes
6. Explore the review interface and interactive controls
