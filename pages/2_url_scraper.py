"""
URL Scraper Page - GPT Crawler style web scraping
"""
import streamlit as st
from src.web_scraper import GPTCrawler, CrawlConfig
from src.vector_store import get_vector_store
from langchain_core.documents import Document

st.header("🌐 URL Scraper")

# Show current project
st.info(f"📁 **Current Project:** `{st.session_state.get('current_project', 'default-project')}` — Scraped content will be saved to this collection")

st.markdown("Extract content from websites and save to your knowledge base.")

# Initialize scraper
@st.cache_resource
def get_scraper():
    return GPTCrawler(
        chunk_size=1000,
        chunk_overlap=200
    )

scraper = get_scraper()

# Tabs for different scraping modes
tab1, tab2, tab3 = st.tabs(["📎 Single URL", "🕷️ Deep Crawl", "📋 Multiple URLs"])

with tab1:
    st.subheader("Scrape Single URL")
    st.caption("Extract clean markdown content from any webpage")
    
    url_input = st.text_input(
        "Enter URL to scrape",
        placeholder="https://example.com",
        help="Enter a website URL to extract its content"
    )
    
    selector_input = st.text_input(
        "CSS Selector (optional)",
        placeholder=".main-content, #article, .docs-container",
        help="CSS selector to target specific content area (like GPT Crawler's selector option)"
    )
    
    if st.button("🔍 Scrape URL", type="primary", key="scrape_single"):
        if url_input:
            try:
                selector = selector_input if selector_input else None
                with st.spinner(f"Crawling {url_input}..."):
                    content = scraper.scrape_url(url_input, selector=selector)
                    
                    # Store in session state
                    if "scraped_content" not in st.session_state:
                        st.session_state.scraped_content = []
                    st.session_state.scraped_content = [content]  # Replace with new content
                
                st.success(f"✅ Successfully scraped: {content.title}")
                
            except Exception as e:
                st.error(f"❌ Error scraping URL: {str(e)}")
        else:
            st.warning("⚠️ Please enter a URL to scrape.")

