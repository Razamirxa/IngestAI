"""
IngestAI - Data Ingestion Platform for Vector Databases
Upload documents and scrape URLs to build your knowledge base.
"""
import streamlit as st
import os
from dotenv import load_dotenv

# Load environment variables (for local development)
load_dotenv()

# Helper function to get secrets (supports both local .env and Streamlit Cloud secrets)
def get_secret(key: str, default: str = "") -> str:
    """Get secret from Streamlit secrets (cloud) or environment variables (local)."""
    # Try Streamlit secrets first (for Streamlit Cloud)
    try:
        if hasattr(st, 'secrets') and key in st.secrets:
            return st.secrets[key]
    except:
        pass
    # Fall back to environment variables (for local development)
    return os.getenv(key, default)

# Page configuration
st.set_page_config(
    page_title="IngestAI - Data Ingestion Platform",
    page_icon="📥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stButton>button {
        width: 100%;
    }
    .project-badge {
        background-color: #1E88E5;
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 15px;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state with environment variables
if "initialized" not in st.session_state:
    st.session_state.initialized = True
    st.session_state.documents = []
    st.session_state.scraped_content = []
    st.session_state.vector_db_type = "qdrant"
    # Load from environment or Streamlit secrets
    st.session_state.openai_api_key = get_secret("OPENAI_API_KEY", "")
    st.session_state.qdrant_url = get_secret("QDRANT_URL", "")
    st.session_state.qdrant_api_key = get_secret("QDRANT_API_KEY", "")
    # Collection management - will be loaded from Qdrant
    st.session_state.current_collection = None

# Function to get collections from Qdrant
def get_qdrant_collections():
    """Fetch all collections from Qdrant."""
    try:
        if st.session_state.get("qdrant_url") and st.session_state.get("qdrant_api_key"):
            from qdrant_client import QdrantClient
            client = QdrantClient(
                url=st.session_state.qdrant_url,
                api_key=st.session_state.qdrant_api_key,
                timeout=30
            )
            collections = client.get_collections().collections
            return [c.name for c in collections]
    except Exception as e:
        st.sidebar.error(f"Failed to connect to Qdrant: {str(e)}")
    return []

# Function to create a new collection in Qdrant
def create_qdrant_collection(name: str):
    """Create a new collection in Qdrant."""
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import VectorParams, Distance, PayloadSchemaType
        
        client = QdrantClient(
            url=st.session_state.qdrant_url,
            api_key=st.session_state.qdrant_api_key,
            timeout=30
        )
        
        # Create collection
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(
                size=1536,
                distance=Distance.COSINE
            )
        )
        
        # Create index for source field (needed for filtering/deletion)
        client.create_payload_index(
            collection_name=name,
            field_name="source",
            field_schema=PayloadSchemaType.KEYWORD
        )
        
        return True
    except Exception as e:
        st.error(f"Failed to create collection: {str(e)}")
        return False

# Sidebar Navigation
st.sidebar.title("📥 IngestAI")
st.sidebar.markdown("*Data Ingestion Platform*")
st.sidebar.markdown("---")

# Collection Management in Sidebar
st.sidebar.markdown("### 📁 Collection Management")

# Fetch collections from Qdrant
collections = get_qdrant_collections()

# Set current collection if not set or invalid
if not st.session_state.current_collection or st.session_state.current_collection not in collections:
    if collections:
        st.session_state.current_collection = collections[0]
    else:
        st.session_state.current_collection = None

# Display current collection
if st.session_state.current_collection:
    st.sidebar.markdown(f"**Active:** `{st.session_state.current_collection}`")
else:
    st.sidebar.warning("No collections found")

# Collection selector
if collections:
    selected_collection = st.sidebar.selectbox(
        "Select Collection",
        collections,
        index=collections.index(st.session_state.current_collection) if st.session_state.current_collection in collections else 0,
        key="collection_selector"
    )
    if selected_collection != st.session_state.current_collection:
        st.session_state.current_collection = selected_collection
        # Also update current_project for backward compatibility
        st.session_state.current_project = selected_collection
        # Clear data when switching collections
        st.session_state.documents = []
        st.session_state.scraped_content = []
        st.rerun()
else:
    st.sidebar.info("Create your first collection below")

# Keep current_project in sync for backward compatibility
st.session_state.current_project = st.session_state.current_collection or "default-collection"

