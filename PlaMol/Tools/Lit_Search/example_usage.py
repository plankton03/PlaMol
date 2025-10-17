"""
Example Usage of LitSearchTool

This script demonstrates how to use the refactored Literature Search Tool
with PlaMol conventions.
"""

import sys
from pathlib import Path

# Add project root to Python path so we can import PlaMol
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.Tools.Lit_Search.literature_search import LitSearchTool
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler
from PlaMol.global_config import initialize_global_config


def basic_example():
    """Basic usage example."""
    print("=" * 60)
    print("BASIC USAGE EXAMPLE")
    print("=" * 60)

    initialize_global_config()
    
    # Initialize tool
    tool = LitSearchTool()
    
    # Run complete pipeline
    query = "Can oxaflumazine cross the blood brain barrier?"
    
    results = tool.search_and_answer(
        query=query,
        top_k_papers=5,
        top_k_chunks=5
    )
    
    if results['success']:
        print("\n✅ Search completed successfully!")
        print("\n" + "=" * 60)
        print("ANSWER:")
        print("=" * 60)
        print(results['answer'])
        print("=" * 60)
        print(results['sources'])
        print("=" * 60)
    else:
        print(f"\n❌ Search failed: {results['error']}")


def streaming_example():
    """Example with streaming enabled."""
    print("=" * 60)
    print("STREAMING EXAMPLE")
    print("=" * 60)
    
    # Initialize with streaming
    handler = ConsoleStreamingHandler(
        prefix="\n💡 Answer: ",
        suffix="\n"
    )
    
    tool = LitSearchTool(
        stream=True,
        streaming_handler=handler
    )
    
    query = "How does metformin affect cellular metabolism?"
    
    results = tool.search_and_answer(query=query, top_k_papers=3)
    
    if results['success']:
        print("\n✅ Streaming search completed!")
    else:
        print(f"\n❌ Search failed: {results['error']}")


def step_by_step_example():
    """Example using individual pipeline steps."""
    print("=" * 60)
    print("STEP-BY-STEP PIPELINE EXAMPLE")
    print("=" * 60)
    
    tool = LitSearchTool()
    query = "What is the role of autophagy in neurodegenerative diseases?"
    
    try:
        # Step 1: Extract keywords
        print("\n[1/7] Extracting keywords...")
        keywords = tool.extract_keywords(query)
        print(f"Keywords: {keywords}")
        
        # Step 2: Search PubMed
        print("\n[2/7] Searching PubMed...")
        results_file = tool.search_pubmed(keywords)
        print(f"Results saved to: {results_file}")
        
        # Step 3: Rank papers
        print("\n[3/7] Ranking papers by relevance...")
        top_papers = tool.vector_search_papers(query, results_file, top_k=5)
        print(f"Top {len(top_papers)} papers selected")
        
        for i, paper in enumerate(top_papers, 1):
            print(f"\n  [{i}] {paper['title'][:80]}...")
            print(f"      Similarity: {paper['similarity_score']:.3f}")
        
        # Step 4: Download papers
        print("\n[4/7] Downloading papers...")
        paper_dir, papers_file = tool.download_papers(top_papers)
        print(f"Papers directory: {paper_dir}")
        
        # Step 5: Create knowledge base
        print("\n[5/7] Creating knowledge base...")
        vectorstore, metadata = tool.create_knowledge_base(paper_dir, papers_file)
        print(f"Knowledge base created with {len(metadata)} papers")
        
        # Step 6: Answer question
        print("\n[6/7] Generating answer...")
        answer = tool.answer_question(query, vectorstore, metadata, top_k=5)
        
        if answer != "Answer not found.":
            # Step 7: Format with references
            print("\n[7/7] Formatting answer with references...")
            formatted = tool.format_answer_with_references(answer, papers_file)
            
            print("\n" + "=" * 60)
            print("FINAL ANSWER:")
            print("=" * 60)
            print(formatted)
            print("=" * 60)
        else:
            print("\n⚠️ Could not find sufficient information to answer the question")
        
    except Exception as e:
        print(f"\n❌ Error during pipeline: {e}")


def custom_cache_example():
    """Example with custom cache directory."""
    print("=" * 60)
    print("CUSTOM CACHE DIRECTORY EXAMPLE")
    print("=" * 60)
    
    # Initialize with custom cache
    custom_cache = "/tmp/my_lit_search_cache"
    tool = LitSearchTool(cache_dir=custom_cache)
    
    print(f"Using cache directory: {tool.cache_dir}")
    
    query = "What are the applications of CRISPR in gene therapy?"
    
    results = tool.search_and_answer(query=query, top_k_papers=3)
    
    if results['success']:
        print(f"\n✅ Search completed!")
        print(f"Cache location: {custom_cache}")
    else:
        print(f"\n❌ Search failed: {results['error']}")


def keyword_extraction_only():
    """Example of just extracting keywords."""
    print("=" * 60)
    print("KEYWORD EXTRACTION ONLY")
    print("=" * 60)
    
    tool = LitSearchTool()
    
    queries = [
        "Can aspirin prevent cardiovascular disease?",
        "What is the mechanism of action of statins?",
        "How does insulin resistance develop in type 2 diabetes?"
    ]
    
    for query in queries:
        print(f"\nQuery: {query}")
        keywords = tool.extract_keywords(query)
        print(f"Keywords: {keywords}")


def cache_demonstration():
    """Demonstrate PDF caching functionality."""
    print("=" * 60)
    print("PDF CACHING DEMONSTRATION")
    print("=" * 60)
    
    # Use a specific cache directory for this demo
    cache_dir = "/tmp/lit_search_demo_cache"
    tool = LitSearchTool(cache_dir=cache_dir)
    
    print(f"\nCache directory: {tool.cache_dir}")
    print(f"Cache location: {tool.cache_dir / 'pdfs'}")
    
    query = "What is the mechanism of CRISPR-Cas9?"
    
    print("\n--- FIRST RUN (will download) ---")
    results1 = tool.search_and_answer(query=query, top_k_papers=3)
    
    if results1['success']:
        print("\n✅ First run completed")
        print("Check the logs above - you should see PDFs being downloaded")
    
    print("\n" + "=" * 60)
    print("--- SECOND RUN (will use cache) ---")
    print("=" * 60)
    
    # Create a new tool instance to show cache persistence
    tool2 = LitSearchTool(cache_dir=cache_dir)
    
    results2 = tool2.search_and_answer(query=query, top_k_papers=3)
    
    if results2['success']:
        print("\n✅ Second run completed")
        print("Check the logs above - you should see 'Reused cached PDF' messages")
        print(f"\nCache provided instant access to previously downloaded papers!")
    
    # Show cache statistics
    pdf_cache = tool2.cache_dir / "pdfs"
    if pdf_cache.exists():
        cached_pdfs = list(pdf_cache.glob("*.pdf"))
        total_size = sum(f.stat().st_size for f in cached_pdfs)
        print(f"\nCache Statistics:")
        print(f"  - Cached PDFs: {len(cached_pdfs)}")
        print(f"  - Total size: {total_size / (1024*1024):.2f} MB")
        print(f"  - Location: {pdf_cache}")


if __name__ == "__main__":
    # Run examples
    # Uncomment the example you want to run
    
    basic_example()
    # streaming_example()
    # step_by_step_example()
    # custom_cache_example()
    # keyword_extraction_only()
    # cache_demonstration()
    
    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60)