with tab2:
    st.subheader("Deep Crawl Website")
    st.caption("GPT Crawler style crawling with URL patterns and CSS selectors")
    
    start_url = st.text_input(
        "Enter starting URL",
        placeholder="https://docs.example.com",
        help="The crawler will start from this URL and follow links",
        key="crawl_url"
    )
    
    match_pattern = st.text_input(
        "URL Match Pattern (optional)",
        placeholder="https://docs.example.com/**",
        help="Glob pattern to match URLs (like GPT Crawler's match option). Use ** for wildcards."
    )
    
    css_selector = st.text_input(
        "CSS Selector (optional)",
        placeholder=".docs-content, #main-content",
        help="CSS selector to extract content from (like GPT Crawler's selector option)"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        max_pages = st.slider("Maximum Pages", 1, 100, 10, help="Max pages to crawl (like maxPagesToCrawl)")
        max_depth = st.slider("Crawl Depth", 1, 5, 2, help="How many levels deep to crawl")
    with col2:
        same_domain = st.checkbox("Stay on same domain", value=True)
        use_keywords = st.checkbox("Use keyword-based crawling", value=False, 
                                   help="Prioritize pages containing specific keywords")
    
    keywords_input = None
    if use_keywords:
        keywords_input = st.text_input(
            "Keywords (comma-separated)",
            placeholder="product, pricing, features, documentation",
            help="Pages containing these keywords will be prioritized"
        )
    
    if st.button("🕷️ Start Deep Crawl", type="primary", key="start_crawl"):
        if start_url:
            try:
                keywords = None
                if use_keywords and keywords_input:
                    keywords = [k.strip() for k in keywords_input.split(",") if k.strip()]
                
                with st.spinner(f"Crawling {start_url}... This may take a while."):
                    status_placeholder = st.empty()
                    status_placeholder.info("🔍 Starting GPT Crawler...")
                    
                    results = scraper.deep_crawl(
                        start_url,
                        max_pages=max_pages,
                        max_depth=max_depth,
                        same_domain_only=same_domain,
                        keywords=keywords,
                        selector=css_selector if css_selector else None,
                        match_pattern=match_pattern if match_pattern else None
                    )
                    
                    # Store in session state
                    st.session_state.scraped_content = results
                    status_placeholder.empty()
                
                st.success(f"✅ Successfully crawled {len(results)} pages!")
                
            except Exception as e:
                st.error(f"❌ Error crawling: {str(e)}")
        else:
            st.warning("⚠️ Please enter a starting URL.")

with tab3:
    st.subheader("Scrape Multiple URLs")
    st.caption("Scrape a list of specific URLs at once")
    
    urls_text = st.text_area(
        "Enter URLs (one per line)",
        placeholder="https://example.com/page1\nhttps://example.com/page2\nhttps://example.com/page3",
        height=150,
        help="Enter multiple URLs, one per line"
    )
    
    if st.button("🔍 Scrape All URLs", type="primary", key="scrape_multiple"):
        if urls_text:
            urls = [url.strip() for url in urls_text.split("\n") if url.strip()]
            if urls:
                try:
                    with st.spinner(f"Scraping {len(urls)} URLs..."):
                        results = scraper.scrape_multiple_urls(urls)
                        st.session_state.scraped_content = results
                    
                    st.success(f"✅ Successfully scraped {len(results)} pages!")
                    
                except Exception as e:
                    st.error(f"❌ Error scraping URLs: {str(e)}")
            else:
                st.warning("⚠️ No valid URLs found.")
        else:
            st.warning("⚠️ Please enter URLs to scrape.")

# Display scraped content
st.markdown("---")

if st.session_state.get("scraped_content"):
    st.subheader("📋 Scraped Content")
    
    scraped = st.session_state.scraped_content
    
    # Summary metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Pages Scraped", len(scraped))
    with col2:
        total_chars = sum(len(c.content) for c in scraped)
        st.metric("Total Characters", f"{total_chars:,}")
    with col3:
        total_links = sum(len(c.links) for c in scraped)
        st.metric("Links Found", total_links)
    
    st.markdown("---")
    
    # Display each scraped page with editable content
    edited_contents = []
    
    for i, content in enumerate(scraped):
        with st.expander(f"📄 {content.title} ({content.url})", expanded=(i == 0)):
            st.markdown(f"**URL:** {content.url}")
            st.markdown(f"**Links found:** {len(content.links)}")
            
            if content.metadata.get('description'):
                st.markdown(f"**Description:** {content.metadata['description']}")
            
            # Editable content
            edited_text = st.text_area(
                "Extracted Content (Edit as needed)",
                value=content.content,
                height=300,
                key=f"scraped_{i}"
            )
            
            edited_contents.append({
                "url": content.url,
                "title": content.title,
                "content": edited_text,
                "metadata": content.metadata
            })
    
    # Store edited contents
    st.session_state.edited_scraped_content = edited_contents
    
    st.markdown("---")
    
    # Show current project info
    current_project = st.session_state.get("current_project", "default-project")
    st.info(f"📁 Content will be saved to project: **{current_project}**")
    
    # Save to Vector Database
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("📤 Upload to Qdrant", type="primary", use_container_width=True, key="upload_scraped"):
            if not st.session_state.get("openai_api_key"):
                st.error("⚠️ OpenAI API Key not configured in .env file!")
            elif not st.session_state.get("qdrant_url") or not st.session_state.get("qdrant_api_key"):
                st.error("⚠️ Qdrant credentials not configured in .env file!")
            else:
                try:
                    with st.spinner("Uploading scraped content to Qdrant..."):
                        # Get Qdrant vector store
                        vector_store = get_vector_store(
                            db_type="qdrant",
                            qdrant_url=st.session_state.get("qdrant_url"),
                            qdrant_api_key=st.session_state.get("qdrant_api_key"),
                            openai_api_key=st.session_state.get("openai_api_key")
                        )
                        
                        # Create collection using current project
                        collection = st.session_state.get("current_project", "default-project")
                        vector_store.create_collection(collection)
                        
                        # Convert to LangChain documents
                        from langchain_text_splitters import RecursiveCharacterTextSplitter
                        
                        text_splitter = RecursiveCharacterTextSplitter(
                            chunk_size=st.session_state.get("chunk_size", 1000),
                            chunk_overlap=st.session_state.get("chunk_overlap", 200)
                        )
                        
                        all_docs = []
                        for edited in st.session_state.edited_scraped_content:
                            doc = Document(
                                page_content=edited["content"],
                                metadata={
                                    "source": edited["url"],
                                    "title": edited["title"],
                                    "doc_type": "webpage",
                                    **edited.get("metadata", {})
                                }
                            )
                            all_docs.append(doc)
                        
                        # Split documents
                        split_docs = text_splitter.split_documents(all_docs)
                        
                        # Add to vector store
                        count = vector_store.add_documents(split_docs, collection)
                        
                        st.success(f"✅ Successfully uploaded {count} chunks to project **{collection}**!")
                        st.balloons()
                        
                except Exception as e:
                    st.error(f"❌ Error uploading to vector database: {str(e)}")
    
    with col2:
        if st.button("🗑️ Clear Scraped Content", use_container_width=True):
            st.session_state.scraped_content = []
            st.session_state.edited_scraped_content = []
            st.rerun()

else:
    st.info("👆 Enter a URL above to start crawling content.")
    
    st.markdown("### 🚀 GPT Crawler Features")
    st.markdown("""
    This crawler uses **Crawlee Python** with GPT Crawler style configuration:
    
    - **🎯 CSS Selectors**: Target specific content areas (like `.docs-content`)
    - **🔗 URL Patterns**: Match URLs with glob patterns (like `https://docs.example.com/**`)
    - **📊 LLM-Optimized**: Extracts clean markdown formatted for AI/LLM use
    - **🕷️ Smart Crawling**: BFS strategy with keyword-based prioritization
    - **🧹 Auto-Cleanup**: Removes nav, footers, scripts, and boilerplate
    """)
    
    st.markdown("### 💡 GPT Crawler Config Tips")
    st.markdown("""
    - **selector**: Use CSS selectors like `.main-content` to grab specific content areas
    - **match**: Use patterns like `https://example.com/docs/**` to only crawl matching URLs
    - **maxPagesToCrawl**: Limit how many pages are crawled
    - **Keywords**: Prioritize pages containing specific terms
    - **Edit Content**: Always review extracted content before saving to vector DB
    """)
