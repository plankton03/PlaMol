# PlaMol Frontend

A ChatGPT-like interface for molecular analysis built with React and TypeScript.

## Features

- **Burger Menu Sidebar**: Left sidebar with prompt history and navigation
- **Agent Mode Selection**: Toggle between single-agent and multi-agent modes
- **Streaming Thinking Process**: Real-time display of AI thinking steps
- **Review Section**: Comprehensive results display with different layouts for each mode
- **Multi-Agent Mode**: Shows expert analysis from multiple scientists
- **Single-Agent Mode**: Displays thought process summary
- **Interactive Controls**: Regenerate, like/dislike, and version navigation buttons
- **Responsive Design**: Works on desktop and mobile devices

## Getting Started

### Prerequisites

- Node.js 18+ 
- npm or yarn

### Quick Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Run the setup script:
   ```bash
   ./setup.sh
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

4. Open your browser and navigate to `http://localhost:3000`

### Manual Installation

If you prefer to install manually:

1. Install Node.js 18+ from [nodejs.org](https://nodejs.org/) or use a version manager:
   ```bash
   # Using nvm (recommended)
   curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
   nvm install 18
   nvm use 18
   ```

2. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

3. Install dependencies:
   ```bash
   npm install
   ```

4. Start the development server:
   ```bash
   npm run dev
   ```

5. Open your browser and navigate to `http://localhost:3000`

### Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## Project Structure

```
src/
├── components/          # React components
│   ├── Sidebar.tsx     # Left sidebar with history
│   ├── ChatSection.tsx # Main chat interface
│   ├── ReviewSection.tsx # Results review interface
│   ├── ThinkingProcess.tsx # Streaming thinking display
│   └── ScientistAnswerBox.tsx # Individual scientist responses
├── services/           # API and data services
│   └── mockApi.ts     # Mock backend implementation
├── types/             # TypeScript type definitions
│   └── index.ts       # Application types
├── App.tsx            # Main application component
├── main.tsx           # Application entry point
└── index.css          # Global styles and Tailwind CSS
```

## Mock Backend

The application includes a comprehensive mock backend that simulates:
- Prompt processing with streaming thinking steps
- Multi-agent and single-agent responses
- Session management and history
- Response regeneration
- Version control

## Technologies Used

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **Tailwind CSS** - Styling
- **Lucide React** - Icons
- **ESLint** - Code linting

## Features in Detail

### Agent Modes

**Single Agent Mode:**
- Shows a single AI response
- Displays thought process summary
- Simpler interface focused on individual analysis

**Multi-Agent Mode:**
- Shows responses from multiple expert scientists
- Displays individual expert analysis boxes
- More comprehensive collaborative approach

### Thinking Process

The application simulates real-time AI thinking by:
- Streaming thinking steps progressively
- Showing loading indicators
- Providing visual feedback during processing

### Review Interface

After processing, the interface switches to review mode with:
- Initial question display with metadata
- Final answer presentation
- Mode-specific content (scientist answers or thought summary)
- Interactive controls for feedback and regeneration

## Customization

The application uses Tailwind CSS for styling. Key customization points:
- Colors defined in `tailwind.config.js`
- Component styles in `src/index.css`
- Responsive breakpoints and spacing

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+
