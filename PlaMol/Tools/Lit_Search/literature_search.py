"""
Literature Search and Question-Answering Tool

This module provides a complete literature search pipeline for:
1. Extracting keywords from research queries using LLM
2. Performing literature search on PubMed
3. Finding most relevant papers using semantic search
4. Creating a knowledge base from papers
5. Answering questions with proper citations

Refactored to use PlaMol conventions:
- Configuration system integration
- LLM wrapper usage (GroqWrapper/MetisWrapper)
- Proper logging with scopes
- Temp directory management with caching
- Streaming support
"""

# Standard library imports
import os
import json
import re
import ast
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Union, Optional, Dict, Any, Tuple

# Third-party imports
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

# LangChain imports
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

# Paperscraper imports
from paperscraper.pubmed import get_and_dump_pubmed_papers
from paperscraper.pdf import save_pdf_from_dump

# PlaMol imports
from PlaMol.config import get_lit_search_config, LitSearchToolConfig
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from PlaMol.wrappers.metis_wrapper import MetisWrapper
from PlaMol.wrappers.streaming_handler import StreamingHandler
from PlaMol.utils.logger import PlaMolLogger, get_logger


class LitSearchTool:
    """
    Literature Search Tool for scientific paper retrieval and Q&A.
    
    This tool provides a complete pipeline for literature search including:
    - Keyword extraction from queries
    - PubMed paper search
    - Semantic similarity ranking
    - PDF download with caching
    - Knowledge base creation
    - Question answering with citations
    """
    
    def __init__(
        self,
        stream: bool = False,
        streaming_handler: Optional[StreamingHandler] = None,
        scope: Optional[str] = None,
        cache_dir: Optional[str] = None,
        logger: Optional[PlaMolLogger] = None
    ):
        """
        Initialize the Literature Search Tool.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            cache_dir: Optional custom cache directory (defaults to temp)
        """
        # Set scope for logging
        self.scope = scope + ".lit_search_tool" if scope else "lit_search_tool"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        self.logger.info("Initializing LitSearchTool", scope=self.scope)
        
        # Get configuration
        try:
            self.config = get_lit_search_config()
            self.logger.info(
                f"Configuration loaded: model={self.config.model}, "
                f"top_k_papers={self.config.top_k_papers}",
                scope=self.scope
            )
        except Exception as e:
            self.logger.warning(
                f"Failed to load lit_search config, using defaults: {e}",
                scope=self.scope
            )
            self.config = LitSearchToolConfig()
        
        # Initialize LLM wrapper
        self.stream = stream
        self.streaming_handler = streaming_handler
        self._init_llm()
        
        # Initialize embedding model (lazy load)
        self._embedding_model = None
        
        # Setup cache directory
        self._setup_cache_dir(cache_dir)
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
            length_function=len,
        )
        
        self.logger.info("LitSearchTool initialized successfully", scope=self.scope)
    
    def _init_llm(self) -> None:
        """Initialize LLM wrapper based on configuration."""
        try:
            llm_provider = self.config.llm_provider
            model_name = self.config.model
            temperature = self.config.temperature
            
            self.logger.info(
                f"Initializing LLM: provider={llm_provider}, model={model_name}",
                scope=self.scope
            )
            
            if llm_provider == 'groq':
                self.llm = GroqWrapper(
                    model_name=model_name,
                    temperature=temperature,
                    stream=self.stream,
                    streaming_handler=self.streaming_handler
                )
            elif llm_provider == 'metis':
                self.llm = MetisWrapper(
                    model_name=model_name,
                    temperature=temperature,
                    stream=self.stream,
                    streaming_handler=self.streaming_handler
                )
            else:
                raise ValueError(f"Unsupported LLM provider: {llm_provider}")
            
            self.logger.info(f"LLM initialized: {llm_provider}/{model_name}", scope=self.scope)
            
        except Exception as e:
            self.logger.error(f"Failed to initialize LLM: {e}", scope=self.scope)
            raise
    
    def _setup_cache_dir(self, cache_dir: Optional[str] = None) -> None:
        """
        Setup cache directory for PDFs with size management.
        
        Args:
            cache_dir: Optional custom cache directory
        """
        if cache_dir:
            self.cache_dir = Path(cache_dir)
        elif self.config.cache_dir:
            self.cache_dir = Path(self.config.cache_dir)
        else:
            # Use temp directory
            self.cache_dir = Path(tempfile.gettempdir()) / "plamol_lit_search_cache"
        
        # Create cache directory if it doesn't exist
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Cache directory: {self.cache_dir}", scope=self.scope)
        
        # Clean old cache files
        self._clean_cache()
    
    def _clean_cache(self) -> None:
        """Clean old cached files based on age and size limits."""
        try:
            self.logger.info("Cleaning PDF cache", scope=self.scope)
            
            # Focus on the PDFs directory
            pdf_cache_dir = self.cache_dir / "pdfs"
            if not pdf_cache_dir.exists():
                self.logger.info("PDF cache directory doesn't exist yet, skipping cleanup", scope=self.scope)
                return
            
            max_age_days = self.config.cache_max_age_days
            max_size_bytes = self.config.cache_max_size_mb * 1024 * 1024
            
            now = datetime.now()
            cutoff_time = now - timedelta(days=max_age_days)
            
            # Get all PDF files with their stats
            files_info = []
            total_size = 0
            
            for file_path in pdf_cache_dir.glob("*.pdf"):
                if file_path.is_file():
                    stat = file_path.stat()
                    mtime = datetime.fromtimestamp(stat.st_mtime)
                    size = stat.st_size
                    
                    total_size += size
                    files_info.append({
                        'path': file_path,
                        'mtime': mtime,
                        'size': size
                    })
            
            if not files_info:
                self.logger.info("No cached PDFs found", scope=self.scope)
                return
            
            # Remove files older than max_age
            removed_count = 0
            for file_info in files_info[:]:
                if file_info['mtime'] < cutoff_time:
                    try:
                        file_info['path'].unlink()
                        total_size -= file_info['size']
                        files_info.remove(file_info)
                        removed_count += 1
                    except Exception as e:
                        self.logger.warning(
                            f"Failed to remove old file {file_info['path'].name}: {e}",
                            scope=self.scope
                        )
            
            if removed_count > 0:
                self.logger.info(
                    f"Removed {removed_count} expired PDFs (older than {max_age_days} days)",
                    scope=self.scope
                )
            
            # If still over size limit, remove oldest files (LRU)
            if total_size > max_size_bytes:
                # Sort by modification time (oldest first)
                files_info.sort(key=lambda x: x['mtime'])
                
                size_removed = 0
                for file_info in files_info:
                    if total_size <= max_size_bytes:
                        break
                    
                    try:
                        file_size = file_info['size']
                        file_info['path'].unlink()
                        total_size -= file_size
                        size_removed += file_size
                        removed_count += 1
                    except Exception as e:
                        self.logger.warning(
                            f"Failed to remove file {file_info['path'].name}: {e}",
                            scope=self.scope
                        )
                
                if size_removed > 0:
                    self.logger.info(
                        f"Removed {removed_count} oldest PDFs ({size_removed / (1024*1024):.1f} MB) to stay under {self.config.cache_max_size_mb} MB limit",
                        scope=self.scope
                    )
            
            cache_size_mb = total_size / (1024 * 1024)
            pdf_count = len(files_info)
            self.logger.info(
                f"Cache status: {pdf_count} PDFs, {cache_size_mb:.2f} MB / {self.config.cache_max_size_mb} MB",
                scope=self.scope
            )
            
        except Exception as e:
            self.logger.error(f"Error cleaning cache: {e}", scope=self.scope)
    
    @property
    def embedding_model(self) -> SentenceTransformer:
        """Lazy load embedding model."""
        if self._embedding_model is None:
            self.logger.info(
                f"Loading embedding model: {self.config.embedding_model}",
                scope=self.scope
            )
            self._embedding_model = SentenceTransformer(self.config.embedding_model)
            self.logger.info("Embedding model loaded", scope=self.scope)
        return self._embedding_model
    
    # =============================================================================
    # CACHE MANAGEMENT HELPERS
    # =============================================================================
    
    def _sanitize_doi(self, doi: str) -> str:
        """
        Sanitize DOI for use as filename.
        
        Args:
            doi: DOI string
            
        Returns:
            Sanitized DOI safe for filesystem
        """
        return doi.replace('/', '_').replace(':', '_').replace('\\', '_')
    
    def _get_cached_pdf_path(self, doi: str) -> Optional[Path]:
        """
        Get path to cached PDF if it exists and is not too old.
        
        Args:
            doi: Paper DOI
            
        Returns:
            Path to cached PDF or None if not found/expired
        """
        if not doi:
            return None
        
        # Create expected cache path
        sanitized_doi = self._sanitize_doi(doi)
        # Store PDFs directly in cache_dir/pdfs/
        pdf_cache_dir = self.cache_dir / "pdfs"
        cached_pdf = pdf_cache_dir / f"{sanitized_doi}.pdf"
        
        if not cached_pdf.exists():
            return None
        
        # Check if file is too old
        try:
            mtime = datetime.fromtimestamp(cached_pdf.stat().st_mtime)
            age_days = (datetime.now() - mtime).days
            
            if age_days > self.config.cache_max_age_days:
                self.logger.info(
                    f"Cached PDF for DOI {doi} is {age_days} days old (max: {self.config.cache_max_age_days}), will re-download",
                    scope=self.scope
                )
                return None
            
            return cached_pdf
            
        except Exception as e:
            self.logger.warning(
                f"Error checking cached PDF for DOI {doi}: {e}",
                scope=self.scope
            )
            return None
    
    def _update_pdf_access_time(self, pdf_path: Path) -> None:
        """
        Update the access time of a cached PDF (for LRU management).
        
        Args:
            pdf_path: Path to the PDF file
        """
        try:
            # Update both access and modification time to current time
            now = datetime.now().timestamp()
            os.utime(pdf_path, (now, now))
        except Exception as e:
            self.logger.warning(
                f"Failed to update access time for {pdf_path}: {e}",
                scope=self.scope
            )
    
    def _cache_pdf(self, doi: str, pdf_source_path: Path) -> Optional[Path]:
        """
        Copy a PDF to the cache directory.
        
        Args:
            doi: Paper DOI
            pdf_source_path: Path to the source PDF file
            
        Returns:
            Path to cached PDF or None if failed
        """
        if not doi or not pdf_source_path.exists():
            return None
        
        try:
            # Create PDF cache directory
            pdf_cache_dir = self.cache_dir / "pdfs"
            pdf_cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Create cache path
            sanitized_doi = self._sanitize_doi(doi)
            cached_pdf = pdf_cache_dir / f"{sanitized_doi}.pdf"
            
            # Copy to cache
            shutil.copy2(pdf_source_path, cached_pdf)
            
            self.logger.info(
                f"Cached PDF for DOI {doi}",
                scope=self.scope
            )
            
            return cached_pdf
            
        except Exception as e:
            self.logger.warning(
                f"Failed to cache PDF for DOI {doi}: {e}",
                scope=self.scope
            )
            return None
    
    # =============================================================================
    # KEYWORD EXTRACTION
    # =============================================================================
    
    def extract_keywords(self, query: str) -> List[List[str]]:
        """
        Extract relevant keywords from a research query using LLM.
        
        Args:
            query: Research question or topic
            
        Returns:
            List of keyword bundles (each bundle contains synonyms)
        """
        self.logger.info(f"Extracting keywords from query: '{query}'", scope=self.scope)
        
        prompt_template = PromptTemplate(
            input_variables=["query"],
            template="""You extract keyword bundles from a user's scientific query for use in Google Scholar–style searches.

OUTPUT FORMAT: Return ONLY a JSON array of arrays (no prose).
- Each inner array is a bundle of equivalent search terms (synonyms/aliases).
- Put the canonical term first, then 1–3 high-value synonyms.
- Use lowercase; only hyphens and spaces allowed.
- 2–5 bundles total; 2–4 terms per bundle.

BUNDLING RULES (chemistry-aware):
1) Molecules/compounds: include common name and authoritative name (IUPAC if known). Optionally add one widely used alias.
2) Concepts/phenomena: include the main phrase and a common variant (e.g., hyphenation) and optionally one well-known acronym.
3) Prefer specificity over breadth. Do not invent uncertain identifiers; avoid CAS numbers unless certain.

TASK: Given the user query, output ONLY the bundles JSON.

User query: "{query}"
"""
        )
        
        try:
            prompt = prompt_template.format(query=query)
            response = self.llm.invoke([HumanMessage(content=prompt)], _scope=self.scope)
            
            # Handle response - could be string or have .content
            if hasattr(response, 'content'):
                raw_keywords = response.content.strip()
            else:
                raw_keywords = str(response).strip()
            
            # Clean and parse keywords
            keyword_bundles = self._clean_keyword_bundles(raw_keywords)
            
            self.logger.info(
                f"Extracted {len(keyword_bundles)} keyword bundles: {keyword_bundles}",
                scope=self.scope
            )
            
            return keyword_bundles
            
        except Exception as e:
            self.logger.error(f"Error extracting keywords: {e}", scope=self.scope)
            raise
    
    def _clean_keyword_bundles(self, raw: Union[str, List[str]]) -> List[List[str]]:
        """
        Clean and parse keyword bundles from LLM response.
        
        Args:
            raw: Raw response from LLM (string or list of fragments)
            
        Returns:
            Cleaned keyword bundles
        """
        # Normalize into one string
        if isinstance(raw, list):
            s = ",".join(part.strip() for part in raw)
        else:
            s = raw

        # Remove optional prefix
        s = re.sub(r'^\s*Extracted keywords:\s*', '', s, flags=re.I).strip()

        # If it's actually a Python list literal, flatten it first
        try:
            lit = ast.literal_eval(s)
            if isinstance(lit, list) and all(isinstance(x, str) for x in lit):
                s = ",".join(x.strip() for x in lit)
        except Exception:
            pass

        # Ensure outer brackets
        if not s.startswith('['):
            s = '[' + s
        if not s.endswith(']'):
            s = s + ']'

        # Fix missing commas between arrays
        s = re.sub(r'"\s*\]\s*\[\s*"', '"],["', s)
        s = re.sub(r'\]\s*\[\s*', '],[', s)

        # Clean stray commas
        s = re.sub(r'\[\s*,', '[', s)
        s = re.sub(r',\s*\]', ']', s)

        # Parse as JSON
        try:
            bundles = json.loads(s)
        except json.JSONDecodeError:
            bundles = json.loads(s.replace("'", '"'))

        # Normalize: lowercase, strip, dedupe (preserve order)
        cleaned: List[List[str]] = []
        for bundle in bundles:
            if not isinstance(bundle, list):
                continue
            seen = set()
            out = []
            for term in bundle:
                if isinstance(term, str):
                    t = term.strip().lower()
                    if t and t not in seen:
                        seen.add(t)
                        out.append(t)
            if out:
                cleaned.append(out)

        return cleaned
    
    # =============================================================================
    # LITERATURE SEARCH
    # =============================================================================
    
    def search_pubmed(
        self,
        keyword_lists: List[List[str]],
        output_filepath: Optional[str] = None
    ) -> str:
        """
        Perform literature search using PubMed.
        
        Args:
            keyword_lists: List of keyword bundles for search
            output_filepath: Path to save search results (uses temp if None)
            
        Returns:
            Path to the JSONL file with search results
        """
        self.logger.info(
            f"Searching PubMed with {len(keyword_lists)} keyword groups",
            scope=self.scope
        )
        
        # Create output file path if not provided
        if output_filepath is None:
            temp_dir = Path(tempfile.mkdtemp(prefix="pubmed_search_"))
            output_filepath = str(temp_dir / "search_results.jsonl")
        
        self.logger.info(f"Output file: {output_filepath}", scope=self.scope)
        
        try:
            get_and_dump_pubmed_papers(keyword_lists, output_filepath=output_filepath)
            
            # Count results
            result_count = 0
            with open(output_filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        result_count += 1
            
            self.logger.info(
                f"PubMed search completed: {result_count} papers found",
                scope=self.scope
            )
            
            return output_filepath
            
        except Exception as e:
            self.logger.error(f"Error during PubMed search: {e}", scope=self.scope)
            raise
    
    def vector_search_papers(
        self,
        query: str,
        jsonl_file_path: str,
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform vector-based semantic search to find the most related papers.
        
        Args:
            query: Search query
            jsonl_file_path: Path to the JSONL file containing papers
            top_k: Number of top papers to return (uses config default if None)
            
        Returns:
            List of top_k most related papers with similarity scores
        """
        if top_k is None:
            top_k = self.config.top_k_papers
        
        self.logger.info(
            f"Performing vector search for top {top_k} papers",
            scope=self.scope
        )
        
        try:
            # Load papers from JSONL file
            papers = []
            with open(jsonl_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        papers.append(json.loads(line))
            
            self.logger.info(f"Loaded {len(papers)} papers from file", scope=self.scope)
            
            # Extract abstracts
            abstracts = []
            valid_papers = []
            
            for paper in papers:
                abstract = paper.get('abstract', '')
                if abstract and len(abstract.strip()) > 50:
                    abstracts.append(abstract)
                    valid_papers.append(paper)
            
            self.logger.info(
                f"Found {len(valid_papers)} papers with valid abstracts",
                scope=self.scope
            )
            
            if len(valid_papers) == 0:
                self.logger.warning("No papers with abstracts found", scope=self.scope)
                return []
            
            # Encode query and abstracts
            self.logger.info("Computing embeddings...", scope=self.scope)
            query_embedding = self.embedding_model.encode([query])
            abstract_embeddings = self.embedding_model.encode(abstracts)
            
            # Calculate cosine similarities
            similarities = cosine_similarity(query_embedding, abstract_embeddings)[0]
            
            # Get top-k most similar papers
            top_indices = np.argsort(similarities)[::-1][:top_k]
            
            # Prepare results
            results = []
            for i, idx in enumerate(top_indices):
                paper = valid_papers[idx]
                similarity_score = similarities[idx]
                
                # Skip if below threshold
                if similarity_score < self.config.similarity_threshold:
                    self.logger.info(
                        f"Paper at rank {i+1} below threshold: {similarity_score:.3f}",
                        scope=self.scope
                    )
                    continue
                
                result = {
                    'rank': i + 1,
                    'similarity_score': float(similarity_score),
                    'title': paper.get('title', 'No title'),
                    'authors': paper.get('authors', []),
                    'abstract': paper.get('abstract', ''),
                    'journal': paper.get('journal', ''),
                    'date': paper.get('date', ''),
                    'doi': paper.get('doi', '')
                }
                results.append(result)
            
            self.logger.info(
                f"Vector search completed: {len(results)} relevant papers found",
                scope=self.scope
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error during vector search: {e}", scope=self.scope)
            raise
    
    # =============================================================================
    # PAPER DOWNLOAD
    # =============================================================================
    
    def download_papers(
        self,
        papers: List[Dict[str, Any]],
        output_dir: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Download full papers using paperscraper with intelligent caching.
        
        Checks cache first and only downloads papers that are not cached or expired.
        Newly downloaded PDFs are automatically added to the cache.
        
        Args:
            papers: List of papers from vector search
            output_dir: Directory to save downloaded papers (uses temp if None)
            
        Returns:
            Tuple of (output_directory, top_papers_jsonl_path)
        """
        self.logger.info(
            f"Processing {len(papers)} papers (checking cache first)",
            scope=self.scope
        )
        
        # Create output directory
        if output_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = str(Path(tempfile.gettempdir()) / f"lit_search_papers_{timestamp}")
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Create JSONL file with all papers
        top_papers_file = os.path.join(output_dir, "top_papers.jsonl")
        
        try:
            # Write all papers to JSONL file (needed for metadata)
            with open(top_papers_file, 'w', encoding='utf-8') as f:
                for paper in papers:
                    paper_entry = {
                        'title': paper['title'],
                        'authors': paper['authors'],
                        'abstract': paper['abstract'],
                        'journal': paper['journal'],
                        'date': paper['date'],
                        'doi': paper['doi']
                    }
                    f.write(json.dumps(paper_entry) + '\n')
            
            self.logger.info(f"Created papers metadata file: {top_papers_file}", scope=self.scope)
            
            if not self.config.enable_pdf_download:
                self.logger.info("PDF download disabled by config", scope=self.scope)
                return output_dir, top_papers_file
            
            # Check cache and prepare for download
            cached_count = 0
            papers_to_download = []
            
            for paper in papers:
                doi = paper.get('doi', '')
                if not doi:
                    continue
                
                # Check if PDF is in cache
                cached_pdf = self._get_cached_pdf_path(doi)
                
                if cached_pdf:
                    # Copy from cache to output directory
                    try:
                        sanitized_doi = self._sanitize_doi(doi)
                        dest_pdf = Path(output_dir) / f"{sanitized_doi}.pdf"
                        shutil.copy2(cached_pdf, dest_pdf)
                        
                        # Update access time for LRU
                        self._update_pdf_access_time(cached_pdf)
                        
                        cached_count += 1
                        self.logger.info(
                            f"Reused cached PDF for: {paper['title'][:50]}...",
                            scope=self.scope
                        )
                    except Exception as e:
                        self.logger.warning(
                            f"Failed to copy cached PDF for DOI {doi}: {e}",
                            scope=self.scope
                        )
                        papers_to_download.append(paper)
                else:
                    papers_to_download.append(paper)
            
            # Download papers not in cache
            if papers_to_download:
                self.logger.info(
                    f"Downloading {len(papers_to_download)} papers not in cache...",
                    scope=self.scope
                )
                
                # Create temporary JSONL for papers to download
                download_jsonl = os.path.join(output_dir, "_download_temp.jsonl")
                with open(download_jsonl, 'w', encoding='utf-8') as f:
                    for paper in papers_to_download:
                        f.write(json.dumps({
                            'title': paper['title'],
                            'authors': paper['authors'],
                            'abstract': paper['abstract'],
                            'journal': paper['journal'],
                            'date': paper['date'],
                            'doi': paper['doi']
                        }) + '\n')
                
                # Download PDFs
                try:
                    save_pdf_from_dump(download_jsonl, pdf_path=output_dir, key_to_save='doi')
                    
                    # Cache newly downloaded PDFs
                    downloaded_count = 0
                    for paper in papers_to_download:
                        doi = paper.get('doi', '')
                        if doi:
                            sanitized_doi = self._sanitize_doi(doi)
                            pdf_path = Path(output_dir) / f"{sanitized_doi}.pdf"
                            
                            if pdf_path.exists():
                                # Add to cache
                                self._cache_pdf(doi, pdf_path)
                                downloaded_count += 1
                    
                    self.logger.info(
                        f"Downloaded {downloaded_count} new PDFs and added to cache",
                        scope=self.scope
                    )
                    
                except Exception as e:
                    self.logger.warning(f"PDF download failed: {e}", scope=self.scope)
                
                # Clean up temporary download file
                try:
                    os.remove(download_jsonl)
                except:
                    pass
            
            # Summary
            total_pdfs = len([f for f in os.listdir(output_dir) if f.endswith('.pdf')])
            self.logger.info(
                f"PDF retrieval complete: {cached_count} from cache, "
                f"{len(papers_to_download)} attempted download, "
                f"{total_pdfs} total PDFs available",
                scope=self.scope
            )
            
            return output_dir, top_papers_file
            
        except Exception as e:
            self.logger.error(f"Error in download_papers: {e}", scope=self.scope)
            raise
    
    # =============================================================================
    # KNOWLEDGE BASE
    # =============================================================================
    
    def create_knowledge_base(
        self,
        paper_dir: str,
        top_papers_file: str
    ) -> Tuple[Optional[FAISS], Dict[str, Dict[str, Any]]]:
        """
        Create a knowledge base by chunking and embedding PDFs or abstracts.
        
        Args:
            paper_dir: Directory containing downloaded PDFs
            top_papers_file: JSONL file with top papers metadata
            
        Returns:
            Tuple of (FAISS vector store, paper metadata dict)
        """
        self.logger.info("Creating knowledge base from documents", scope=self.scope)
        
        try:
            # Initialize embeddings
            embeddings = HuggingFaceEmbeddings(model_name=self.config.embedding_model)
            documents = []
            paper_metadata = {}
            
            # Load top papers
            with open(top_papers_file, 'r', encoding='utf-8') as f:
                top_papers = []
                for line in f:
                    if line.strip():
                        paper = json.loads(line)
                        top_papers.append(paper)
            
            self.logger.info(
                f"Processing {len(top_papers)} papers for knowledge base",
                scope=self.scope
            )
            
            # Process each paper - check for PDF first, then use abstract
            for paper in top_papers:
                doi = paper.get('doi', '')
                title = paper.get('title', '')
                
                # Check if PDF exists for this DOI
                pdf_file = None
                if doi:
                    for file in os.listdir(paper_dir):
                        if file.endswith('.pdf') and doi.replace('/', '_').replace(':', '_') in file:
                            pdf_file = file
                            break
                
                if pdf_file:
                    # Use PDF
                    try:
                        pdf_path = os.path.join(paper_dir, pdf_file)
                        loader = PyPDFLoader(pdf_path)
                        pdf_docs = loader.load()
                        
                        # Split PDF into chunks
                        chunks = self.text_splitter.split_documents(pdf_docs)
                        
                        # Add metadata to each chunk
                        for chunk in chunks:
                            chunk.metadata['doi'] = doi
                            chunk.metadata['title'] = title
                            chunk.metadata['source_type'] = 'PDF'
                        
                        documents.extend(chunks)
                        
                        # Store metadata for this paper
                        paper_metadata[title] = {
                            'source': 'PDF',
                            'doi': doi,
                            'authors': paper.get('authors', []),
                            'journal': paper.get('journal', ''),
                            'date': paper.get('date', '')
                        }
                        
                        self.logger.info(
                            f"Used PDF for: {title[:50]}...",
                            scope=self.scope
                        )
                        
                    except Exception as e:
                        self.logger.warning(
                            f"Error processing PDF {pdf_file}: {e}",
                            scope=self.scope
                        )
                        pdf_file = None
                
                if not pdf_file:
                    # Use abstract
                    abstract = paper.get('abstract', '')
                    if abstract and len(abstract.strip()) > 50:
                        # Create document from abstract
                        doc_text = f"Title: {title}\nAbstract: {abstract}"
                        chunks = self.text_splitter.split_text(doc_text)
                        for chunk in chunks:
                            doc = Document(
                                page_content=chunk,
                                metadata={
                                    'doi': doi,
                                    'title': title,
                                    'source_type': 'Abstract'
                                }
                            )
                            documents.append(doc)
                        
                        # Store metadata for this paper
                        paper_metadata[title] = {
                            'source': 'Abstract',
                            'doi': doi,
                            'authors': paper.get('authors', []),
                            'journal': paper.get('journal', ''),
                            'date': paper.get('date', '')
                        }
                        
                        self.logger.info(
                            f"Used abstract for: {title[:50]}...",
                            scope=self.scope
                        )
            
            if not documents:
                self.logger.warning("No documents to process", scope=self.scope)
                return None, {}
            
            # Create vector store
            self.logger.info("Creating vector embeddings...", scope=self.scope)
            vectorstore = FAISS.from_documents(documents, embeddings)
            
            self.logger.info(
                f"Knowledge base created with {len(documents)} document chunks",
                scope=self.scope
            )
            
            return vectorstore, paper_metadata
            
        except Exception as e:
            self.logger.error(f"Error creating knowledge base: {e}", scope=self.scope)
            raise
    
    # =============================================================================
    # QUESTION ANSWERING
    # =============================================================================
    
    def answer_question(
        self,
        question: str,
        vectorstore: FAISS,
        paper_metadata: Dict[str, Dict[str, Any]],
        top_k: Optional[int] = None
    ) -> str:
        """
        Answer a question using the vector knowledge base with DOI citations.
        
        Args:
            question: Question to answer
            vectorstore: FAISS vector database
            paper_metadata: Paper metadata for citations
            top_k: Number of relevant chunks to retrieve (uses config default if None)
            
        Returns:
            Answer with DOI citations embedded in text
        """
        if top_k is None:
            top_k = self.config.top_k_chunks
        
        self.logger.info(
            f"Answering question with top {top_k} chunks",
            scope=self.scope
        )
        
        try:
            # Find relevant documents
            relevant_docs = vectorstore.similarity_search(question, k=top_k)
            
            if not relevant_docs:
                self.logger.warning("No relevant documents found", scope=self.scope)
                return "Answer not found."
            
            # Create context with DOI citations
            context_parts = []
            for doc in relevant_docs:
                doc_content = doc.page_content
                matched_doi = doc.metadata.get('doi', '') if hasattr(doc, 'metadata') else ''
                
                if matched_doi:
                    context_parts.append(f"{doc_content} (doi: {matched_doi})")
                else:
                    context_parts.append(doc_content)
            
            context = "\n\n".join(context_parts)
            
            # Create prompt for detailed answer with DOI citations
            prompt_template = """
Based on the following scientific literature, provide a comprehensive and detailed answer to the question.

CRITICAL INSTRUCTIONS:
1. If there is sufficient information to answer the question, provide a detailed and comprehensive answer
2. ONLY cite papers that are explicitly provided in the context below - do not reference or make up citations to papers not in the context
3. For each statement or finding you mention, include ONLY the DOI from the context in parentheses like (doi: 10.xxxx/xxxxx)
4. If you cannot answer the question based solely on the provided context, respond with ONLY "Answer not found."
5. Do not make assumptions or reference papers not explicitly mentioned in the context

Available papers in context with DOI citations:
{context}

Question: {question}

Answer (only cite papers from the context above):

Output Format (JSON):
{{
  "status": "fully_answered | partially_answered | not_found",
  "answer": "your response here"
}}

"""
            
            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # Generate answer
            formatted_prompt = prompt.format(context=context, question=question)
            response = self.llm.invoke([HumanMessage(content=formatted_prompt)], _scope=self.scope)
            
            # Handle response
            if hasattr(response, 'content'):
                answer = response.content.strip()
            else:
                answer = str(response).strip()
            
            # Validate answer
            if answer.lower() == "answer not found." or not answer or len(answer.strip()) < 10:
                self.logger.info("No sufficient answer found", scope=self.scope)
                return "Answer not found."
            
            self.logger.info(
                f"Answer generated successfully ({len(answer)} characters)",
                scope=self.scope
            )
            
            return answer
            
        except Exception as e:
            self.logger.error(f"Error answering question: {e}", scope=self.scope)
            return "Answer not found."
    
    def format_answer_with_references(
        self,
        answer: str,
        top_papers_file: str
    ) -> Dict[str, Any]:
        """
        Parse JSON answer and format with numbered references.
        
        Args:
            answer: JSON string with answer data (status, answer, sources)
            top_papers_file: Path to the JSONL file with paper metadata
            
        Returns:
            Dictionary with formatted answer and references list
        """
        if answer == "Answer not found.":
            return {
                'status': 'not_found',
                'answer': 'Answer not found.',
                'references': []
            }
        
        self.logger.info("Parsing and formatting answer with numbered references", scope=self.scope)
        
        try:
            # Parse JSON answer
            try:
                answer_dict = json.loads(answer)
            except json.JSONDecodeError as e:
                self.logger.warning(f"Failed to parse answer as JSON: {e}, treating as plain text", scope=self.scope)
                # Fallback: treat as plain text answer
                answer_dict = {
                    'status': 'fully_answered',
                    'answer': answer,
                    'references': []
                }
            
            # Extract the answer text
            answer_text = answer_dict.get('answer', '')
            status = answer_dict.get('status', 'unknown')
            
            if not answer_text or answer_text.lower() == "answer not found.":
                return {
                    'status': 'not_found',
                    'answer': 'Answer not found.',
                    'references': []
                }
            
            # Load paper metadata from JSONL file
            papers_metadata = {}
            with open(top_papers_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():
                        paper = json.loads(line)
                        doi = paper.get('doi', '')
                        if doi:
                            papers_metadata[doi] = {
                                'title': paper.get('title', ''),
                                'authors': paper.get('authors', []),
                                'journal': paper.get('journal', ''),
                                'date': paper.get('date', ''),
                                'doi': doi
                            }
            
            # Find all DOI citations in the answer text
            doi_pattern = r'\(doi:\s*([^)]+)\)'
            doi_matches = re.findall(doi_pattern, answer_text)
            
            if not doi_matches:
                self.logger.info("No DOI citations found in answer", scope=self.scope)
                return {
                    'status': status,
                    'answer': answer_text,
                    'references': []
                }
            
            # Filter DOIs to only include those that exist in our metadata
            valid_dois = []
            for doi in doi_matches:
                if doi in papers_metadata:
                    valid_dois.append(doi)
                else:
                    self.logger.warning(
                        f"DOI {doi} found in answer but not in papers metadata",
                        scope=self.scope
                    )
            
            if not valid_dois:
                self.logger.info("No valid DOI citations found", scope=self.scope)
                return {
                    'status': status,
                    'answer': answer_text,
                    'references': []
                }
            
            # Create mapping from DOI to reference number
            unique_dois = list(dict.fromkeys(valid_dois))  # Preserve order, remove duplicates
            doi_to_ref = {}
            references = []
            
            for i, doi in enumerate(unique_dois, 1):
                doi_to_ref[doi] = i
                
                # Get paper metadata
                if doi in papers_metadata:
                    paper = papers_metadata[doi]
                    title = paper.get('title', 'Unknown Title')
                    authors = paper.get('authors', [])
                    journal = paper.get('journal', '')
                    date = paper.get('date', '')
                    
                    # Format authors
                    if authors:
                        if len(authors) == 1:
                            authors_str = authors[0]
                        elif len(authors) == 2:
                            authors_str = f"{authors[0]} and {authors[1]}"
                        else:
                            authors_str = f"{authors[0]} et al."
                    else:
                        authors_str = "Unknown"
                    
                    # Create reference entry
                    reference_entry = {
                        'number': i,
                        'title': title,
                        'authors': authors_str,
                        'journal': journal,
                        'date': date,
                        'doi': doi
                    }
                    references.append(reference_entry)
                else:
                    references.append({
                        'number': i,
                        'doi': doi
                    })
            
            # Replace DOI citations with numbered references in answer text
            formatted_answer = answer_text
            for doi, ref_num in doi_to_ref.items():
                doi_pattern = rf'\(doi:\s*{re.escape(doi)}\)'
                formatted_answer = re.sub(doi_pattern, f'[{ref_num}]', formatted_answer)
            
            # Remove any remaining invalid DOI citations
            invalid_doi_pattern = r'\(doi:\s*[^)]+\)'
            formatted_answer = re.sub(invalid_doi_pattern, '', formatted_answer)
            
            self.logger.info(
                f"Formatted answer with {len(references)} references",
                scope=self.scope
            )
            
            # Return complete dictionary
            return {
                'status': status,
                'answer': formatted_answer,
                'references': references
            }
            
        except Exception as e:
            self.logger.error(f"Error formatting references: {e}", scope=self.scope)
            # Return minimal dict on error
            return {
                'status': 'error',
                'answer': str(answer),
                'references': []
            }
    
    # =============================================================================
    # MAIN PIPELINE
    # =============================================================================
    
    def search_and_answer(
        self,
        query: str,
        output_dir: Optional[str] = None,
        top_k_papers: Optional[int] = None,
        top_k_chunks: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Complete literature search and question-answering pipeline.
        
        Args:
            query: Research question or topic
            output_dir: Directory to save outputs (uses temp if None)
            top_k_papers: Number of top papers to retrieve (uses config default if None)
            top_k_chunks: Number of chunks for Q&A (uses config default if None)
            
        Returns:
            Dictionary with results including search results, knowledge base, and answer
        """
        self.logger.info("=" * 60, scope=self.scope)
        self.logger.info("Starting Literature Search Pipeline", scope=self.scope)
        self.logger.info(f"Query: {query}", scope=self.scope)
        self.logger.info("=" * 60, scope=self.scope)
        
        # Use config defaults if not provided
        if top_k_papers is None:
            top_k_papers = self.config.top_k_papers
        if top_k_chunks is None:
            top_k_chunks = self.config.top_k_chunks
        
        # Create output directory
        if output_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = str(Path(tempfile.gettempdir()) / f"lit_search_{timestamp}")
        os.makedirs(output_dir, exist_ok=True)
        
        results = {
            'query': query,
            'success': False,
            'error': None,
            'search_results_file': None,
            'top_papers': None,
            'paper_dir': None,
            'knowledge_base': None,
            'answer_with_dois': None,
            'answer': None,
            'status': None,
            'sources': None
        }
        
        try:
            # Step 1: Extract keywords
            self.logger.info("Step 1: Extracting keywords...", scope=self.scope)
            keyword_bundles = self.extract_keywords(query)
            
            # Step 2: Perform literature search
            self.logger.info("Step 2: Performing PubMed search...", scope=self.scope)
            search_results_file = os.path.join(output_dir, "search_results.jsonl")
            search_results_file = self.search_pubmed(keyword_bundles, search_results_file)
            results['search_results_file'] = search_results_file
            
            # Step 3: Vector search for most relevant papers
            self.logger.info("Step 3: Finding most relevant papers...", scope=self.scope)
            top_papers = self.vector_search_papers(query, search_results_file, top_k_papers)
            
            if not top_papers:
                raise Exception("No relevant papers found")
            
            results['top_papers'] = top_papers
            
            # Step 4: Download papers
            self.logger.info(f"Step 4: Downloading top {len(top_papers)} papers...", scope=self.scope)
            paper_dir, top_papers_file = self.download_papers(top_papers)
            results['paper_dir'] = paper_dir
            
            # Step 5: Create knowledge base
            self.logger.info("Step 5: Creating knowledge base...", scope=self.scope)
            vectorstore, paper_metadata = self.create_knowledge_base(paper_dir, top_papers_file)
            
            if vectorstore and paper_metadata:
                results['knowledge_base'] = (vectorstore, paper_metadata)
                
                # Step 6: Answer the original question
                self.logger.info("Step 6: Answering question...", scope=self.scope)
                answer_with_dois = self.answer_question(
                    query, vectorstore, paper_metadata, top_k_chunks
                )
                results['answer_with_dois'] = answer_with_dois
                
                # Step 7: Format answer with numbered references
                self.logger.info("Step 7: Formatting answer with references...", scope=self.scope)
                formatted_answer = self.format_answer_with_references(
                    answer_with_dois, top_papers_file
                )
                results['answer'] = formatted_answer["answer"]
                
                results['sources'] = [f"{ref['title']} - {ref['doi']}" for ref in formatted_answer["references"]]

                results['status'] = formatted_answer["status"]

                results['success'] = True
                
                # Display final results
                self.logger.info("=" * 60, scope=self.scope)
                self.logger.info("PIPELINE COMPLETED SUCCESSFULLY!", scope=self.scope)
                self.logger.info("=" * 60, scope=self.scope)
                
            else:
                raise Exception("Failed to create knowledge base")
                
        except Exception as e:
            error_msg = f"Pipeline failed: {str(e)}"
            self.logger.error(error_msg, scope=self.scope)
            results['error'] = error_msg
        
        return results


# =============================================================================
# MAIN EXECUTION (for testing)
# =============================================================================

if __name__ == "__main__":
    # Example usage
    test_query = "can daunorubicin cross the blood brain barrier?"
    
    print("🧪 Running Literature Search Pipeline Test")
    print("=" * 60)
    
    # Initialize tool
    tool = LitSearchTool()
    
    # Run pipeline
    results = tool.search_and_answer(
        query=test_query,
        top_k_papers=5,
        top_k_chunks=5
    )
    
    if results['success']:
        print("\n✅ Test completed successfully!")
        print("\n💡 FINAL ANSWER:")
        print("-" * 60)
        
        formatted_result = results['answer']
        print(f"Status: {formatted_result['status']}")
        print(f"\n{formatted_result['answer']}")
        
        if formatted_result['references']:
            print("\n" + "=" * 60)
            print("REFERENCES:")
            print("=" * 60)
            for ref in formatted_result['references']:
                ref_num = ref['number']
                if 'title' in ref:
                    parts = [f'"{ref["title"]}"', ref['authors']]
                    if ref.get('journal'):
                        parts.append(ref['journal'])
                    if ref.get('date'):
                        parts.append(ref['date'])
                    parts.append(f"DOI: {ref['doi']}")
                    print(f"[{ref_num}] {', '.join(parts)}")
                else:
                    print(f"[{ref_num}] DOI: {ref['doi']}")
        
        print("=" * 60)
    else:
        print(f"\n❌ Test failed: {results['error']}")
