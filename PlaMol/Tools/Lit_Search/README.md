# Literature Search Tool

A comprehensive literature search and question-answering tool for scientific research, fully integrated with PlaMol's configuration, logging, and LLM wrapper systems.

## Features

- 🔍 **Intelligent Keyword Extraction**: Uses LLM to extract relevant search terms from research queries
- 📚 **PubMed Integration**: Searches PubMed database for relevant scientific papers
- 🎯 **Semantic Ranking**: Ranks papers by semantic similarity using sentence transformers
- 📥 **PDF Download**: Automatically downloads full-text papers when available
- 💾 **Smart Caching**: Caches downloaded PDFs with configurable size and age limits
- 🧠 **Knowledge Base**: Creates vector embeddings for semantic search across paper content
- 💬 **Q&A with Citations**: Answers questions with proper DOI citations and formatted references
- 📊 **Streaming Support**: Real-time token streaming for LLM responses
- 📝 **Comprehensive Logging**: Detailed logging with hierarchical scopes

## Installation

The tool requires additional dependencies beyond the core PlaMol requirements:

```bash
pip install scikit-learn sentence-transformers paperscraper faiss-cpu
```

Or for GPU support:
```bash
pip install scikit-learn sentence-transformers paperscraper faiss-gpu
```

## Quick Start

```python
from PlaMol.Tools.Lit_Search.literature_search import LitSearchTool

# Initialize the tool
tool = LitSearchTool()

# Run the complete pipeline
results = tool.search_and_answer(
    query="Can daunorubicin cross the blood brain barrier?",
    top_k_papers=5,
    top_k_chunks=5
)

# Display results
if results['success']:
    print(results['formatted_answer'])
else:
    print(f"Error: {results['error']}")
```

## Configuration

The tool is configured through PlaMol's configuration system. Add to your config:

```python
# In your PlaMol configuration
lit_search = LitSearchToolConfig(
    enabled=True,
    llm_provider="groq",  # or "metis"
    model="llama-3.3-70b-versatile",
    temperature=0.3,
    top_k_papers=5,
    top_k_chunks=5,
    chunk_size=1000,
    chunk_overlap=200,
    enable_pdf_download=True,
    cache_dir=None,  # uses temp directory if None
    cache_max_size_mb=500,
    cache_max_age_days=30,
    embedding_model="sentence-transformers/all-MiniLM-L6-v2",
    similarity_threshold=0.3
)
```

## Usage Examples

### Basic Usage

```python
from PlaMol.Tools.Lit_Search.literature_search import LitSearchTool

tool = LitSearchTool()
results = tool.search_and_answer(
    query="What are the mechanisms of drug resistance in cancer?"
)

if results['success']:
    print(results['formatted_answer'])
```

### With Streaming

```python
from PlaMol.Tools.Lit_Search.literature_search import LitSearchTool
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler

handler = ConsoleStreamingHandler(prefix="Answer: ")
tool = LitSearchTool(stream=True, streaming_handler=handler)

results = tool.search_and_answer(
    query="How does metformin affect cellular metabolism?"
)
```

### Custom Cache Directory

```python
tool = LitSearchTool(cache_dir="/path/to/custom/cache")
```

### Step-by-Step Pipeline

```python
tool = LitSearchTool()
query = "What is the role of autophagy in neurodegeneration?"

# Step 1: Extract keywords
keywords = tool.extract_keywords(query)

# Step 2: Search PubMed
results_file = tool.search_pubmed(keywords)

# Step 3: Rank papers by relevance
top_papers = tool.vector_search_papers(query, results_file, top_k=5)

# Step 4: Download papers
paper_dir, papers_file = tool.download_papers(top_papers)

# Step 5: Create knowledge base
vectorstore, metadata = tool.create_knowledge_base(paper_dir, papers_file)

# Step 6: Answer question
answer = tool.answer_question(query, vectorstore, metadata)

# Step 7: Format with references
formatted = tool.format_answer_with_references(answer, papers_file)
print(formatted)
```

## API Reference

### LitSearchTool

Main class for literature search and Q&A.

#### Constructor

```python
LitSearchTool(
    stream: bool = False,
    streaming_handler: Optional[StreamingHandler] = None,
    cache_dir: Optional[str] = None
)
```

**Parameters:**
- `stream`: Enable streaming for LLM responses
- `streaming_handler`: Custom streaming handler (uses default if None)
- `cache_dir`: Custom cache directory (uses temp if None)

#### Methods

##### extract_keywords(query: str) -> List[List[str]]

Extract search keywords from a research query.

```python
keywords = tool.extract_keywords("Can aspirin prevent heart disease?")
# Returns: [["aspirin", "acetylsalicylic acid"], ["heart disease", "cardiovascular disease"], ...]
```

##### search_pubmed(keyword_lists: List[List[str]], output_filepath: Optional[str] = None) -> str

Search PubMed and return path to results file.

```python
results_file = tool.search_pubmed(keyword_lists)
```

##### vector_search_papers(query: str, jsonl_file_path: str, top_k: Optional[int] = None) -> List[Dict]

Rank papers by semantic similarity.

```python
top_papers = tool.vector_search_papers(query, results_file, top_k=5)
```

##### download_papers(papers: List[Dict], output_dir: Optional[str] = None) -> Tuple[str, str]

Download full papers (PDFs when available).

