"""
Data Manager Page - View and delete documents from Qdrant
"""
import streamlit as st
from src.vector_store import get_vector_store

st.header("🗂️ Data Manager")

st.markdown("View and manage documents stored in your knowledge base.")

# Check credentials
if not st.session_state.get("qdrant_url") or not st.session_state.get("qdrant_api_key"):
    st.error("⚠️ Qdrant credentials not configured in .env file!")
    st.stop()

# Initialize vector store WITHOUT caching to pick up code changes
def get_qdrant_store():
    return get_vector_store(
        db_type="qdrant",
        qdrant_url=st.session_state.get("qdrant_url"),
        qdrant_api_key=st.session_state.get("qdrant_api_key")
    )

try:
    vector_store = get_qdrant_store()
except Exception as e:
    st.error(f"❌ Failed to connect to Qdrant: {str(e)}")
    st.stop()

# Get all collections
try:
    all_collections = vector_store.list_collections()
except Exception as e:
    st.error(f"❌ Failed to list collections: {str(e)}")
    all_collections = []

# Tabs for different views
tab1, tab2 = st.tabs(["📄 Document Management", "📊 Collection Stats"])

with tab1:
    st.subheader("Manage Documents")
    
    if not all_collections:
        st.warning("📭 No collections found. Upload some documents first!")
    else:
        # Collection selector
        selected_collection = st.selectbox(
            "Select Collection",
            options=all_collections,
            index=all_collections.index(st.session_state.get("current_project", "default-project")) if st.session_state.get("current_project", "default-project") in all_collections else 0,
            help="Select a collection to view and manage its documents"
        )
        
        st.info(f"📁 Managing collection: **{selected_collection}**")
        
        # Refresh button
        if st.button("🔄 Refresh Data", key="refresh_docs"):
            st.rerun()
        
        try:
            # Get documents grouped by source
            sources = vector_store.get_documents_by_source(selected_collection)
            
            if not sources:
                st.info("📭 This collection is empty. Upload some documents to get started!")
            else:
                # Summary
                total_chunks = sum(s["chunk_count"] for s in sources.values())
                total_sources = len(sources)
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Sources", total_sources)
                with col2:
                    st.metric("Total Chunks", total_chunks)
                with col3:
                    files_count = sum(1 for s in sources.values() if s["doc_type"] != "webpage")
                    urls_count = sum(1 for s in sources.values() if s["doc_type"] == "webpage")
                    st.metric("Files / URLs", f"{files_count} / {urls_count}")
                
                st.markdown("---")
                
                # Group by type
                webpages = {k: v for k, v in sources.items() if v["doc_type"] == "webpage"}
                files = {k: v for k, v in sources.items() if v["doc_type"] != "webpage"}
                
                # Display Files
                if files:
                    st.markdown("### 📁 Uploaded Files")
                    
                    for source, info in files.items():
                        col1, col2, col3 = st.columns([3, 1, 1])
                        
                        with col1:
                            filename = source.split("/")[-1].split("\\")[-1]
                            st.markdown(f"**{filename}**")
                            st.caption(f"Type: {info['doc_type']} | Chunks: {info['chunk_count']}")
                        
                        with col2:
                            st.write("")  # Spacing
                        
                        with col3:
                            if st.button("🗑️ Delete", key=f"del_file_{hash(source)}", type="secondary"):
                                try:
                                    vector_store.delete_by_source(selected_collection, source)
                                    st.success(f"✅ Deleted: {filename}")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Error: {str(e)}")
                        
                        st.markdown("---")
                
                # Display URLs
                if webpages:
                    st.markdown("### 🌐 Scraped URLs")
                    
                    for source, info in webpages.items():
                        col1, col2, col3 = st.columns([3, 1, 1])
                        
                        with col1:
                            title = info.get("title", source)
                            st.markdown(f"**{title}**")
                            st.caption(f"URL: {source}")
                            st.caption(f"Chunks: {info['chunk_count']}")
                        
                        with col2:
                            st.write("")  # Spacing
                        
                        with col3:
                            if st.button("🗑️ Delete", key=f"del_url_{hash(source)}", type="secondary"):
                                try:
                                    vector_store.delete_by_source(selected_collection, source)
                                    st.success(f"✅ Deleted: {title}")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Error: {str(e)}")
                        
                        st.markdown("---")
                
                # Bulk delete section
                st.markdown("### ⚠️ Danger Zone")
                
                with st.expander("🗑️ Bulk Delete Options", expanded=False):
                    st.warning("These actions cannot be undone!")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button("🗑️ Delete All Files", type="secondary", use_container_width=True):
                            if files:
                                try:
                                    for source in files.keys():
                                        vector_store.delete_by_source(selected_collection, source)
                                    st.success(f"✅ Deleted {len(files)} files!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Error: {str(e)}")
                            else:
                                st.info("No files to delete.")
                    
                    with col2:
                        if st.button("🗑️ Delete All URLs", type="secondary", use_container_width=True):
                            if webpages:
                                try:
                                    for source in webpages.keys():
                                        vector_store.delete_by_source(selected_collection, source)
                                    st.success(f"✅ Deleted {len(webpages)} URLs!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Error: {str(e)}")
                            else:
                                st.info("No URLs to delete.")
                    
                    st.markdown("---")
                    
                    # Delete entire collection
                    st.error("**Delete Entire Collection**")
                    confirm_delete = st.text_input(
                        f"Type '{selected_collection}' to confirm deletion:",
                        key="confirm_delete_collection"
                    )
                    
                    if st.button("🗑️ DELETE ENTIRE COLLECTION", type="primary", use_container_width=True):
                        if confirm_delete == selected_collection:
                            try:
                                vector_store.delete_collection(selected_collection)
                                st.success(f"✅ Deleted collection: {selected_collection}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")
                        else:
                            st.error("⚠️ Collection name doesn't match. Deletion cancelled.")
                            
        except Exception as e:
            st.error(f"❌ Error loading data: {str(e)}")