# Create new collection
with st.sidebar.expander("➕ Create New Collection", expanded=not collections):
    new_collection_name = st.text_input(
        "Collection Name",
        placeholder="my-new-collection",
        help="Enter a name for your new Qdrant collection"
    )
    
    if st.button("Create Collection", type="primary", use_container_width=True):
        if new_collection_name:
            # Sanitize collection name (lowercase, replace spaces with hyphens)
            sanitized_name = new_collection_name.lower().replace(" ", "-").replace("_", "-")
            
            if sanitized_name in collections:
                st.error(f"Collection '{sanitized_name}' already exists!")
            else:
                if create_qdrant_collection(sanitized_name):
                    st.session_state.current_collection = sanitized_name
                    st.session_state.current_project = sanitized_name
                    # Clear data for new collection
                    st.session_state.documents = []
                    st.session_state.scraped_content = []
                    st.success(f"✅ Collection '{sanitized_name}' created!")
                    st.rerun()
        else:
            st.warning("Please enter a collection name")

# Refresh collections button
if st.sidebar.button("🔄 Refresh Collections", use_container_width=True):
    st.rerun()

st.sidebar.markdown("---")

# Navigation
page = st.sidebar.radio(
    "Navigation",
    ["🏠 Home", "📄 Document Upload", "🌐 URL Scraper"],
    index=0
)

st.sidebar.markdown("---")

# Quick Stats
st.sidebar.markdown("### 📊 Quick Stats")
st.sidebar.metric("Documents Loaded", len(st.session_state.get("documents", [])))
st.sidebar.metric("URLs Scraped", len(st.session_state.get("scraped_content", [])))

# Main Content Area
if page == "🏠 Home":
    st.markdown('<p class="main-header">📥 Welcome to IngestAI</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Data Ingestion Platform for Vector Databases</p>', unsafe_allow_html=True)
    
    # Current Collection Banner
    if st.session_state.current_collection:
        st.info(f"📁 **Active Collection:** `{st.session_state.current_collection}` — All uploads will go to this Qdrant collection")
    else:
        st.warning("⚠️ No collection selected. Create a collection from the sidebar to get started.")
    
    st.markdown("---")
    
    # Feature Cards
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h3>📄 Document Upload</h3>
            <p>Upload and process documents in multiple formats:</p>
            <ul>
                <li>PDF Documents</li>
                <li>Word Documents (.docx, .doc)</li>
                <li>Text Files (.txt)</li>
                <li>Markdown Files (.md)</li>
                <li>CSV & JSON Files</li>
            </ul>
            <p><strong>Features:</strong></p>
            <ul>
                <li>Preview extracted content</li>
                <li>Edit before saving</li>
                <li>Configurable chunking</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h3>🌐 URL Scraper</h3>
            <p>Extract content from websites:</p>
            <ul>
                <li>Single URL scraping</li>
                <li>Multi-page crawling</li>
                <li>Deep crawl with patterns</li>
            </ul>
            <p><strong>Features:</strong></p>
            <ul>
                <li>Edit extracted content</li>
                <li>CSS selector support</li>
                <li>Keyword prioritization</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Project System Info
    st.markdown("### 📁 How Projects Work")
    st.markdown("""
    - **Each project = One Qdrant collection** — Keep your data organized
    - **All uploads go to current project** — Both documents and URLs are stored together
    - **Switch projects easily** — Use the sidebar to switch between projects
    - **Create new projects** — When starting a new project, create a new collection
    """)
    
    st.markdown("---")
    
    # Getting Started
    st.markdown("### 🚀 How to Use")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Step 1: Select/Create Project**
        
        Use the sidebar to select an existing project or create a new one.
        """)
    
    with col2:
        st.markdown("""
        **Step 2: Upload Data**
        
        Go to 📄 Document Upload or 🌐 URL Scraper to add your data.
        """)
    
    with col3:
        st.markdown("""
        **Step 3: Save to Qdrant**
        
        All data is saved to the current project's collection.
        """)
    
    st.markdown("---")
    
    # Status Check
    st.markdown("### ✅ System Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.session_state.get("openai_api_key"):
            st.success("✅ OpenAI API Key Configured")
        else:
            st.error("❌ OpenAI API Key Not Set in .env")
    
    with col2:
        if st.session_state.get("qdrant_url") and st.session_state.get("qdrant_api_key"):
            st.success("✅ Qdrant Connected")
        else:
            st.error("❌ Qdrant Credentials Not Set in .env")

elif page == "📄 Document Upload":
    exec(open("pages/1_document_upload.py", encoding="utf-8").read())

elif page == "🌐 URL Scraper":
    exec(open("pages/2_url_scraper.py", encoding="utf-8").read())

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    <div style="text-align: center; color: #666; font-size: 0.8rem;">
        Made with ❤️ by IngestAI<br>
        Powered by Qdrant
    </div>
    """,
    unsafe_allow_html=True
)