```python
paper_dir, papers_file = tool.download_papers(top_papers)
```

##### create_knowledge_base(paper_dir: str, top_papers_file: str) -> Tuple[FAISS, Dict]

Create vector database from papers.

```python
vectorstore, metadata = tool.create_knowledge_base(paper_dir, papers_file)
```

##### answer_question(question: str, vectorstore: FAISS, paper_metadata: Dict, top_k: Optional[int] = None) -> str

Generate answer with DOI citations.

```python
answer = tool.answer_question(query, vectorstore, metadata)
```

##### format_answer_with_references(answer: str, top_papers_file: str) -> str

Format answer with numbered references.

```python
formatted = tool.format_answer_with_references(answer, papers_file)
```

##### search_and_answer(query: str, output_dir: Optional[str] = None, top_k_papers: Optional[int] = None, top_k_chunks: Optional[int] = None) -> Dict

Complete pipeline from query to formatted answer.

```python
results = tool.search_and_answer(
    query="Your research question",
    top_k_papers=5,
    top_k_chunks=5
)
```

**Returns:**
```python
{
    'query': str,
    'success': bool,
    'error': Optional[str],
    'search_results_file': Optional[str],
    'top_papers': Optional[List[Dict]],
    'paper_dir': Optional[str],
    'knowledge_base': Optional[Tuple[FAISS, Dict]],
    'answer_with_dois': Optional[str],
    'formatted_answer': Optional[str]
}
```

## Cache Management

The tool automatically manages a persistent cache of downloaded PDFs to avoid redundant downloads:

### How Caching Works

1. **Check Before Download**: Before downloading any PDF, the tool checks if it's already cached
2. **Reuse Cached PDFs**: If found and not expired, the cached version is copied to the working directory
3. **Download New**: Only PDFs not in cache or expired are downloaded
4. **Auto-Cache**: Newly downloaded PDFs are automatically added to the cache
5. **LRU Eviction**: When cache exceeds size limit, oldest (least recently used) PDFs are removed

### Cache Configuration

- **Location**: `cache_dir/pdfs/` - Configurable via `cache_dir` parameter or config (defaults to system temp directory)
- **Size Limit**: Default 500 MB (configurable via `cache_max_size_mb`)
- **Age Limit**: Default 30 days (configurable via `cache_max_age_days`)
- **Cleanup**: Automatic on initialization
  - Removes PDFs older than age limit
  - Removes oldest PDFs if over size limit (LRU based on modification time)
  - Access times updated when PDFs are reused

### Cache Benefits

- **Faster Results**: Cached PDFs are available instantly
- **Reduced Bandwidth**: No redundant downloads
- **Cost Savings**: Fewer API calls to paper repositories
- **Offline Access**: Previously downloaded papers remain available

### Manual Operations

```python
# Clean cache manually
tool._clean_cache()

# Check if a specific DOI is cached
cached_path = tool._get_cached_pdf_path("10.1234/example.doi")
if cached_path:
    print(f"PDF is cached at: {cached_path}")
```

### Cache Statistics

The tool logs cache statistics after each operation:
- Number of PDFs reused from cache
- Number of PDFs newly downloaded
- Total cache size and PDF count

## Logging

All operations are logged with the scope `"lit_search_tool"`. Configure logging through PlaMol's logging system:

```python
from PlaMol.utils.logger import get_logger

logger = get_logger()
logger.set_level("DEBUG")  # For detailed logs
```

## Integration with PlaMol

The tool follows PlaMol conventions:

- **Configuration**: Uses `get_lit_search_config()` from PlaMol config system
- **LLM Wrappers**: Uses `GroqWrapper` or `MetisWrapper` based on config
- **Logging**: Uses PlaMol logger with hierarchical scopes
- **Streaming**: Compatible with PlaMol streaming handlers

## Performance Considerations

- **Embedding Model**: Loaded lazily on first use
- **Caching**: Reduces redundant PDF downloads
- **Batch Processing**: Processes multiple papers efficiently
- **Vector Search**: Uses FAISS for fast similarity search

## Limitations

- Requires internet connection for PubMed search and PDF downloads
- PDF download success depends on paper availability and licensing
- Falls back to abstracts when PDFs unavailable
- Answer quality depends on paper relevance and LLM capabilities

## Troubleshooting

### No papers found
- Check keyword extraction results
- Try broader search terms
- Verify internet connection

### PDF downloads fail
- This is normal for many papers (paywall/licensing)
- Tool automatically falls back to abstracts
- Consider institutional access via proxy

### Cache fills up quickly
- Adjust `cache_max_size_mb` in config
- Reduce `cache_max_age_days` for more aggressive cleanup
- Manually clean cache: `tool._clean_cache()`

### Out of memory
- Reduce `top_k_papers` and `top_k_chunks`
- Use smaller `chunk_size`
- Clear cache between runs

## Examples

See `example_usage.py` for comprehensive examples including:
- Basic usage
- Streaming
- Step-by-step pipeline
- Custom cache directory
- Keyword extraction only

## License

Part of the PlaMol project. See main project LICENSE file.

## Citation

If you use this tool in your research, please cite the PlaMol project and the underlying tools:
- PubMed API (NCBI)
- paperscraper
- sentence-transformers
- FAISS

## Support

For issues, questions, or contributions, please refer to the main PlaMol repository.