with tab2:
    st.subheader("Collection Statistics")
    
    # Force refresh button
    if st.button("🔄 Refresh Stats", key="refresh_stats"):
        st.rerun()
    
    if not all_collections:
        st.info("📭 No collections found. Upload some documents to get started!")
    else:
        st.markdown(f"**Total Collections:** {len(all_collections)} / 1000")
        st.markdown("---")
        
        # Create a table header
        cols = st.columns([2, 1, 1, 1, 2])
        cols[0].markdown("**Name**")
        cols[1].markdown("**Status**")
        cols[2].markdown("**Points**")
        cols[3].markdown("**Segments**")
        cols[4].markdown("**Vector Config**")
        
        st.markdown("---")
        
        for collection_name in all_collections:
            try:
                info = vector_store.client.get_collection(collection_name)
                
                # Extract info safely
                points = info.points_count if hasattr(info, 'points_count') else 0
                segments = info.segments_count if hasattr(info, 'segments_count') else "-"
                
                # Get status
                status = "green"
                if hasattr(info, 'status'):
                    if hasattr(info.status, 'name'):
                        status = info.status.name.lower()
                    else:
                        status = str(info.status).lower()
                
                status_emoji = "🟢" if "green" in status else "🟡" if "yellow" in status else "🔴"
                
                # Get vector config
                vector_size = 1536
                distance = "Cosine"
                try:
                    if info.config and info.config.params and info.config.params.vectors:
                        vc = info.config.params.vectors
                        if hasattr(vc, 'size'):
                            vector_size = vc.size
                        if hasattr(vc, 'distance'):
                            distance = vc.distance.name if hasattr(vc.distance, 'name') else str(vc.distance)
                except:
                    pass
                
                is_current = " ✅" if collection_name == st.session_state.get("current_project") else ""
                
                cols = st.columns([2, 1, 1, 1, 2])
                cols[0].markdown(f"**{collection_name}**{is_current}")
                cols[1].markdown(f"{status_emoji} {status}")
                cols[2].markdown(str(points))
                cols[3].markdown(str(segments))
                cols[4].markdown(f"{vector_size} / {distance}")
                
            except Exception as e:
                cols = st.columns([2, 1, 1, 1, 2])
                cols[0].markdown(f"**{collection_name}**")
                cols[1].markdown("❌ Error")
                cols[2].markdown("-")
                cols[3].markdown("-")
                cols[4].markdown("-")
                st.error(f"Error: {str(e)}")
        
        st.markdown("---")

# Footer
st.markdown("---")
st.caption("💡 Tip: Deleting documents removes them permanently. Make sure you have backups if needed.")
