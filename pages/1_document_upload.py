"""
Document Upload Page - Upload and process various document types
"""
import streamlit as st
from src.document_loaders import DocumentProcessor
from src.vector_store import get_vector_store
from langchain_core.documents import Document

st.header("📄 Document Upload")

# Show current project
st.info(f"📁 **Current Project:** `{st.session_state.get('current_project', 'default-project')}` — Documents will be saved to this collection")

st.markdown("Upload documents to build your knowledge base. Supported formats: PDF, Word, Text, Markdown, CSV, JSON")

# Initialize document processor
processor = DocumentProcessor(
    chunk_size=st.session_state.get("chunk_size", 1000),
    chunk_overlap=st.session_state.get("chunk_overlap", 200)
)

# File uploader
uploaded_files = st.file_uploader(
    "Choose files to upload",
    type=["pdf", "docx", "doc", "txt", "md", "csv", "json"],
    accept_multiple_files=True,
    help="Upload one or more documents to process"
)

# Processing options
with st.expander("⚙️ Processing Options", expanded=False):
    col1, col2 = st.columns(2)
    with col1:
        chunk_size = st.slider("Chunk Size", 200, 2000, 1000, 100)
        st.session_state.chunk_size = chunk_size
    with col2:
        chunk_overlap = st.slider("Chunk Overlap", 0, 500, 200, 50)
        st.session_state.chunk_overlap = chunk_overlap

# Process uploaded files
if uploaded_files:
    st.markdown("---")
    st.subheader("📋 Uploaded Files")
    
    all_documents = []
    
    for uploaded_file in uploaded_files:
        with st.expander(f"📄 {uploaded_file.name}", expanded=True):
            try:
                # Load and process the file
                with st.spinner(f"Processing {uploaded_file.name}..."):
                    docs = processor.load_from_uploaded_file(uploaded_file)
                    all_documents.extend(docs)
                
                st.success(f"✅ Loaded {len(docs)} section(s)")
                
                # Display document content
                for i, doc in enumerate(docs):
                    st.markdown(f"**Section {i+1}** (Source: {doc.source})")
                    if doc.page_number:
                        st.caption(f"Page: {doc.page_number}")
                    
                    # Editable content
                    edited_content = st.text_area(
                        f"Content from {doc.source}",
                        value=doc.content,
                        height=200,
                        key=f"doc_{uploaded_file.name}_{i}"
                    )
                    
                    # Update the document content if edited
                    doc.content = edited_content
                
            except Exception as e:
                st.error(f"❌ Error processing {uploaded_file.name}: {str(e)}")
    
    # Store documents in session state
    if all_documents:
        st.session_state.documents = all_documents
        
        st.markdown("---")
        st.subheader("📊 Document Summary")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Sections", len(all_documents))
        with col2:
            total_chars = sum(len(doc.content) for doc in all_documents)
            st.metric("Total Characters", f"{total_chars:,}")
        with col3:
            unique_sources = len(set(doc.source for doc in all_documents))
            st.metric("Unique Sources", unique_sources)
        
        # Save to Vector Database
        st.markdown("---")
        st.subheader(f"💾 Save to Project: `{st.session_state.get('current_project', 'default-project')}`")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            if st.button("📤 Upload to Qdrant", type="primary", use_container_width=True):
                # Check for API keys
                if not st.session_state.get("openai_api_key"):
                    st.error("⚠️ OpenAI API Key not configured in .env file!")
                elif not st.session_state.get("qdrant_url") or not st.session_state.get("qdrant_api_key"):
                    st.error("⚠️ Qdrant credentials not configured in .env file!")
                else:
                    try:
                        # Use current project as collection name
                        collection = st.session_state.get("current_project", "default-project")
                        
                        with st.spinner(f"Uploading documents to project '{collection}'..."):
                            # Get Qdrant vector store
                            vector_store = get_vector_store(
                                db_type="qdrant",
                                qdrant_url=st.session_state.get("qdrant_url"),
                                qdrant_api_key=st.session_state.get("qdrant_api_key"),
                                openai_api_key=st.session_state.get("openai_api_key")
                            )
                            
                            # Create collection if not exists
                            vector_store.create_collection(collection)
                            
                            # Convert to LangChain documents and split
                            langchain_docs = processor.split_documents(all_documents)
                            
                            # Add to vector store
                            count = vector_store.add_documents(langchain_docs, collection)
                            
                            st.success(f"✅ Successfully uploaded {count} chunks to project '{collection}'!")
                            st.balloons()
                            
                    except Exception as e:
                        st.error(f"❌ Error uploading to Qdrant: {str(e)}")
        
        with col2:
            if st.button("🗑️ Clear Documents", use_container_width=True):
                st.session_state.documents = []
                st.rerun()

else:
    # Show placeholder when no files uploaded
    st.info("👆 Upload files using the file uploader above to get started.")
    
    st.markdown("### 📚 Supported File Types")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        | Format | Extension | Description |
        |--------|-----------|-------------|
        | PDF | .pdf | Portable Document Format |
        | Word | .docx, .doc | Microsoft Word Documents |
        | Text | .txt | Plain text files |
        """)
    
    with col2:
        st.markdown("""
        | Format | Extension | Description |
        |--------|-----------|-------------|
        | Markdown | .md | Markdown formatted text |
        | CSV | .csv | Comma-separated values |
        | JSON | .json | JavaScript Object Notation |
        """)

# Display previously loaded documents
if st.session_state.get("documents") and not uploaded_files:
    st.markdown("---")
    st.subheader("📂 Previously Loaded Documents")
    
    docs = st.session_state.documents
    st.info(f"You have {len(docs)} document section(s) loaded in memory.")
    
    if st.button("View Loaded Documents"):
        for i, doc in enumerate(docs):
            with st.expander(f"Document {i+1}: {doc.source}"):
                st.text_area("Content", doc.content, height=150, key=f"prev_doc_{i}", disabled=True)
